"""The speaking half of the background program: what to say next, and what a spoken command does."""
import itertools
import json
import random
import time

import numpy as np

from friday.logic import choices, reminders
from friday.logic.channel import Refused
from friday.outside import programs, state, voice
from friday.outside.state import open_questions
from friday.rules import settings
from friday.rules.languages import LANGUAGES
from friday.rules.sound import RATE

ECHO_SECONDS = 0.2      # the speakers and the room are still sounding just after playback
SEND_NOW_AFTER, SEND_NOW_UNTIL = 0.5, 10   # seconds after your message: Claude Code must have taken it in first
STILL_WORKING = 90, 300, 600, 900   # seconds without a word from Claude until the assistant says that it goes on, each time. Half of the answers take longer than 109 seconds; with 60, 120, 180 ... it said so 96 times for 58 answers
ON_IT_SECONDS = 3       # a quick answer needs no "I'm on it"
QUESTION_SECONDS = 10   # a question that had to wait longer than this is left to the keyboard
ANSWER_SECONDS = 9      # to say yes or no to a permission question
CLAUDE_TAKES_IT_BACK = 0.6   # seconds until Claude Code has dropped the words "cancel that" themselves
REMINDERS_EVERY = 1     # seconds
REMINDER_AGAIN, REMINDER_RARELY = 60, 600   # seconds until a reminder that no voice could say is tried again: twice as long each time, up to the second
SOFTER = 0.6            # how loud the assistant speaks late in the evening and at night
FORGOTTEN = 3600        # a turn that never ended, for example because its window was closed


class Varied:
    """Picks a sentence, each one once before any comes again and never the same twice in a row."""

    def __init__(self):
        self.left, self.last = {}, {}

    def pick(self, choices):
        key = tuple(choices)
        if not self.left.get(key):
            self.left[key] = random.sample(key, len(key))
            if len(key) > 1 and self.left[key][-1] == self.last.get(key):
                self.left[key].reverse()
        self.last[key] = self.left[key].pop()
        return self.last[key]


class Speaking:
    """A part of `Listener`, which holds everything that is shared with the listening half."""

    def next_item(self):
        """What to say next as (audio pieces, whether to listen afterwards), or None. What waits in the queue comes first, then these in their order."""
        if waiting := sorted(state.QUEUE.glob('*.json')):
            return self.from_queue(waiting[0])
        return self.on_it() or self.reminder() or self.long_work()

    def from_queue(self, file):
        text, self.ready_at = state.patiently(file.read_text, encoding='utf-8'), None
        state.remove(file)   # first of all: a damaged one must not come again and again
        item = json.loads(text)
        if 'command' in item:
            return self.obey(item['command'], bool(item.get('working')))
        if 'question' in item:
            return self.question_aloud(item)
        if 'text' in item:
            if self.sent_at:
                state.log(f'answered after {time.monotonic() - self.sent_at:.0f} s')
                self.sent_at = None
            state.write_atomic(state.LAST, item['text'])
            self.ready_at = int(file.name.split('-')[0]) / 1e9   # when the line was there
            return voice.synthesize(item['text'], self.config), True
        self.again = bool(item.get('again'))
        return iter([self.sentence(item['phrase'])]), self.again

    def sentence(self, name):
        """One of the fixed sentences in your language; of several, another one each time."""
        words = LANGUAGES[self.config['language']][name]
        return voice.phrase(words if isinstance(words, str) else self.varied.pick(words), self.config)

    def question_aloud(self, item):
        name = str(item['reply'])
        if not name.isdigit():
            return None
        if self.answers is None or time.time_ns() - int(name) > QUESTION_SECONDS * 10 ** 9:
            self.reply('none', item['reply'])
            return None
        return self.ask(item, self.sentence(item['question'])), False

    def on_it(self):
        try:
            if time.time() - state.ON_IT.stat().st_mtime < ON_IT_SECONDS:
                return None
        except FileNotFoundError:
            return None
        state.remove(state.ON_IT)
        return iter([self.sentence('on_it')]), False

    def reminder(self):
        if time.monotonic() - self.reminded < REMINDERS_EVERY or state.PAUSED.exists():
            return None
        self.reminded = time.monotonic()
        if not (reminder := reminders.due()):
            return None
        state.log('a reminder was due')
        self.reminding = reminder
        return voice.synthesize(LANGUAGES[self.config['language']]['reminder'].format(text=reminder[1]), self.config), False

    def long_work(self):
        """News from Claude, or at least that it goes on."""
        if not self.config['updates'] or settings.is_quiet(self.config):
            return None
        if news := self.progress.news():
            return voice.synthesize(news, self.config), False
        return (iter([self.sentence('still_working')]), False) if self.takes_long() else None

    def takes_long(self):
        """Whether you have been waiting for a spoken answer without hearing anything, so that silence never looks like a failure."""
        if state.PAUSED.exists() or open_questions():
            return False
        began = 0
        for turn in state.TURNS.glob('*'):
            try:
                began = max(began, turn.stat().st_mtime)
            except OSError:
                pass
        waited = time.time() - began
        told, times = self.assured if self.assured[0] == began else (began, 0)
        if waited > FORGOTTEN or times >= len(STILL_WORKING):
            return False
        if min(waited, time.monotonic() - self.said_at) < STILL_WORKING[times]:
            return False
        self.assured = told, times + 1
        state.log(f'no answer for {waited:.0f} s; said that it is still working')
        return True

    def send_now(self):
        """Claude Code keeps a message until its present step is over. This makes it read yours at once; a running command goes on in the background."""
        try:
            age = time.time() - state.SEND_NOW.stat().st_mtime
        except OSError:
            return
        if age < SEND_NOW_AFTER:
            return
        ready = self.within_reach() == self.target and self.target and not open_questions() and not self.conversation.capturing
        if ready or age > SEND_NOW_UNTIL:
            state.remove(state.SEND_NOW)
        if ready:
            state.log('Claude was busy; asked it to read your message now' if self.press_send_now(self.target) else 'Windows refused the keys for "send now"')

    def ask(self, item, audio):
        yield audio
        voice.tone(880, 1175)   # your turn
        self.answers.reset()
        self.answer_time, self.question = ANSWER_SECONDS, item['reply']

    @staticmethod
    def reply(answer, name):
        state.write_atomic(state.ANSWERS / name, answer)

    def hear_answer(self, block):
        """Your yes or no. The question on the screen stays open when neither is heard."""
        answer = self.answers.heard_in(block)
        self.answer_time -= len(block) / RATE
        if answer or self.answer_time <= 0:
            state.log(f'your answer to the permission question: {answer or "not heard"}; {self.answers.details()}')
            self.reply(answer or 'none', self.question)
            voice.tone(*{'yes': (880, 1175), 'no': (440, 330)}.get(answer, (300,)))
            self.question = None
            self.conversation.wake.reset()

    def cancel_work(self, working):
        """Escape stops Claude, as if you had pressed it. Only in the window you just spoke to, and never into a question."""
        time.sleep(CLAUDE_TAKES_IT_BACK)
        if not working or open_questions() or self.within_reach() != self.target:
            return False
        state.log('you cancelled the work')
        self.sent_at = None
        return self.press_stop(self.target)

    def obey(self, command, working=False):
        if command == 'repeat' and state.LAST.exists():
            return voice.synthesize(state.patiently(state.LAST.read_text, encoding='utf-8'), self.config), True
        entry = LANGUAGES[self.config['language']]
        answer, listen = self.carry_out(command, working)
        return iter([voice.phrase(entry[answer], self.config)]), listen

    def carry_out(self, command, working):
        """Returns the sentence that answers it, and whether to go on listening."""
        if command == 'repeat':
            return 'nothing_to_repeat', True
        if command == 'cancel':
            return 'cancelled' if self.cancel_work(working) else 'nothing_to_cancel', True
        if command == 'snooze':
            return 'snoozed' if reminders.snooze() else 'nothing_to_snooze', True
        if command == 'sleep':
            return 'sleeping', False
        if command == 'off':
            self.leaving = True
            return 'switched_off', False
        if command == 'settings':
            programs.begin_window('open')
            return 'okay', False
        return self.change_setting(command), True

    def change_setting(self, command):
        """Returns the sentence that answers it."""
        if command in ('slower', 'faster', 'normal_speed'):
            self.config = choices.speed(command.removesuffix('_speed'))
        elif command in choices.LISTENS:
            try:
                choices.listen_to(command)
            except Refused:   # saying "okay" would be a promise that nobody keeps: everybody would still count as you
                return 'voice_not_known'
        elif command in ('group', 'alone'):
            state.save_config(group=command == 'group')
        return 'okay'

    def speak_forever(self):
        me = self.speaker = object()
        while self.speaker is me:   # otherwise another one took over, see check_up
            if self.conversation.capturing or self.question:
                time.sleep(0.05)
                continue
            try:
                item = self.next_item()
                if item is None:
                    time.sleep(0.05)
                    continue
                self.say(*item)
            except Exception as error:
                state.log(f'could not speak: {error!r}')
                if self.reminding:   # it is still in the list
                    self.reminding, self.reminded = None, time.monotonic() + self.reminder_pause
                    self.reminder_pause = min(REMINDER_RARELY, 2 * self.reminder_pause)
                voice.tone(300, 300)
            finally:
                item = None   # a voice that makes the next sentence ahead stops when nobody has the line any more
                if self.speaker is me:
                    self.speaking.clear()
                if self.leaving:   # also when the goodbye could not be spoken
                    state.end_listener()

    def say(self, pieces, listen):
        """The first piece is made before the assistant counts as speaking, so that it hears you until then."""
        ready_at, self.ready_at = self.ready_at, None
        first = next(pieces, np.zeros(0, dtype=np.float32))
        if ready_at:
            state.log(f'the voice began {max(0, time.time() - ready_at):.1f} s after the line was ready')
        while self.conversation.capturing:
            time.sleep(0.05)
        self.interrupted.clear()
        self.talking_over.reset()
        self.progressed = self.said_at = time.monotonic()
        self.speaking.set()
        softer = SOFTER if settings.is_late() else 1
        to_the_end = voice.play((piece * softer for piece in itertools.chain([first], pieces)), self.interrupted, self.sounded)
        if self.reminding:
            reminders.said(self.reminding)
            self.reminding, self.reminder_pause = None, REMINDER_AGAIN
        time.sleep(ECHO_SECONDS)
        if listen or not to_the_end:
            self.reply_finished.set()

    def sounded(self, level, pitches):
        self.progressed = time.monotonic()
        self.live.show('speaking', level, pitches)
