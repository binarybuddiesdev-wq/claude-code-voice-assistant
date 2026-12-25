"""Whose voice it is, judged from how alike two voiceprints are. All limits were measured."""
import re

import numpy as np

from friday.rules.conversation import SURE_WHEN_TINY
from friday.rules.sound import RATE
from friday.rules.words import bare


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


def unit(vector):
    return vector / np.linalg.norm(vector)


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


def means_you(name):
    """Also with an accent, or in letters that only look different."""
    plain = bare(name).lower()
    return ' '.join(re.sub(r'[^\w -]', '', plain).replace('_', ' ').replace('-', ' ').split()) in YOU
