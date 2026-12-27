"""From your call to the end of your message: when it begins, when it is over, and what of it was said."""
from collections import deque

import numpy as np

from friday.rules.manner import LOWEST_BAR
from friday.rules.sound import RATE


REST_OF_THE_NAME = 0.8   # seconds after waking up in which a sound may still be the end of the name
CLEAR_CALL = 0.10        # for a call this much better than needed, half a likeness is enough
TRY_AGAIN = 10           # seconds in which a second call counts after one was ignored

SURE_WHEN_TINY = 0.42    # likeness of a known voice in about a second of speech, measured; see speaker.py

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
        self.call_voices, self.ignored_voice = [], None   # how alike this call was, and one just before it that was ignored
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
                self.call_voices = self.voices_of_the_calls()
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
        self.call_voice = self.call = self.ignored_voice = None
        self.call_voices = []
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
        if self.wake.clock - self.ignored_at <= TRY_AGAIN:
            return True
        likeness = self.likeness(1.5)
        if likeness >= self.bar / (1 + (self.wake.closest <= self.wake.threshold - CLEAR_CALL)):
            return True
        self.ignored_at, self.ignored, self.ignored_voice = self.wake.clock, True, likeness
        return False

    def voices_of_the_calls(self):
        """For learning how your calls sound. One that was ignored a moment ago was yours as well, when your message follows now. If only the calls above the limit counted, it would go up with each of them:
        simulated with 500 calls, 11 to 14 % of your own were ignored then, and 6 to 7 % with this. Something that is like nobody was a noise."""
        before, self.ignored_voice = self.ignored_voice, None
        counts = before is not None and before >= LOWEST_BAR and self.wake.clock - self.ignored_at <= TRY_AGAIN
        return [*([before] if counts else []), *([] if self.call_voice is None else [self.call_voice])]

    def known_voice(self, seconds):
        return self.owner.knows(np.concatenate(self.lately)[-int(seconds * RATE):])

    def called_again(self):
        """Whether the whole short message was only the name once more, said because nothing seemed to happen."""
        if not self.spoke or self.owner.seconds > 2:
            return False
        return bool(self.wake.is_in(self.recording))   # a clear call only: a short message must not get lost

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
