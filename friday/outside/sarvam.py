"""Sarvam's online voices, made for Indian languages. They need your own key, see `friday sarvam-key`."""
import base64
import json
import urllib.request

import miniaudio
import numpy as np

from friday.outside import secret
from friday.outside.state import HOME, patiently

KEY, PLAIN = HOME / 'sarvam-key.bin', HOME / 'sarvam-key.txt'   # plain = from before the key was encrypted
ADDRESS = 'https://api.sarvam.ai/text-to-speech'
MODEL = 'bulbul:v4-flash'
MARK = 'sarvam:'
SECONDS, MOST = 12, 20_000_000   # bytes in one answer


class NoKey(Exception):
    pass


class _StayThere(urllib.request.HTTPRedirectHandler):
    """A redirect would carry your key to another address."""
    def redirect_request(self, *_):
        return None


_open = urllib.request.build_opener(_StayThere).open


def has_key():
    if PLAIN.exists():
        save_key(PLAIN.read_text(encoding='utf-8'))
    return KEY.exists()


def is_one(voice):
    return voice.startswith(MARK)


def save_key(key):
    KEY.parent.mkdir(parents=True, exist_ok=True)
    part = KEY.with_suffix('.part')
    part.write_bytes(secret.lock(key.strip()))
    patiently(part.replace, KEY)   # the old key stays until the new one is complete
    PLAIN.unlink(missing_ok=True)


def forget_key():
    KEY.unlink(missing_ok=True)
    PLAIN.unlink(missing_ok=True)


def request_for(text, voice, speed, key):
    body = {'text': text, 'language_code': 'te-IN', 'speaker': voice.removeprefix(MARK), 'model': MODEL,
            'pace': round(max(0.5, min(2.0, 1 + speed / 100)), 2), 'speech_sample_rate': 24000}
    return urllib.request.Request(ADDRESS, json.dumps(body).encode('utf-8'),
                                  {'api-subscription-key': key, 'Content-Type': 'application/json'})


def speak(text, voice, speed, sample_rate):
    """The whole sentence at once. Raises when there is no key, no credit left, or no answer."""
    if not has_key():
        raise NoKey('no Sarvam key yet: friday sarvam-key')
    request = request_for(text, voice, speed, secret.unlock(KEY.read_bytes()))
    with _open(request, timeout=SECONDS) as answer:
        sounds = json.loads(answer.read(MOST))['audios']
    parts = [miniaudio.decode(base64.b64decode(sound), output_format=miniaudio.SampleFormat.FLOAT32, nchannels=1,
                              sample_rate=sample_rate).samples for sound in sounds]
    return np.concatenate([np.array(part, dtype=np.float32) for part in parts])
