"""The background program: listens for the wake phrase and speaks the queued replies."""
import itertools
import json
import queue
import random
import subprocess
import sys
import threading
import time

import numpy as np
import sounddevice

from friday import answers, claude_settings, live, reminders, state, stt, tuning, voice, window
from friday.languages import LANGUAGES
from friday.progress import Progress
from friday.speaker import CLEARLY_OTHER, STILL_YOU, TalkingOver, learn_from, load_owner, tones_known
from friday.turn import Turn
from friday.wake import RATE, SURE_WHEN_TINY, Conversation, Speech, learn_template, listen_for_names

BLOCK = RATE // 10
SENSITIVITY = {'easy': 0.04, 'normal': 0.0, 'strict': -0.06}
ECHO_SECONDS = 0.2      # the speakers and the room are still sounding just after playback
ECHO_AFTER_COMMAND = 0.6   # the same for speech from a command, whose end is noticed a little later
SEND_NOW_AFTER, SEND_NOW_UNTIL = 0.5, 10   # seconds after your message: Claude Code must have taken it in first
STILL_WORKING = 60, 120, 180, 240, 300, 300, 300, 300   # seconds without a word from Claude until Friday says that it goes on, each time
ON_IT_SECONDS = 3       # a quick answer needs no "I'm on it"
SHORT_ANSWER = 4        # seconds of speech; Claude Code does not send fewer than three words by itself
TRANSCRIPT_SECONDS = 2.5
LEARN_SECONDS, LEARN_AGAIN = 8, 180
SPEED_STEP, FASTEST = 12, 48
QUESTION_SECONDS = 10   # a question that had to wait longer than this is left to the keyboard
ANSWER_SECONDS = 9      # to say yes or no to a permission question
LOAD_SECONDS = 60       # until speech-to-text is in memory
OPEN_TRIES = 3          # the widget is not opened again and again when it cannot start
ASLEEP = 5              # seconds without the clock and the sound moving together: the laptop slept
SILENT, SILENT_AGAIN = 10, 60   # seconds of digital silence, which no working microphone gives, until it is opened again
STUCK = 60              # a voice that made no progress for so long will not go on
FORGOTTEN = 3600        # a turn that never ended, for example because its window was closed


def microphone(blocks):
    def on_audio(data, _frames, _time, _status):
        blocks.put(np.frombuffer(data, dtype=np.float32).copy())

    return sounddevice.RawInputStream(samplerate=RATE, channels=1, dtype='float32', blocksize=BLOCK, callback=on_audio)


def in_background(work, *details):
    def run():
        try:
            work(*details)
        except Exception as error:
            state.log(f'{work.__name__} failed: {error!r}')
    threading.Thread(target=run, daemon=True).start()


CLAUDE_TAKES_IT_BACK = 0.6   # seconds until Claude Code has dropped the words "cancel that" themselves
TRIED_LATELY = 120   # seconds in which a message that was not taken counts as a first try of the next one
CARRIED_ON = 25       # pieces of sound after a message was sent in which going on means that it was sent too early
REMINDERS_EVERY = 1  # seconds
SOFTER = 0.6         # how loud Friday speaks late in the evening and at night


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


def open_questions(kinds=('asked', 'shown', 'voice')):
    """Claude Code windows where a permission question may be on the screen."""
    found = []
    for file in state.ASKING.glob('*'):
        if state.question_kind(file) in kinds:
            found.append(file)
    return found


def question_times():
    """When each open question was last marked, to notice the ones that come while you speak."""
    found = {}
    for file in open_questions():
        try:
            found[file] = file.stat().st_mtime_ns
        except OSError:   # answered at this moment
            pass
    return found


class Listener:
    def __init__(self):
        self.missed, self.from_elsewhere = [], False   # when your messages were not taken; whether you called from another program
        self.target, self.interrupted, self.speaking = None, threading.Event(), threading.Event()
        self.talking, self.reply_finished, self.learned_at = False, threading.Event(), -LEARN_AGAIN
        self.turn, self.transcriber, self.progress = Turn(), None, Progress()
        self.live, self.sent_at = live.Writer(), None
        self.leaving = False   # you said "turn off"
        self.again, self.trouble, self.speaker, self.progressed = False, None, None, time.monotonic()
        self.varied, self.reminded = Varied(), 0.0
        self.after_sending = None   # the sound just after a message was sent, see watch_for_more
        self.widget, self.opened, self.look_at = None, 0, 0.0   # its program, how often it was opened, the next check_up
        self.said_at, self.assured = -max(STILL_WORKING), (0, 0)   # the last sound; for which turn it said how often that it is still working
        self.question, self.answer_time = None, 0.0   # the reply file of a question just asked aloud
        self.watched, self.asked_before = set(), {}   # questions seen on the screen; those from before you began to speak
        self.load()

    def load(self):
        self.config, self.loaded = state.load_config(), self.config_time()
        wake = listen_for_names(SENSITIVITY[self.config['sensitivity']])
        owner = load_owner(self.config['listen_to'])
        self.conversation = Conversation(wake, Speech(), owner, self.begin,
                                         self.end, self.config, self.turn if self.config['smart_end'] else None)
        self.conversation.bar = tuning.voice_bar() if self.config['learn'] else None
        self.conversation.slack = tuning.slack() if self.config['learn'] else 1.0
        self.talking_over = TalkingOver(owner, Speech())
        self.answers = answers.Answers(owner) if owner.knows_voices and answers.known() else None
        self.private = self.config['private'] and stt.ready()
        if not self.private:
            self.transcriber = None
        elif self.transcriber is None or self.script != self.config['you_speak']:
            self.transcriber, self.script = None, self.config['you_speak']
            in_background(self.load_transcriber)

    def load_transcriber(self):
        self.transcriber = stt.Transcriber(self.config['you_speak'])

    @staticmethod
    def config_time():
        return state.CONFIG.stat().st_mtime if state.CONFIG.exists() else 0

    # Listening to you

    def open_microphone(self):
        """In private mode Friday records by itself, so Claude Code's voice input stays closed."""
        return self.private or window.press()

    def begin(self):
        if self.config['private'] and not self.private:   # never fall back to sending the sound somewhere
            state.log('woke up, but private mode is not ready on this computer: friday private on')
            voice.tone(300)
            return False
        previous, self.target, elsewhere = self.target, window.claude_window(), False
        if not self.target and self.config['any_window'] and not open_questions(('shown',)):
            self.target = window.go_to_claude(previous)
            elsewhere = bool(self.target)
            state.log('brought Claude Code to the front' if self.target else 'no Claude Code window could be opened')
        if not self.target:
            state.log('woke up, but the active window is not running Claude Code')
            self.explain('open_claude', again=False)
            return False
        if open_questions(('shown',)):  # the voice key would answer the question
            state.log('woke up, but a permission question is open')
            state.queue_speech(phrase='answer_first')
            return False
        state.log(f'woke up (distance {self.conversation.wake.closest:.2f}, limit {self.conversation.wake.threshold:.2f})')
        self.asked_before, self.from_elsewhere = question_times(), elsewhere
        if not self.open_microphone():
            state.log('woke up, but Windows refused the key press')
            voice.tone(300)
            return False
        window.touched(window.TYPING_KEYS)   # from now on: did you type somewhere?
        voice.tone(880, 1175)
        return True

    def begin_follow_up(self):
        """The next turn of a conversation: only in the window you were already talking to."""
        self.asked_before, self.from_elsewhere = question_times(), False
        if open_questions(('shown',)) or not self.back_to_target() or not self.open_microphone():
            self.talking = False
            return False
        window.touched(window.TYPING_KEYS)
        voice.tone(880, 1175)
        return True

    def back_to_target(self):
        """In private mode your words are still here when another window came to the front, so nothing needs to be lost."""
        if window.claude_window() == self.target:
            return True
        if not self.private or not self.config['any_window'] or not self.target or window.touched(window.TYPING_KEYS):
            return False   # you are typing somewhere else: do not take the keyboard away
        return window.go_to_claude(self.target) == self.target

    def asked_meanwhile(self):
        """A permission question came in this window while you spoke. Claude Code stops recording then, and a key would answer the question."""
        return any(self.asked_before.get(file) != at and window.holds(self.target, state.question_owner(file)) for file, at in question_times().items())

    def cancel_recording(self):
        """Claude Code records until a key ends it, for up to ten minutes and also behind another window, so it is not simply left alone."""
        here = window.claude_window() == self.target
        if not here and self.target and self.config['any_window'] and not window.touched(window.TYPING_KEYS):
            here = window.go_to_claude(self.target) == self.target
        if here:
            window.press(window.VK_ESCAPE)
        else:   # you are typing somewhere else: do not take the keyboard away
            state.log('Claude Code may still be recording; look for its red REC')

    def explain(self, phrase, again=True):
        """Says why nothing happened, and listens once more. When it was not you who called, a tone is enough."""
        if self.conversation.called and self.conversation.yours:
            state.queue_speech(phrase=phrase, again=again)
        else:
            voice.tone(300)

    def end(self, spoke, mine):
        self.talking = spoke and mine
        chat = self.conversation
        if not self.private and self.asked_meanwhile():
            state.log('a permission question came while you were speaking; nothing was sent')
            self.talking = False
            if spoke and mine:
                state.queue_speech(phrase='answer_first')
            return
        again = chat.called and chat.called_again()
        if again or chat.called and not mine and (not spoke or chat.only_the_name):
            state.log(f'{"you called again" if again else "you called, but I heard no message"}; {self.details()}')
            self.talking = False
            if not self.private:
                self.cancel_recording()
            self.explain('go_ahead' if again else 'not_caught')
            return
        if not self.private and window.claude_window() != self.target:
            state.log('the active window changed while you were speaking; nothing was sent')
            self.talking = False
            self.cancel_recording()
            self.missed += [time.monotonic()] * (spoke and mine)
            self.explain('window_changed')
            return
        if spoke and not mine:
            state.log(f'that was not a voice I know (likeness {chat.owner.best:.2f}); nothing was sent; {self.details()}')
            if not self.private:
                window.press(window.VK_ESCAPE)
            if chat.called and (chat.yours or chat.owner.best >= CLEARLY_OTHER):   # it may well have been you: say so, and listen again
                chat.yours = True
                self.missed.append(time.monotonic())
                self.explain('not_known')
            else:
                voice.tone(440, 330)
            return
        if spoke:
            state.log(f'sent (likeness {chat.owner.best:.2f}{", " + chat.owner.who if chat.owner.who else ""}); {self.details()}')
            self.notice_manner(chat)
            if self.private:
                in_background(self.send_private, np.concatenate(chat.recording), chat.owner, chat.owner.who)
            else:
                state.write_atomic(state.VOICE_TURN, chat.owner.who)
            self.learn(chat)
            self.sent_at = time.monotonic()
            self.after_sending = [] if self.config['learn'] and chat.turn and chat.reason == 'silence' and chat.owner.who == 'me' else None
        if not self.private:
            window.press()
            if spoke and chat.owner.seconds < SHORT_ANSWER:
                in_background(self.finish_short_answer, self.target)
        voice.tone(660)

    def notice_manner(self, chat):
        """Lets Claude know what is special about this message, such as a faster way of talking. Judged on this computer; only a few words go along."""
        state.remove(state.MANNER)
        tries, self.missed = sum(time.monotonic() - at < TRIED_LATELY for at in self.missed), []
        if chat.owner.who not in ('me', ''):
            return
        signs = []
        try:
            if self.config['learn'] and chat.owner.who == 'me' and (manner := tuning.manner_of(np.concatenate(chat.recording[-300:]))):
                signs.append(f'they said this {manner} than usual')
        except Exception as error:   # your message matters more
            state.log(f'could not compare your way of talking: {error!r}')
        if tries:
            signs.append(f'this assistant did not take their last {"try" if tries == 1 else f"{tries} tries"}, so they had to say it again')
        if self.from_elsewhere:
            signs.append('they called while working in another program')
        if signs:
            state.write_atomic(state.MANNER, '; '.join(signs))

    def details(self):
        chat = self.conversation
        return f'ended by {chat.reason} after {chat.total:.0f} s, {chat.owner.seconds:.0f} s of speech; {chat.quiet:.1f} s after the last word'

    def watch_for_more(self, block):
        """When you simply go on after your message was sent, it was sent too early: wait a little longer from now on."""
        if self.after_sending is None:
            return
        self.after_sending.append(block)
        if len(self.after_sending) >= CARRIED_ON:
            sound, self.after_sending = self.after_sending, None
            in_background(self.was_it_too_early, sound, self.conversation.owner)

    def was_it_too_early(self, sound, owner):
        speech = Speech()
        spoken = [index for index, block in enumerate(sound) if speech.active(block)]
        too_early = len(spoken) >= 8 and spoken[0] <= 12 and owner.likeness(np.concatenate([sound[index] for index in spoken])) >= SURE_WHEN_TINY
        tuning.sent_too_early(too_early)
        if too_early:
            state.log(f'you were still talking when I sent it; from now on I wait {tuning.slack():.2f} times as long')
            self.loaded = None

    def finish_short_answer(self, target):
        """Presses Enter for a "yes" that Claude Code wrote down but did not send."""
        time.sleep(0.3)
        window.touched(window.TYPING_KEYS)
        time.sleep(TRANSCRIPT_SECONDS)
        waiting = state.VOICE_TURN.exists()
        if waiting and window.claude_window() == target and not open_questions() and not window.touched(window.TYPING_KEYS):
            window.press(window.VK_RETURN)

    def send_private(self, audio, owner, who):
        """Writes the words of known voices into Claude Code."""
        until = time.monotonic() + LOAD_SECONDS
        while self.transcriber is None:
            if time.monotonic() > until:
                state.log('nothing was written: speech-to-text on this computer did not start')
                voice.tone(300)
                return
            time.sleep(0.1)
        text = self.transcriber.text(stt.only_known(audio, owner))
        why = 'not_caught' if not text else 'answer_first' if open_questions() else 'window_changed' if not self.back_to_target() else None
        if why:
            state.log('nothing was written: ' + ('no words were understood' if not text else 'another window or a question is open'))
            state.queue_speech(phrase=why, again=why != 'answer_first')   # it was your voice, so you should know
            return
        state.write_atomic(state.VOICE_TURN, who)
        if window.type_text(text):
            time.sleep(0.15)  # a terminal takes an Enter that comes at once for part of a pasted text
            window.press(window.VK_RETURN)

    def learn(self, chat):
        """A message that was certainly yours teaches Friday your voice and your way of calling it."""
        owner = chat.owner
        if not self.config['learn'] or owner.who != 'me' or owner.best < STILL_YOU:
            return
        if chat.called:
            in_background(self.learn_calls, chat.wake.calls())
            if chat.call_voice is not None:
                tuning.call_was_yours(chat.call_voice)
                chat.bar = tuning.voice_bar()
        if owner.seconds >= LEARN_SECONDS and time.monotonic() - self.learned_at >= LEARN_AGAIN:
            self.learned_at = time.monotonic()
            in_background(self.learn_voice, owner, np.concatenate(chat.recording)[:30 * RATE])

    def learn_calls(self, calls):
        if any([learn_template(call) for call in calls]):
            state.log('learned from the way you just called')
            self.loaded = None  # load again before the next message

    def learn_voice(self, owner, audio):
        speech = Speech()
        blocks = [audio[i:i + BLOCK] for i in range(0, len(audio) - BLOCK + 1, BLOCK)]
        spoken = [block for block in blocks if speech.active(block)]
        if spoken and learn_from(owner.voices, np.concatenate(spoken)):
            state.log(f'learned a little more about your voice; it knows {tones_known()} of your tones now')
            self.loaded = None

    # Speaking to you

    def next_item(self):
        """What to say next as (audio pieces, whether to listen afterwards), or None."""
        entry = LANGUAGES[self.config['language']]
        waiting = sorted(state.QUEUE.glob('*.json'))
        if waiting:
            text = waiting[0].read_text(encoding='utf-8')
            state.remove(waiting[0])   # first of all: a damaged one must not come again and again
            item = json.loads(text)
            if 'command' in item:
                return self.obey(item['command'], bool(item.get('working')))
            if 'question' in item:
                too_late = str(item['reply']).isdigit() and time.time_ns() - int(item['reply']) > (QUESTION_SECONDS * 10 ** 9)
                if not str(item['reply']).isdigit():
                    return None
                if self.answers is None or too_late:
                    self.reply('none', item['reply'])
                    return None
                return self.ask(item, voice.phrase(entry[item['question']], self.config)), False
            if 'text' in item:
                if self.sent_at:
                    state.log(f'answered after {time.monotonic() - self.sent_at:.0f} s')
                    self.sent_at = None
                state.write_atomic(state.LAST, item['text'])
                return voice.synthesize(item['text'], self.config), True
            self.again = bool(item.get('again'))
            return iter([voice.phrase(entry[item['phrase']], self.config)]), self.again
        try:
            due = time.time() - state.ON_IT.stat().st_mtime >= ON_IT_SECONDS
        except FileNotFoundError:
            due = False
        if due:
            state.remove(state.ON_IT)
            return iter([voice.phrase(self.varied.pick(entry['on_it']), self.config)]), False
        if time.monotonic() - self.reminded >= REMINDERS_EVERY and not state.PAUSED.exists():
            self.reminded = time.monotonic()
            if reminder := reminders.due():
                state.log('a reminder was due')
                return voice.synthesize(entry['reminder'].format(text=reminder), self.config), False
        news = self.progress.news() if self.config['updates'] else None
        if news:
            return voice.synthesize(news, self.config), False
        return (iter([voice.phrase(self.varied.pick(entry['still_working']), self.config)]), False) if self.config['updates'] and self.takes_long() else None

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
        ready = window.claude_window() == self.target and self.target and not open_questions() and not self.conversation.capturing
        if ready or age > SEND_NOW_UNTIL:
            state.remove(state.SEND_NOW)
        if ready:
            state.log('Claude was busy; asked it to read your message now' if window.press_with_control('X', 'S') else 'Windows refused the keys for "send now"')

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
        if not working or open_questions() or window.claude_window() != self.target:
            return False
        state.log('you cancelled the work')
        self.sent_at = None
        return window.press(window.VK_ESCAPE)

    def obey(self, command, working=False):
        entry, answer, listen = LANGUAGES[self.config['language']], 'okay', True
        if command == 'repeat':
            if state.LAST.exists():
                return voice.synthesize(state.LAST.read_text(encoding='utf-8'), self.config), True
            answer = 'nothing_to_repeat'
        elif command == 'cancel':
            answer = 'cancelled' if self.cancel_work(working) else 'nothing_to_cancel'
        elif command == 'settings':
            subprocess.Popen(state.python('app', 'open', window=True), cwd=state.ROOT, close_fds=True)
            listen = False
        elif command == 'sleep':
            answer, listen = 'sleeping', False
        elif command == 'off':
            answer, listen, self.leaving = 'switched_off', False, True
        elif command in ('slower', 'faster', 'normal_speed'):
            change = {'slower': -SPEED_STEP, 'faster': SPEED_STEP, 'normal_speed': -self.config['speed']}[command]
            self.config = state.save_config(speed=max(-FASTEST, min(FASTEST, self.config['speed'] + change)))
        elif command in ('me', 'friends', 'everyone'):
            state.save_config(listen_to=command)
        return iter([voice.phrase(entry[answer], self.config)]), listen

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
                pieces, listen = item
                first = next(pieces, np.zeros(0, dtype=np.float32))
                while self.conversation.capturing:
                    time.sleep(0.05)
                self.interrupted.clear()
                self.talking_over.reset()
                self.progressed = self.said_at = time.monotonic()
                self.speaking.set()
                softer = SOFTER if state.is_late() else 1
                to_the_end = voice.play((piece * softer for piece in itertools.chain([first], pieces)), self.interrupted,
                                        self.sounded)
                time.sleep(ECHO_SECONDS)
                if listen or not to_the_end:
                    self.reply_finished.set()
            except Exception as error:
                state.log(f'could not speak: {error!r}')
                voice.tone(300, 300)
            finally:
                if self.speaker is me:
                    self.speaking.clear()
                if self.leaving:   # also when the goodbye could not be spoken
                    state.remove(state.WANTED)
                    state.write_atomic(state.STOP, '')

    def sounded(self, level, pitches):
        self.progressed = time.monotonic()
        self.live.show('speaking', level, pitches)

    def check_up(self):
        """Every few seconds: nothing that went wrong may leave Friday deaf or silent for good."""
        if state.PAUSED.exists() or any(state.ASKING.glob('*')):
            state.forget_leftovers(window.processes())
        if self.speaking.is_set() and time.monotonic() - self.progressed > STUCK:   # for example a speaker that went away
            state.log('the voice got stuck; started it again')
            self.speaking.clear()
            threading.Thread(target=self.speak_forever, daemon=True).start()

    def mood(self):
        if state.PAUSED.exists():
            return 'paused'
        if self.question:
            return 'asking'
        if self.conversation.capturing:
            return 'listening'
        if self.speaking.is_set():
            return 'speaking'
        if open_questions(('shown', 'voice')):
            return 'asking'
        now = time.time()
        for turn in state.TURNS.glob('*'):
            try:
                if now - turn.stat().st_mtime < FORGOTTEN:
                    return 'thinking'
            except OSError:
                pass
        return 'waiting'

    def show(self):
        """Runs all the time. One failed look must not end it: the widget, "send now" and every recovery in check_up depend on it."""
        failed = None
        while True:
            try:
                self.look_around()
            except Exception as error:
                if failed != repr(error):   # not the same line ten times a second
                    failed = repr(error)
                    state.log(f'could not look around: {failed}')
            time.sleep(0.1)

    def look_around(self):
        """Tells the widget what is going on, and keeps it open."""
        mood = self.mood()
        if mood not in ('speaking', 'listening'):   # these two are shown together with their sound
            self.live.show(mood)
        if state.HUSH.exists():
            state.remove(state.HUSH)
            self.interrupted.set()
            self.talking = False
        self.send_now()
        if time.monotonic() > self.look_at:
            self.look_at = time.monotonic() + 3
            self.check_up()
            if self.config['widget'] and self.opened < OPEN_TRIES and (self.widget is None or self.widget.poll() is not None):
                if not state.is_running(state.APP_LOCK):
                    self.opened += 1
                    self.widget = subprocess.Popen(state.python('app', window=True), cwd=state.ROOT, close_fds=True)
                    if self.opened == OPEN_TRIES:
                        state.log('the widget closed several times; open it with: friday settings')

    # The loop

    def run(self):
        threading.Thread(target=self.speak_forever, daemon=True).start()
        in_background(self.keep_phrases_ready)
        in_background(self.show)
        while not state.STOP.exists():
            if state.PAUSED.exists():   # the microphone itself is off, not only ignored
                time.sleep(0.1)
                continue
            blocks = queue.Queue()
            try:
                with microphone(blocks):
                    if self.trouble != 'silent':
                        state.log(f'listening for "{state.names(self.config)}"')
                    self.listen(blocks)
                self.start_sound_again()
            except Exception as error:   # whatever it was, Friday must not stay deaf
                known = isinstance(error, (sounddevice.PortAudioError, queue.Empty))
                if self.trouble != repr(error):   # not the same line every three seconds
                    self.trouble = repr(error)
                    state.log(f'{"microphone problem" if known else "problem while listening"}, trying again: {error!r}')
                self.recover()
                time.sleep(3)

    def recover(self):
        try:
            self.start_sound_again()
            self.stop_listening()
        except Exception as error:
            state.log(f'could not start again yet: {error!r}')

    def start_sound_again(self):
        """Windows' list of microphones is read once; without this a newly plugged-in one is never found."""
        if not self.speaking.is_set():
            sounddevice._terminate()
            sounddevice._initialize()

    def keep_phrases_ready(self):
        ready_for = None
        while True:
            config = self.config
            wanted = config['language'], config['voice'], config['speed']
            if wanted != ready_for:
                voice.prepare_phrases(config)
                ready_for = wanted
            time.sleep(5)

    def listen(self, blocks):
        """Until something calls for opening the microphone again."""
        name, look_at, last, silent_since = window.default_microphone(), 0.0, time.time(), None
        while not state.STOP.exists():
            if state.PAUSED.exists():
                self.let_go(by_you=True)
                self.load()
                return
            block = blocks.get(timeout=5)
            now = time.time()
            if now - last > ASLEEP and blocks.empty():
                state.log('the laptop slept; the microphone is opened again')
                self.stop_listening()   # half a message from before is not sent
                return
            last = now
            if block.any():
                silent_since, self.trouble = None, None
            else:
                silent_since = silent_since or now
                if now - silent_since > (SILENT_AGAIN if self.trouble == 'silent' else SILENT):
                    if self.trouble != 'silent':
                        state.log('the microphone gives no sound at all; is it switched off?')
                    self.trouble = 'silent'
                    self.stop_listening()
                    return
            if now > look_at:
                look_at = now + 3
                if window.default_microphone() != name and not self.conversation.capturing:
                    state.log('Windows uses another microphone now; so do I')
                    return
            self.hear(block)
            if not self.conversation.capturing and self.config_time() != self.loaded:
                self.load()
        self.let_go(by_you=True)

    def stop_listening(self):
        self.let_go()
        self.load()

    def let_go(self, by_you=False):
        """Stopped in the middle of your message: it is thrown away. When you paused or switched off, Claude Code's own recording must
        end too, even though the click brought another window to the front."""
        if self.conversation.capturing and not self.private and self.target and not self.asked_meanwhile():
            if window.claude_window() == self.target or by_you and window.go_to_claude(self.target) == self.target:
                window.press(window.VK_ESCAPE)
        self.conversation.capturing = self.talking = False

    def hear(self, block):
        self.watch_questions()
        if self.conversation.capturing or self.speaking.is_set():
            self.after_sending = None
        self.watch_for_more(block)
        if self.conversation.capturing:
            self.live.show('listening', live.loudness(block))
        else:
            # Friday's own voice can say the wake phrase and would wake it up again.
            if self.speaking.is_set():
                self.conversation.wake.reset()
                if not self.interrupted.is_set() and not state.PAUSED.exists() and self.talking_over.heard_in(block):
                    state.log('you started talking, so I stopped')
                    self.interrupted.set()
                    self.talking = self.target is not None
                return
            if state.PAUSED.exists() or state.another_part_speaks(ECHO_AFTER_COMMAND):
                self.conversation.wake.reset()
                return
            if self.question:
                self.hear_answer(block)
                return
            if self.reply_finished.is_set():
                self.reply_finished.clear()
                again, self.again = self.again, False
                if again or self.talking and self.config['conversation']:
                    self.conversation.start(self.begin_follow_up, self.config['follow_up_seconds'])
        self.conversation.feed(block)
        if self.conversation.ignored:
            self.conversation.ignored = False
            state.log('something sounded like my name, but not in your voice; ignored')
        self.report_near_miss()

    def watch_questions(self):
        """A permission question is over once you pressed an answer key in its own Claude Code window. Windows also reports keys from
        before the question, such as the Enter that sent your prompt, so the first look at a new one does not count."""
        questions, known = open_questions(), self.watched
        self.watched = set(questions)
        if questions and window.touched(window.ANSWER_KEYS) and (front := window.claude_window()):
            for question in questions:
                if question in known and window.holds(front, state.question_owner(question)):
                    state.remove(question)

    def report_near_miss(self):
        wake = self.conversation.wake
        if wake.near_miss and wake.closest > wake.threshold + 0.15:
            state.log(f'almost woke up (distance {wake.near_miss:.2f}, limit {wake.threshold:.2f})')
            wake.near_miss = None


def hand_over_space(on):
    """A problem with Claude Code's settings must stop neither the start nor the end."""
    try:
        claude_settings.follow_voice(on, state.load_config()['private'])
    except Exception as error:
        state.log(f'the Space key of Claude Code could not be changed: {error!r}')


def main():
    by_itself = sys.argv[1:] == ['signin']   # Windows or the hook starts it, not you
    if by_itself and not state.WANTED.exists():   # you switched it off, so it does not come on
        return
    lock = state.hold_lock()
    for _ in range(10):   # another part may just be looking whether Friday runs, and holds it for a moment
        if lock is None:
            time.sleep(0.05)
            lock = state.hold_lock()
    if lock is None:
        return
    listener = None
    for old in (state.STOP, state.PAUSED, state.ON_IT, state.VOICE_TURN, state.HUSH, state.SEND_NOW):
        state.remove(old)
    for folder in (state.QUEUE, state.TURNS, state.BUSY, state.ASKING, state.ANSWERS):
        for old in folder.glob('*'):
            # A restart in the middle of a task must not make its reply silent.
            if folder not in (state.TURNS, state.BUSY) or time.time() - old.stat().st_mtime > FORGOTTEN:
                old.unlink()
    if not by_itself:
        state.write_atomic(state.WANTED, '')
    elif not state.WANTED.exists():   # you switched it off while it was starting; from here on the file `stop` ends it
        lock.close()
        return
    hand_over_space(True)
    try:
        listener = Listener()
        listener.run()
    except Exception as error:
        state.log(f'stopped because of an error: {error!r}')
        raise
    finally:
        if listener:
            listener.live.end()
        for mark in (state.STOP, state.PAUSED):
            state.remove(mark)
        hand_over_space(False)
        lock.close()


if __name__ == '__main__':
    main()
