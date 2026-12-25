"""Whose voice is it? Compares speech with voiceprints of you and your friends. They never leave this computer."""
import re
import unicodedata

import numpy as np
import sherpa_onnx

from friday.outside.state import FRIENDS, HOME, log
from friday.outside.wake import if_readable, MODELS, write_arrays
from friday.rules.sound import RATE
from friday.rules.voices import Anyone, CONFIRMED, means_you, MOST_TONES, ONE_PERSON, Owner, SAME_TONE, STILL_LIKE_THE_FIRST, unit, WINDOW

VOICEPRINT, LEARNED = HOME / 'voiceprint.npy', HOME / 'voiceprint-learned.npy'
NOISE_DB = 8


def _with_noise(speech):
    """The same speech in a noisy room (more low sounds than high ones, like a fan or traffic)."""
    random = np.random.default_rng(0)
    spectrum = np.fft.rfft(random.normal(size=len(speech))) / np.sqrt(np.maximum(np.arange(len(speech) // 2 + 1), 20))
    noise = np.fft.irfft(spectrum, len(speech))
    level = np.sqrt(np.mean(speech ** 2)) * 10 ** (-NOISE_DB / 20)
    return (speech + noise / np.sqrt(np.mean(noise ** 2)) * level).astype(np.float32)


class Voices:
    def __init__(self):
        config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(MODELS / 'speaker.onnx'), num_threads=2)
        self.model = sherpa_onnx.SpeakerEmbeddingExtractor(config)

    def describe(self, audio):
        stream = self.model.create_stream()
        stream.accept_waveform(RATE, audio)
        stream.input_finished()
        return unit(np.array(self.model.compute(stream)))

    def _parts(self, speech):
        return np.array([self.describe(speech[i:i + WINDOW]) for i in range(0, len(speech) - WINDOW + 1, RATE)])

    def learn(self, speech):
        """Two voiceprints from some seconds of speech, for quiet and for noisy rooms. None when it is not one person."""
        if len(speech) < 3 * RATE:
            return None
        parts = self._parts(speech)
        pairs = (parts @ parts.T)[np.triu_indices(len(parts), 2)]  # neighbouring parts overlap, so they are left out
        if not len(pairs) or np.percentile(pairs, 10) < ONE_PERSON:
            return None
        return np.array([unit(parts.sum(axis=0)), unit(self._parts(_with_noise(speech)).sum(axis=0))])


def _rows(path):
    return np.atleast_2d(np.load(path))


def friend_file(name):
    # The vowel signs of Telugu and Hindi are no letters for Python. Without them two friends would be one file: రాము, రమా and రమ.
    safe = ''.join(sign for sign in unicodedata.normalize('NFC', name) if sign.isalnum() or sign in ' _-' or unicodedata.category(sign) in ('Mn', 'Mc')).strip()
    return FRIENDS / f'{safe}.npy' if re.search(r'\w', safe) and not means_you(safe) else None


def friends():
    files = sorted(FRIENDS.glob('*.npy'))
    if wrong := [path.stem for path in files if means_you(path.stem)]:
        log(f'left out {len(wrong)} voice of a friend whose name would make it yours')
    known = {path.stem: if_readable(_rows, path) for path in files if not means_you(path.stem)}
    return {name: prints for name, prints in known.items() if prints is not None}


def _tones():
    """What was learned about the way you sound, or None."""
    return if_readable(_rows, LEARNED) if LEARNED.exists() else None


def everybody_known():
    """You and your friends, whoever may talk to it: a name is no permission."""
    return {**({'me': _yours()} if VOICEPRINT.exists() else {}), **friends()}


def _yours():
    learned = _tones()
    return np.concatenate([_rows(VOICEPRINT), *([] if learned is None else [learned])])


def load_owner(listen_to):
    if listen_to == 'everyone' or not VOICEPRINT.exists():
        return Anyone()
    people = {'me': _yours()}
    return Owner(Voices(), {**people, **friends()} if listen_to == 'friends' else people)


def learn_from(voices, speech):
    """Remembers how you sounded in a message that was certainly yours. Never touches the original recording."""
    original, new = _rows(VOICEPRINT)[0], voices.learn(speech)
    if new is None or new[0] @ original < STILL_LIKE_THE_FIRST:
        return False
    _keep_tone(new)
    return True


def _keep_tone(new):
    learned, original = _tones(), new[0]
    tones = [] if learned is None else list(learned.reshape(-1, 2, len(original)))   # each for quiet and for noisy rooms
    alike = [float(tone[0] @ new[0]) for tone in tones]
    if tones and max(alike) >= SAME_TONE:   # a tone it knows: the newer one takes its place
        tones.pop(int(np.argmax(alike)))
    tones.append(new)
    if len(tones) > MOST_TONES:   # of the two that are most alike the older one goes
        close = np.array([[one[0] @ other[0] if i < j else -1 for j, other in enumerate(tones)] for i, one in enumerate(tones)])
        tones.pop(int(np.unravel_index(np.argmax(close), close.shape)[0]))
    write_arrays(LEARNED, np.save, np.concatenate(tones))


def learn_confirmed(new):
    """A message that was not sent, and that you say was yours. 'learned', or why not."""
    if float(new[0] @ _rows(VOICEPRINT)[0]) < CONFIRMED:   # another person, or a television
        return 'too_different'
    if any(float((prints @ new[0]).max()) >= float((_yours() @ new[0]).max()) for prints in friends().values()):   # a friend's message, pressed by mistake
        return 'too_different'
    _keep_tone(new)
    return 'learned'


def tones_known():
    learned = _tones()
    return 0 if learned is None else len(learned) // 2
