"""Sarvam's online voices, made for Indian languages. They need your own key, see `friday sarvam-key`."""
import base64
import json
import urllib.request

import miniaudio
import numpy as np

from friday.state import HOME, write_atomic

KEY = HOME / 'sarvam-key.txt'
ADDRESS = 'https://api.sarvam.ai/text-to-speech'
MODEL = 'bulbul:v4-flash'
MARK = 'sarvam:'
SECONDS = 12


class NoKey(Exception):
    pass


def is_one(voice):
    return voice.startswith(MARK)


def save_key(key):
    write_atomic(KEY, key.strip())


def request_for(text, voice, speed, key):
    body = {'text': text, 'language_code': 'te-IN', 'speaker': voice.removeprefix(MARK), 'model': MODEL,
            'pace': round(max(0.5, min(2.0, 1 + speed / 100)), 2), 'speech_sample_rate': 24000}
    return urllib.request.Request(ADDRESS, json.dumps(body).encode('utf-8'),
                                  {'api-subscription-key': key, 'Content-Type': 'application/json'})


def speak(text, voice, speed, sample_rate):
    """The whole sentence at once. Raises when there is no key, no credit left, or no answer."""
    if not KEY.exists():
        raise NoKey('no Sarvam key yet: friday sarvam-key')
    request = request_for(text, voice, speed, KEY.read_text(encoding='utf-8'))
    with urllib.request.urlopen(request, timeout=SECONDS) as answer:
        sounds = json.load(answer)['audios']
    parts = [miniaudio.decode(base64.b64decode(sound), output_format=miniaudio.SampleFormat.FLOAT32, nchannels=1,
                              sample_rate=sample_rate).samples for sound in sounds]
    return np.concatenate([np.array(part, dtype=np.float32) for part in parts])
