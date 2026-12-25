"""Wake word and end-of-speech detection. Everything here runs on this computer.

The wake word is recognised by its sound, not its spelling: a small speech model turns audio into one vector every
80 ms, and those are compared with a few recordings of you. So any word in any language works without training.
"""
import json
import os
import re
import threading
from collections import deque
from functools import lru_cache

import numpy as np
import onnxruntime
import sherpa_onnx

from friday.state import HOME, ROOT, log, patiently, set_aside, without_name, write_atomic

RATE = 16000
BLOCK = RATE // 10   # the microphone gives its sound in pieces of a tenth of a second
MODELS = ROOT / 'models'
TEMPLATES = HOME / 'wake.npz'
STEP = 1280          # 80 ms
CONTEXT = 480        # extra samples the spectrogram needs so that chunks join up
WINDOW = 76          # spectrogram frames behind each vector
# Distances: 0 = identical. The limit sits just under the closest ordinary speech, within these bounds.
LOOSEST, STRICTEST, MARGIN = 0.46, 0.28, 0.06
SAME_WORD = 0.42     # recordings of one wake word further apart than this are probably different words
NEAR_MISS = 0.08
CONFIRMED = 0.50     # the same for a call that you say was yours
WEAK = 0.03          # a call that misses by this much counts when it is your voice
CALLED_AGAIN = 1, 10   # two calls that just fail, this many seconds apart, in your voice: you are calling and I am not hearing it
REST_OF_THE_NAME = 0.8   # seconds after waking up in which a sound may still be the end of the name
CLEAR_CALL = 0.10        # for a call this much better than needed, half a likeness is enough
TRY_AGAIN = 10           # seconds in which a second call counts after one was ignored
GAP_INSIDE = 0.3     # seconds of silence that can still be inside one name
WELL_KNOWN = 0.2     # an example this close to a known one teaches nothing new
LEARNED = HOME / 'wake-learned.npz'
ALSO = HOME / 'wake-also'     # one file for each extra name, and what was learned about it in a folder below
NAMES, NAME_LIST = HOME / 'names', HOME / 'names' / 'list.json'
MOST_LEARNED = 6
SURE_WHEN_TINY = 0.42    # likeness of a known voice in about a second of speech, measured; see speaker.py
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
        while len(self.audio) >= CONTEXT + STEP:
            chunk, self.audio = self.audio[:CONTEXT + STEP], self.audio[STEP:]
            new = self.spectrogram(chunk[None].astype(np.float32)) / 10 + 2
            self.frames = np.concatenate([self.frames, new])[-WINDOW:].astype(np.float32)
            vectors.append(self.embedding(self.frames[None, :, :, None]))
        return vectors


class Matcher:
    """Finds a template anywhere in a stream, allowing for faster or slower speech (dynamic time warping)."""

    def __init__(self, template):
        self.template = template
        self.reset()

    def reset(self):
        size = len(self.template)   # plain lists: numbers taken one by one out of an array cost three times as long
        self.cost, self.steps, self.lengths = [0.0] + [np.inf] * size, [0] * (size + 1), [0] * (size + 1)

    def distance(self, vector):
        cost, steps, lengths = [0.0], [0], [0]
        for i, step in enumerate((1 - self.template @ vector).tolist(), 1):
            best, taken, length = self.cost[i - 1], self.steps[i - 1], self.lengths[i - 1] + 1
            if cost[-1] < best:
                best, taken, length = cost[-1], steps[-1], max(lengths[-1], 1)
            if self.cost[i] < best:
                best, taken, length = self.cost[i], self.steps[i], self.lengths[i] + 1
            cost.append(best + step)
            steps.append(taken + 1)
            lengths.append(length)
        self.cost, self.steps, self.lengths = cost, steps, lengths  # lengths: how many vectors the match covers
        return cost[-1] / max(steps[-1], 1)


@lru_cache(1)
def _background():
    with np.load(MODELS / 'background.npz') as saved:
        return {name: saved[name] for name in saved.files}


def _unit(vectors, centre):
    centred = np.asarray(vectors, dtype=np.float32) - centre
    return centred / np.linalg.norm(centred, axis=-1, keepdims=True)


def _closest(template, vectors):
    matcher = Matcher(template)
    return min((matcher.distance(vector) for vector in vectors), default=np.inf)


def spoken_part(audio):
    """The word alone: the strongest stretch of sound, without the tone before it or a noise after it."""
    level = np.array([np.sqrt(np.mean(audio[i:i + 320] ** 2)) for i in range(0, len(audio) - 320, 320)])
    loud = np.flatnonzero(level > max(level.max() * 0.08, 2.5 * np.percentile(level, 10)))
    if not len(loud):
        return audio[:0]
    stretches = np.split(loud, np.flatnonzero(np.diff(loud) > GAP_INSIDE * 50) + 1)
    word = max(stretches, key=lambda stretch: level[stretch].sum())
    return audio[max(0, word[0] * 320 - 800):word[-1] * 320 + 1600]


def make_template(audio):
    """One recording of the wake word as vectors, or None when it is too short or too long."""
    spoken = spoken_part(audio)
    seconds = len(spoken) / RATE
    if not 0.35 <= seconds <= 2.5:
        return None
    lead, tail = np.zeros(RATE, dtype=np.float32), np.zeros(int(0.1 * RATE), dtype=np.float32)
    vectors = Ear().hear(np.concatenate([lead, spoken, tail]))
    return _unit(vectors[-max(5, int((seconds - 0.35) * RATE / STEP) + 1):], _background()['centre'])


def agree(template, others):
    """A cough or a different word must not become part of the wake word."""
    return not others or min(_closest(template, other) for other in others) < SAME_WORD


def matching(takes, wanted):
    """`wanted` takes that all sound alike, or None. A bad take, even the first one, does not get in the way of the good ones."""
    from itertools import combinations
    for group in combinations(takes[::-1], wanted):
        if all(agree(one, [other]) for one, other in combinations(group, 2)):
            return list(group)
    return None


def strictness(templates):
    """How close is close enough: stricter when ordinary speech comes near this wake word."""
    return float(np.clip(min(_near_talk(template.tobytes(), template.dtype.str, template.shape) for template in templates) - MARGIN, STRICTEST, LOOSEST))


@lru_cache(200)
def _near_talk(content, kind, shape):
    """Kept, because it takes a tenth of a second for each recording, and every changed setting loads the names again while nobody is listening."""
    background = _background()
    return _closest(np.frombuffer(content, kind).reshape(shape), _unit(background['vectors'], background['centre']))


def _saved(path):
    if not path.exists():
        return []
    with np.load(path) as saved:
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


def save_templates(templates):
    write_arrays(TEMPLATES, np.savez, *templates)
    LEARNED.unlink(missing_ok=True)


def load_templates():
    return _saved(TEMPLATES)


def save_extra_name(phrase, templates):
    write_arrays(extra_name_file(phrase), np.savez, *templates)


def file_name(phrase):
    return re.sub(r'[\\/:*?"<>|.]', '', ' '.join(phrase.lower().split())) + '.npz'


def extra_name_file(phrase):
    return ALSO / file_name(phrase)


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
    return saved_names().get(file_name(phrase))


def keep_name(phrase, templates, learned=()):
    write_arrays(NAMES / file_name(phrase), np.savez, *templates)
    if len(learned):
        write_arrays(NAMES / 'learned' / file_name(phrase), np.savez, *learned)
    write_atomic(NAME_LIST, json.dumps({**saved_names(), file_name(phrase): phrase}, indent=2, ensure_ascii=False) + '\n', lasting=True)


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
        save_extra_name(phrase, _saved(NAMES / file_name(phrase)))
    else:
        save_templates(_saved(NAMES / file_name(phrase)))
    learned = if_readable(_saved, NAMES / 'learned' / file_name(phrase))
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
        found.add(_learn_for(file, heard, CONFIRMED))
        if 'learned' in found:
            break
    return next(result for result in ('learned', 'known', 'too_common', 'too_different') if result in found)


def _learn_for(file, heard, alike=SAME_WORD):
    original, learned = _saved(file), _learned(file)
    if not min(len(t) for t in original) * 0.6 <= len(heard) <= max(len(t) for t in original) * 1.6 or min(_closest(heard, other) for other in original) >= alike:
        return 'too_different'
    if min(_closest(heard, other) for other in original + learned) < WELL_KNOWN:
        return 'known'
    background = _background()  # an example that ordinary speech comes close to would cause false wake-ups
    if _closest(heard, _unit(background['vectors'], background['centre'])) - MARGIN < strictness(original):
        return 'too_common'
    write_arrays(learned_file(file), np.savez, *[*learned, heard][-MOST_LEARNED:])
    return 'learned'


def listen_for_names(leeway):
    templates, limits = zip(*load_names(), strict=True)
    return WakeWord(templates, limits[0] + leeway, limits)


class WakeWord:
    def __init__(self, templates, threshold, limits=None):
        self.ear, self.matchers, self.threshold = Ear(), [Matcher(t) for t in templates], threshold
        self.extra = [limits[0] - limit for limit in limits] if limits else [0.0] * len(templates)
        self.centre, self.closest, self.near_miss = _background()['centre'], np.inf, None
        self.recent, self.heard, self.missed, self.clock = deque(maxlen=40), None, deque(maxlen=4), 0
        self.misses = deque(maxlen=40)   # when something came close
        self.weak = None   # seconds since the start of a call that was not quite clear enough

    def reset(self):
        self.ear.reset()
        for matcher in self.matchers:
            matcher.reset()

    def heard_in(self, block):
        self.weak = None
        for vector in self.ear.hear(block):
            self.clock += STEP / RATE
            vector = _unit(vector, self.centre)
            self.recent.append(vector)
            distances = [matcher.distance(vector) + extra for matcher, extra in zip(self.matchers, self.extra, strict=True)]
            self.closest = min(distances)
            if self.closest >= self.threshold + NEAR_MISS:
                continue
            length = self.matchers[int(np.argmin(distances))].lengths[-1]
            heard = np.array(self.recent)[-length:]
            if self.closest < self.threshold:
                self.heard = heard
                self.misses.clear()
                self.reset()
                return True
            again = any(CALLED_AGAIN[0] <= self.clock - miss <= CALLED_AGAIN[1] for miss in self.misses)
            self.misses.append(self.clock)
            if self.closest < self.threshold + (NEAR_MISS if again else WEAK):
                self.weak = (length + 4) * STEP / RATE
            if self.near_miss is None or self.closest < self.near_miss:
                self.near_miss = self.closest
                self.missed.append((self.clock, heard))
        return False

    def calls(self, seconds=8):
        """The call that woke it up, and the best try that just failed before it."""
        missed = [heard for clock, heard in self.missed if self.clock - clock <= seconds]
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


MESSAGE_SECONDS, GROUP_SECONDS = 300, 570   # Claude Code itself stops after ten minutes


class Spoken:
    """The words themselves. The speech detector notices them a little late and lets go of them after 0.4 seconds of silence."""
    LATE, AFTER = 3, 4   # pieces of 0.1 second

    def __init__(self):
        self.runs = []   # [first, last] piece in which speech was noticed

    def add(self, place, talking):
        if talking and self.runs and self.runs[-1][1] == place - 1:
            self.runs[-1][1] = place
        elif talking:
            self.runs.append([place, place])

    def sound(self, pieces, not_before=0):
        """None when nothing was said. What ends before `not_before` is left out, unless it is all there is."""
        runs = [run for run in self.runs if run[1] - self.AFTER >= not_before] or self.runs
        cut, end = [], 0
        for first, last in runs:
            begin, end = max(end, first - self.LATE), max(first + 1, last + 1 - (self.AFTER if last + 1 < len(pieces) else 0))
            cut += pieces[begin:end]
        return np.concatenate(cut) if cut else None


class Conversation:
    """Wake word -> begin() -> you speak -> silence -> end(). Time is counted in audio, not by the clock."""

    def __init__(self, wake, speech, owner, begin, end, config, turn=None, gather=None):
        self.wake, self.speech, self.owner, self.config, self.turn = wake, speech, owner, config, turn
        self.gather, self.group = gather, None   # makes a group.Group for each message, which finds out who said what
        self.begin, self.end = begin, end
        self.capturing, self.called, self.yours, self.spoke = False, False, False, False
        self.bar, self.call_voice, self.ignored_at, self.ignored = None, None, -TRY_AGAIN, False   # see tuning.voice_bar
        self.recording, self.words = [], Spoken()
        self.quiet, self.call = 0.0, None   # seconds since your last word; how the name sounded
        self.by_key = False   # `called` with the key: then there is no name in the sound
        self.slack = 1.0   # above 1 when you pause longer than most people; see tuning.slack
        self.lately = deque(maxlen=3 * RATE // 1600)

    def start(self, begin, patience, by_key=False):
        self.by_key = by_key   # `begin` looks at it
        if begin():
            self.speech.reset()
            self.owner.reset()
            self.capturing, self.spoke, self.quiet, self.total, self.patience = True, False, 0.0, 0.0, patience
            self.recording, self.wait, self.talked_until, self.words = [], None, 0.0, Spoken()
            if self.group:
                self.group.stop()
            self.group = self.gather() if self.gather else None

    def feed(self, block):
        if not self.capturing:
            self.lately.append(block)
            if self.wake.heard_in(block) and self.may_be_you() or self.wake.weak and self.known_voice(self.wake.weak):
                self.wake.reset()
                self.wake.near_miss = None   # it came close on the way to waking up, which is no miss
                self.call_voice = self.likeness(1.5) if self.owner.knows_voices else None
                self.yours = self.call_voice is None or self.call_voice >= SURE_WHEN_TINY   # then it is worth telling you what went wrong
                self.call = self.the_call()
                self.lately.clear()
                self.called = True   # `begin` looks at it
                self.start(self.begin, self.config['no_speech_seconds'])
                self.called = self.capturing   # it could refuse, and then the next message is not about this call
            return
        self.listen(block)

    def call_by_key(self):
        """You pressed the key instead of saying the name. It is your keyboard, so it is worth telling you what went wrong; whose voice it is, only your words can tell."""
        self.wake.reset()
        self.wake.near_miss = None
        self.lately.clear()
        self.call_voice = self.call = None
        self.called = self.yours = True
        self.start(self.begin, self.config['no_speech_seconds'], by_key=True)
        self.called = self.capturing

    def the_call(self):
        """The name as you just said it, without the silence around it."""
        if not self.owner.knows_voices:
            return None
        self.speech.reset()
        pieces, words = list(self.lately)[-20:], Spoken()
        for place, piece in enumerate(pieces):
            words.add(place, self.speech.active(piece))
        return words.sound(pieces)

    @property
    def said(self):
        """Your words without silence. The end of the name does not count: it would let your call speak for somebody else."""
        return self.words.sound(self.recording, REST_OF_THE_NAME * 10 if self.called and not self.by_key else 0)

    def drop(self):
        """Ends in the middle, without a message."""
        self.capturing = self.called = False
        self.wake.reset()

    @property
    def only_the_name(self):
        return self.called and not self.by_key and self.talked_until <= REST_OF_THE_NAME

    def likeness(self, seconds):
        return self.owner.likeness(np.concatenate(self.lately)[-int(seconds * RATE):])

    def may_be_you(self):
        """A television or another person can say something that sounds like the name. A second try always counts, so you are never locked out."""
        if self.bar is None or not self.owner.knows_voices:
            return True
        if self.wake.clock - self.ignored_at <= TRY_AGAIN or self.likeness(1.5) >= self.bar / (1 + (self.wake.closest <= self.wake.threshold - CLEAR_CALL)):
            return True
        self.ignored_at, self.ignored = self.wake.clock, True
        return False

    def known_voice(self, seconds):
        return self.owner.knows(np.concatenate(self.lately)[-int(seconds * RATE):])

    def called_again(self):
        """Whether the whole short message was only the name once more, said because nothing seemed to happen."""
        if not self.spoke or self.owner.seconds > 2:
            return False
        self.wake.reset()
        found = any([self.wake.heard_in(block) for block in self.recording])   # a clear call only: a short message must not get lost
        self.wake.reset()
        self.wake.near_miss = None
        return bool(found)

    def listen(self, block):
        self.recording.append(block)
        seconds = len(block) / RATE
        self.total += seconds
        talking = self.speech.active(block)
        self.words.add(len(self.recording) - 1, talking)
        if talking:
            self.owner.listen(block)
        if self.group:
            self.group.add(block, talking)
        together, longest_message = self.config['group'], GROUP_SECONDS if self.config['group'] else MESSAGE_SECONDS
        # Somebody else talking counts as silence, so they cannot keep your message open. In a group they may.
        if talking and (together or not self.owner.somebody_else):
            self.spoke, self.quiet, self.wait, self.talked_until = True, 0.0, None, self.total
        else:
            self.quiet += seconds
            if self.wait is None and self.spoke and not talking:
                longest = self.config['end_silence_seconds']
                self.wait = min(longest, self.slack * self.turn.silence_needed(np.concatenate(self.recording[-80:]), longest)) if self.turn and not together else longest   # in a group the next one may just be about to answer
        # The end of the name itself is not your message yet: you still get the full time to begin.
        limit = (self.wait or self.config['end_silence_seconds']) if self.spoke and not self.only_the_name else self.patience
        if self.quiet >= limit or self.total >= longest_message or self.owner.hopeless and not together:
            self.over('silence' if self.quiet >= limit else 'too long' if self.total >= longest_message else 'another voice')

    def over(self, reason):
        """Your message is complete."""
        self.capturing, self.reason = False, reason
        self.wake.reset()
        self.owner.decide(self.said, self.call if self.called else None)
        # A group's message counts when you called for it yourself, or when you spoke in it.
        self.end(self.spoke, self.owner.heard or self.config['group'] and self.called and self.yours)
        self.called = False
