"""Whose voice is it? Compares speech with voiceprints of you and your friends. They never leave this computer."""
import re
import unicodedata

import numpy as np
import sherpa_onnx

from friday.state import FRIENDS, HOME, log
from friday.wake import MODELS, RATE, SURE_WHEN_TINY, if_readable, write_arrays
from friday.words import bare

VOICEPRINT, LEARNED = HOME / 'voiceprint.npy', HOME / 'voiceprint-learned.npy'
WINDOW, SHORTEST, STEP = 2 * RATE, RATE, RATE // 2
# Similarity: 1 = identical. Measured on 30 Telugu speakers, in quiet and in noise.
SURE, SURE_WHEN_SHORT, ONE_PERSON = 0.64, 0.50, 0.44
STEADY, STEADY_PARTS = 0.60, 4   # or: the better half of a longer message is this close on average
# A message of 2 to 5 seconds has few moments to reach SURE, so it is judged once more as a whole. Measured on Telugu speakers in a room with noise and echo
# (80 messages of their own and 2,100 comparisons with strangers for each length): 69 to 93 % of their own pass instead of 46 to 81 %, and about 1 % of the
# strangers' ones. The longer it is, the closer strangers get. Never add the call to it: when you call and somebody else speaks, your call would carry
# their message through (5 %).
SHORT_MESSAGE, SURE_AS_A_WHOLE, SURE_AFTER_3_SECONDS = 5, 0.55, 0.58
# A longer one, too, but then the whole has to be as close as a single moment. Measured on 43 Telugu speakers, two thirds in noise or in another tone, with 39,000 comparisons with strangers. Messages of 5.8, 7.5 and
# 11 seconds: 58, 62 and 51 % of their own pass instead of 54, 57 and 48 %, and 0.60, 0.60 and 0.13 % of the strangers' instead of 0.58, 0.56 and 0.11 %. With 0.60 it would be 64, 69 and 55 %, but 0.93 and 1.02 % of the strangers.
LONG_MESSAGE, SURE_AS_A_LONG_WHOLE = 12, 0.64
TINY = 0.4               # seconds: a "yes" is long enough to judge once the message is over
# A word or two, such as "turn off": judged as it was said, with its beginning and without the silence behind it. If you called just before, it is also compared with that call: the same
# mouth, room and minute. WORD_SECONDS is the length of the sound that is compared, about half a second more than the word. Measured with 645 calls and words of 43 Telugu speakers, two thirds in
# noise, and 26,000 pairs of strangers. Words of 0.45, 0.6, 0.8, 1.1 and 1.6 seconds: 37, 51, 60, 73 and 90 % of your own pass, and 0.4 to 1.4 % of the strangers. Before, when silence was
# compared, too: 21, 34, 47, 64 and 90 %, and 0.3 to 3.6 % of the strangers.
WORD = 2.0
WORD_SECONDS, WORD_ALONE, WORD_AFTER_CALL = (0.65, 0.85, 1.1, 1.4, 1.9), (0.46, 0.47, 0.48, 0.51, 0.56), (0.44, 0.44, 0.45, 0.47, 0.50)
CLEARLY_OTHER = 0.35     # only this counts as silence: a soft or noisy moment of your own voice must not end your message
GIVE_UP_SECONDS = 15     # speech without a known voice in it; shorter would cut you off before the match is certain
TALKING_OVER = 0.50      # your voice on top of the assistant's own, twice in a row: its own voice alone never got there in 56 tries
NOISE_DB = 8
STILL_YOU = 0.66         # what it takes to learn from a message
# You sound different when you are tired, in a hurry or happy, so several of your tones are remembered. Measured on 22 Telugu speakers: in a slightly
# lower or higher tone 73 and 82 % were recognised instead of 0 and 36 %, and 1.2 % instead of 1.0 % of the strangers. Every tone has
# to resemble the recording you made yourself, so that the memory cannot drift to somebody else.
# When you say yourself that a message was yours, it may be less like the first recording. Of refused messages 61 % of a person's own are this close and 8 % of strangers', so a click on a television mostly teaches nothing.
# Afterwards 98 instead of 32 % of the messages in that tone pass, and 1.2 instead of 0.5 % of the strangers.
CONFIRMED = 0.45
STILL_LIKE_THE_FIRST, SAME_TONE, MOST_TONES = 0.60, 0.88, 8

# Not a friend's name, however it is written ("me!" becomes "me"): a voice with it would count as yours.
YOU = 'me', 'user', 'the user', 'the owner', 'a group'


def _unit(vector):
    return vector / np.linalg.norm(vector)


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
        return _unit(np.array(self.model.compute(stream)))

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
        return np.array([_unit(parts.sum(axis=0)), _unit(self._parts(_with_noise(speech)).sum(axis=0))])


class Owner:
    """Follows one recording and says whether a known person is speaking, and who."""
    knows_voices = True

    def __init__(self, voices, people):
        self.voices, self.people = voices, people
        self.reset()

    def reset(self):
        self.speech, self.fresh, self.seconds = np.zeros(0, dtype=np.float32), 0, 0.0
        self.heard, self.somebody_else, self.full, self.best, self.who = False, False, False, 0.0, ''
        self.scores, self.message = [], np.zeros(0, dtype=np.float32)

    def compare(self, audio):
        """(likeness, name) of the closest known person."""
        heard = self.voices.describe(audio)
        return max((float((prints @ heard).max()), name) for name, prints in self.people.items())

    def listen(self, block):
        self.speech = np.concatenate([self.speech, block])[-WINDOW:]
        self.fresh += len(block)
        self.seconds += len(block) / RATE
        if self.seconds <= LONG_MESSAGE:
            self.message = np.concatenate([self.message, block])
        if self.fresh < STEP or len(self.speech) < SHORTEST:
            return
        self.fresh = 0
        likeness, who = self.compare(self.speech)
        full = len(self.speech) == WINDOW
        if full and not self.full:  # one second says little; two seconds replace that first guess
            self.full, self.heard, self.best = True, False, 0.0
        if likeness > self.best:
            self.best, self.who = likeness, who
        self.heard |= likeness >= (SURE if full else SURE_WHEN_SHORT)
        if full:
            self.scores.append(likeness)
        self.somebody_else = full and likeness < CLEARLY_OTHER

    def decide(self, word=None, call=None):
        """Called when the message is over: an answer like "yes" is too short to be judged before that. `word`: all that was said, without silence; `call`: the call before it."""
        if not self.heard and word is not None and TINY * RATE <= len(word) <= WORD * RATE:
            self.judge_word(word, call)
        self.heard |= self.steady
        if not self.heard and self.full and self.seconds <= LONG_MESSAGE:
            likeness, who = self.compare(self.message)
            self.heard = likeness >= (SURE_AS_A_WHOLE if self.seconds <= 3 else SURE_AFTER_3_SECONDS if self.seconds <= SHORT_MESSAGE else SURE_AS_A_LONG_WHOLE)
            if self.heard or likeness > self.best:
                self.best, self.who = likeness, who

    def judge_word(self, word, call):
        heard = self.voices.describe(word)
        self.best, self.who = max((float((prints @ heard).max()), name) for name, prints in self.people.items())
        limits, score = WORD_ALONE, self.best
        if call is not None and len(call) >= TINY * RATE:
            called = self.voices.describe(call)
            if float((self.people[self.who] @ called).max()) >= SURE_WHEN_TINY:   # only a call by the same person says something
                limits, score = WORD_AFTER_CALL, (self.best + float(called @ heard)) / 2
        self.heard = score >= np.interp(len(word) / RATE, WORD_SECONDS, limits)

    def likeness(self, audio):
        """How much about a second of speech, such as the wake phrase itself, sounds like a known voice."""
        return self.compare(audio)[0] if len(audio) >= RATE // 2 else 0.0

    def knows(self, audio):
        return self.likeness(audio) >= SURE_WHEN_TINY

    @property
    def steady(self):
        """One lucky moment can be anybody's; a whole message that stays close is yours, even without a perfect moment."""
        better_half = sorted(self.scores)[len(self.scores) // 2:]
        return len(self.scores) >= STEADY_PARTS and sum(better_half) / len(better_half) >= STEADY

    @property
    def hopeless(self):
        return not self.heard and self.seconds >= GIVE_UP_SECONDS and not self.steady


class Anyone:
    """Used until a voiceprint exists, or when everybody may talk: every voice counts."""
    knows_voices, heard, somebody_else, hopeless, best, seconds, who = False, True, False, False, 1.0, 0.0, ''

    def reset(self):
        self.seconds = 0.0

    def knows(self, audio):
        return False

    def listen(self, block):
        self.seconds += len(block) / RATE

    def decide(self, word=None, call=None):
        pass


class TalkingOver:
    """Notices a known person speaking while the assistant itself is speaking."""

    def __init__(self, owner, speech):
        self.owner, self.speech = owner, speech
        self.reset()

    def reset(self):
        self.speech.reset()
        self.heard, self.fresh, self.matches = np.zeros(0, dtype=np.float32), 0, 0

    def heard_in(self, block):
        if not self.owner.knows_voices or not self.speech.active(block):
            return False
        self.heard = np.concatenate([self.heard, block])[-3 * RATE // 2:]
        self.fresh += len(block)
        if self.fresh < STEP or len(self.heard) < RATE:
            return False
        self.fresh = 0
        self.matches = self.matches + 1 if self.owner.compare(self.heard)[0] >= TALKING_OVER else 0
        return self.matches >= 2


def _rows(path):
    return np.atleast_2d(np.load(path))


def friend_file(name):
    # The vowel signs of Telugu and Hindi are no letters for Python. Without them two friends would be one file: రాము, రమా and రమ.
    safe = ''.join(sign for sign in unicodedata.normalize('NFC', name) if sign.isalnum() or sign in ' _-' or unicodedata.category(sign) in ('Mn', 'Mc')).strip()
    return FRIENDS / f'{safe}.npy' if re.search(r'\w', safe) and not _means_you(safe) else None


def _means_you(name):
    """Also with an accent, or in letters that only look different."""
    plain = bare(name).lower()
    return ' '.join(re.sub(r'[^\w -]', '', plain).replace('_', ' ').replace('-', ' ').split()) in YOU


def friends():
    files = sorted(FRIENDS.glob('*.npy'))
    if wrong := [path.stem for path in files if _means_you(path.stem)]:
        log(f'left out {len(wrong)} voice of a friend whose name would make it yours')
    known = {path.stem: if_readable(_rows, path) for path in files if not _means_you(path.stem)}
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
