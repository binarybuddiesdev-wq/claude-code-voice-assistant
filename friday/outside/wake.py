"""Wake word and end-of-speech detection. Everything here runs on this computer.

The wake word is recognised by its sound, not its spelling: a small speech model turns audio into one vector every
80 ms, and those are compared with a few recordings of you. So any word in any language works without training.
"""
import json
import os
import threading
from collections import deque
from copy import copy
from functools import lru_cache

import numpy as np
import onnxruntime
import sherpa_onnx

from friday.rules import matching
from friday.outside.state import HOME, log, one_at_a_time, patiently, ROOT, set_aside, without_name, write_atomic
from friday.rules.sound import RATE

MODELS = ROOT / 'models'
TEMPLATES = HOME / 'wake.npz'
CONTEXT = 480        # extra samples the spectrogram needs so that chunks join up
WINDOW = 76          # spectrogram frames behind each vector
LEARNED = HOME / 'wake-learned.npz'
ALSO = HOME / 'wake-also'     # one file for each extra name, and what was learned about it in a folder below
NAMES, NAME_LIST = HOME / 'names', HOME / 'names' / 'list.json'
SPEECH_LIKELY = 0.3  # the model's own default, 0.5, loses soft speech


def _model(name, threads=1):
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads, options.inter_op_num_threads = threads, 1
    session = onnxruntime.InferenceSession(str(MODELS / name), options, providers=['CPUExecutionProvider'])
    source = session.get_inputs()[0].name
    return lambda data: session.run(None, {source: data})[0].squeeze()


class Ear:
    """Turns a stream of audio into vectors."""

    def __init__(self):
        self.spectrogram, self.embedding = _model('melspectrogram.onnx'), _model('embedding.onnx')
        self.reset()

    def reset(self):
        self.audio, self.frames = np.zeros(CONTEXT, dtype=np.float32), np.ones((WINDOW, 32), dtype=np.float32)

    def hear(self, block):
        self.audio = np.concatenate([self.audio, block * 32767])
        vectors = []
        while len(self.audio) >= CONTEXT + matching.STEP:
            chunk, self.audio = self.audio[:CONTEXT + matching.STEP], self.audio[matching.STEP:]
            new = self.spectrogram(chunk[None].astype(np.float32)) / 10 + 2
            self.frames = np.concatenate([self.frames, new])[-WINDOW:].astype(np.float32)
            vectors.append(self.embedding(self.frames[None, :, :, None]))
        return vectors


@lru_cache(1)
def _background():
    with np.load(MODELS / 'background.npz') as saved:
        return {name: saved[name] for name in saved.files}


def make_template(audio):
    """One recording of the wake word as vectors, or None when it is too short or too long."""
    spoken = matching.spoken_part(audio)
    seconds = len(spoken) / RATE
    if not 0.35 <= seconds <= 2.5:
        return None
    lead, tail = np.zeros(RATE, dtype=np.float32), np.zeros(int(0.1 * RATE), dtype=np.float32)
    vectors = Ear().hear(np.concatenate([lead, spoken, tail]))
    return matching.unit(vectors[-max(5, int((seconds - 0.35) * RATE / matching.STEP) + 1):], _background()['centre'])


def strictness(templates):
    """How close is close enough: stricter when ordinary speech comes near this wake word."""
    return float(np.clip(min(_near_talk(template.tobytes(), template.dtype.str, template.shape) for template in templates) - matching.MARGIN, matching.STRICTEST, matching.LOOSEST))


@lru_cache(200)
def _near_talk(content, kind, shape):
    """Kept, because it takes a tenth of a second for each recording, and every changed setting loads the names again while nobody is listening."""
    background = _background()
    return matching.closest(np.frombuffer(content, kind).reshape(shape), matching.unit(background['vectors'], background['centre']))


def _saved(path):
    if not path.exists():
        return []
    with patiently(lambda: np.load(path)) as saved:
        return [saved[name] for name in saved.files]


def write_arrays(path, save, *arrays):
    """`save` is np.save or np.savez. The old file stays until the new one is complete."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f'{path.name}.{os.getpid()}-{threading.get_ident()}.tmp')
    try:
        with part.open('wb') as file:
            save(file, *arrays)
        patiently(part.replace, path)
    finally:
        part.unlink(missing_ok=True)


def if_readable(read, path):
    """For what was learned along the way: a damaged file must not keep the assistant from starting. Never for your own voiceprint."""
    try:
        return read(path)
    except Exception as error:
        log(f'{without_name(path)} is damaged and was left out: {type(error).__name__}')
        return None


def before_learning(read, path):
    """What was learned until now, when it is about to be written again; None when there is nothing yet. A damaged file is kept under another name, and one that cannot be read at the moment raises: otherwise the new example would replace all of it."""
    try:
        return read(path)
    except FileNotFoundError:
        return None
    except OSError:
        raise
    except Exception as error:
        log(f'{without_name(path)} cannot be read: {type(error).__name__}')
    set_aside(path)   # only here: as long as the error is known, numpy still has the file open
    return None


def save_templates(templates):
    write_arrays(TEMPLATES, np.savez, *templates)
    LEARNED.unlink(missing_ok=True)


def load_templates():
    return _saved(TEMPLATES)


def save_extra_name(phrase, templates):
    write_arrays(extra_name_file(phrase), np.savez, *templates)


def extra_name_file(phrase):
    return ALSO / matching.file_name(phrase)


# Every name you ever taught stays in the list, with all its recordings, so that you can go back to it at once.

def saved_names():
    try:
        known = json.loads(NAME_LIST.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return {}
    except ValueError:
        known = None
    if isinstance(known, dict) and all(isinstance(phrase, str) for phrase in known.values()):
        return known
    set_aside(NAME_LIST)   # the recordings are still there, and their files have the names in small letters
    found = {file.name: file.stem.title() for file in NAMES.glob('*.npz')}
    write_atomic(NAME_LIST, json.dumps(found, indent=2, ensure_ascii=False) + '\n', lasting=True)
    return found


def find_saved(phrase):
    """The saved name as you first wrote it, or None."""
    return saved_names().get(matching.file_name(phrase))


def keep_name(phrase, templates, learned=()):
    write_arrays(NAMES / matching.file_name(phrase), np.savez, *templates)
    if len(learned):
        write_arrays(NAMES / 'learned' / matching.file_name(phrase), np.savez, *learned)
    write_atomic(NAME_LIST, json.dumps({**saved_names(), matching.file_name(phrase): phrase}, indent=2, ensure_ascii=False) + '\n', lasting=True)


def keep_current_names(config):
    """Called before anything changes, so that what was learned from real calls is kept as well."""
    if TEMPLATES.exists():
        keep_name(config['wake_phrase'], load_templates(), load_learned())
    for phrase in config['also_called']:
        file = extra_name_file(phrase)
        if file.exists():
            keep_name(phrase, _saved(file), _learned(file))


def use_saved(phrase, extra=False):
    """Answers to a saved name again, as the first name or as one more."""
    file = extra_name_file(phrase) if extra else TEMPLATES
    if extra:
        save_extra_name(phrase, _saved(NAMES / matching.file_name(phrase)))
    else:
        save_templates(_saved(NAMES / matching.file_name(phrase)))
    learned = if_readable(_saved, NAMES / 'learned' / matching.file_name(phrase))
    if learned:
        write_arrays(learned_file(file), np.savez, *learned)


def forget_extra_names():
    for file in ALSO.rglob('*.npz'):
        file.unlink()


def load_names():
    """Every recording of every name, each with its own limit: a short name must not make a long one harder to hear."""
    main = load_templates()
    limit = strictness(main)
    names = [(template, limit) for template in main + load_learned()]
    for file in sorted(ALSO.glob('*.npz')):
        extra = _saved(file)
        limit = strictness(extra)
        names += [(template, limit) for template in extra + _learned(file)]
    return names


def learned_file(file):
    return LEARNED if file == TEMPLATES else file.parent / 'learned' / file.name


def _learned(file):
    return if_readable(_saved, learned_file(file)) or []


def load_learned():
    return _learned(TEMPLATES)


def learn_template(heard):
    """Keeps one real call as an extra example. The recordings you made yourself always stay."""
    return any(_learn_for(file, heard) == 'learned' for file in (TEMPLATES, *ALSO.glob('*.npz')))


def learn_confirmed(heard):
    """A call that just failed and that you say was yours, so it may be a little less alike. 'learned', or why not."""
    found = set()
    for file in (TEMPLATES, *ALSO.glob('*.npz')):
        found.add(_learn_for(file, heard, matching.CONFIRMED))
        if 'learned' in found:
            break
    return next(result for result in ('learned', 'known', 'too_common', 'too_different') if result in found)


def _learn_for(file, heard, alike=matching.SAME_WORD):
    original, learned = _saved(file), _learned(file)
    if not min(len(t) for t in original) * 0.6 <= len(heard) <= max(len(t) for t in original) * 1.6 or min(matching.closest(heard, other) for other in original) >= alike:
        return 'too_different'
    if min(matching.closest(heard, other) for other in original + learned) < matching.WELL_KNOWN:
        return 'known'
    background = _background()  # an example that ordinary speech comes close to would cause false wake-ups
    if matching.closest(heard, matching.unit(background['vectors'], background['centre'])) - matching.MARGIN < strictness(original):
        return 'too_common'
    with one_at_a_time():   # you may say "That was me" while it learns from another call
        learned = before_learning(_saved, learned_file(file)) or []
        if learned and min(matching.closest(heard, other) for other in learned) < matching.WELL_KNOWN:
            return 'known'
        write_arrays(learned_file(file), np.savez, *[*learned, heard][-matching.MOST_LEARNED:])
    return 'learned'


def listen_for_names(leeway):
    templates, limits = zip(*load_names(), strict=True)
    return WakeWord(templates, limits[0] + leeway, limits)


class WakeWord:
    def __init__(self, templates, threshold, limits=None):
        self.ear, self.matchers, self.threshold = Ear(), [matching.Matcher(t) for t in templates], threshold
        self.extra = [limits[0] - limit for limit in limits] if limits else [0.0] * len(templates)
        self.centre, self.closest, self.near_miss = _background()['centre'], np.inf, None
        self.recent, self.heard, self.missed, self.clock = deque(maxlen=40), None, deque(maxlen=4), 0
        self.misses = deque(maxlen=40)   # when something came close
        self.began = np.inf   # a little before the call that woke it up began
        self.weak = None   # seconds since the start of a call that was not quite clear enough

    def reset(self):
        self.ear.reset()
        for matcher in self.matchers:
            matcher.reset()

    def heard_in(self, block):
        self.weak = None
        for vector in self.ear.hear(block):
            self.clock += matching.STEP / RATE
            vector = matching.unit(vector, self.centre)
            self.recent.append(vector)
            distances = [matcher.distance(vector) + extra for matcher, extra in zip(self.matchers, self.extra, strict=True)]
            self.closest = min(distances)
            if self.closest >= self.threshold + matching.NEAR_MISS:
                continue
            length = self.matchers[int(np.argmin(distances))].lengths[-1]
            heard = np.array(self.recent)[-length:]
            if self.closest < self.threshold:
                self.heard, self.began = heard, self.clock - length * matching.STEP / RATE - matching.CALLED_AGAIN[0]
                self.misses.clear()
                self.reset()
                return True
            again = any(matching.CALLED_AGAIN[0] <= self.clock - miss <= matching.CALLED_AGAIN[1] for miss in self.misses)
            self.misses.append(self.clock)
            if self.closest < self.threshold + (matching.NEAR_MISS if again else matching.WEAK):
                self.weak = (length + 4) * matching.STEP / RATE
            if self.near_miss is None or self.closest < self.near_miss:
                self.near_miss = self.closest
                self.missed.append((self.clock, heard))
        return False

    def is_in(self, blocks):
        """Whether the name is clearly in this sound. It is only a look: what was heard before stays as it was, because the assistant learns from it."""
        kept = {part: copy(value) if isinstance(value, deque) else value for part, value in vars(self).items() if part not in ('ear', 'matchers')}
        self.reset()
        try:
            return any([self.heard_in(block) for block in blocks])
        finally:
            vars(self).update(kept)
            self.reset()

    def calls(self, seconds=8):
        """The call that woke it up, and the best try that just failed before it. What came close on the way to waking up is that same call without its end."""
        missed = [heard for clock, heard in self.missed if self.clock - clock <= seconds and clock <= self.began]
        return [call for call in (missed[-1] if missed else None, self.heard) if call is not None]


class Speech:
    """Voice activity detector."""

    def __init__(self, end_silence=0.4):
        config = sherpa_onnx.VadModelConfig()
        config.silero_vad.model = str(MODELS / 'silero_vad.onnx')
        config.silero_vad.min_silence_duration = end_silence
        config.silero_vad.threshold = SPEECH_LIKELY
        config.sample_rate = RATE
        self.vad = sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=60)

    def reset(self):
        self.vad.reset()

    def active(self, block):
        self.vad.accept_waveform(block)
        while not self.vad.empty():
            self.vad.pop()
        return self.vad.is_speech_detected()
