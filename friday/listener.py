"""The background program: listens for the wake phrase and speaks the queued replies."""
import itertools
import json
import queue
import random
import subprocess
import threading
import time

import numpy as np
import sounddevice

from friday import answers, live, state, stt, voice, window
from friday.languages import LANGUAGES
from friday.progress import Progress
from friday.speaker import STILL_YOU, TalkingOver, learn_from, load_owner
from friday.turn import Turn
from friday.wake import RATE, Conversation, Speech, learn_template, listen_for_names

BLOCK = RATE // 10
SENSITIVITY = {'easy': 0.04, 'normal': 0.0, 'strict': -0.06}
ECHO_SECONDS = 0.2      # the speakers and the room are still sounding just after playback
ECHO_AFTER_COMMAND = 0.6   # the same for speech from a command, whose end is noticed a little later
ON_IT_SECONDS = 3       # a quick answer needs no "I'm on it"
SHORT_ANSWER = 4        # seconds of speech; Claude Code does not send fewer than three words by itself
TRANSCRIPT_SECONDS = 2.5
LEARN_SECONDS, LEARN_AGAIN = 10, 600
SPEED_STEP, FASTEST = 12, 48
QUESTION_SECONDS = 10   # a question that had to wait longer than this is left to the keyboard
ANSWER_SECONDS = 9      # to say yes or no to a permission question
LOAD_SECONDS = 60       # until speech-to-text is in memory
OPEN_TRIES = 3          # the widget is not opened again and again when it cannot start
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


def open_questions(kinds=('asked', 'shown', 'voice')):
    """Claude Code windows where a permission question may be on the screen."""
    found = []
    for file in state.ASKING.glob('*'):
        try:
            if file.read_text(encoding='utf-8') in kinds:
                found.append(file)
        except OSError:
            pass
    return found


class Listener:
    def __init__(self):
        self.target, self.interrupted, self.speaking = None, threading.Event(), threading.Event()
        self.talking, self.reply_finished, self.learned_at = False, threading.Event(), -LEARN_AGAIN
        self.turn, self.transcriber, self.progress = Turn(), None, Progress()
        self.live, self.sent_at = live.Writer(), None
        self.question, self.answer_time = None, 0.0   # the reply file of a question just asked aloud
        self.load()

    def load(self):
        self.config, self.loaded = state.load_config(), self.config_time()
        wake = listen_for_names(SENSITIVITY[self.config['sensitivity']])
        owner = load_owner(self.config['listen_to'])
        self.conversation = Conversation(wake, Speech(), owner, self.begin,
                                         self.end, self.config, self.turn if self.config['smart_end'] else None)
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
        previous, self.target = self.target, window.claude_window()
        if not self.target and self.config['any_window'] and not open_questions(('shown',)):
            self.target = window.go_to_claude(previous)
            state.log('brought Claude Code to the front' if self.target else 'no Claude Code window could be opened')
        if not self.target:
            state.log('woke up, but the active window is not running Claude Code')
            voice.tone(300)
            return False
        if open_questions(('shown',)):  # the voice key would answer the question
            state.log('woke up, but a permission question is open')
            state.queue_speech(phrase='answer_first')
            return False
        state.log(f'woke up (distance {self.conversation.wake.closest:.2f}, limit {self.conversation.wake.threshold:.2f})')
        if not self.open_microphone():
            state.log('woke up, but Windows refused the key press')
            voice.tone(300)
            return False
        voice.tone(880, 1175)
        return True

    def begin_follow_up(self):
        """The next turn of a conversation: only in the window you were already talking to."""
        if window.claude_window() != self.target or open_questions(('shown',)) or not self.open_microphone():
            self.talking = False
            return False
        voice.tone(880, 1175)
        return True

    def end(self, spoke, mine):
        self.talking = spoke and mine
        chat = self.conversation
        if window.claude_window() != self.target:
            state.log('the active window changed while you were speaking; nothing was sent')
            self.talking = False
            voice.tone(300)
            return
        if spoke and not mine:
            state.log(f'that was not a voice I know (likeness {chat.owner.best:.2f}); nothing was sent; {self.details()}')
            if not self.private:
                window.press(window.VK_ESCAPE)
            voice.tone(440, 330)
            return
        if spoke:
            state.log(f'sent (likeness {chat.owner.best:.2f}{", " + chat.owner.who if chat.owner.who else ""}); {self.details()}')
            if self.private:
                in_background(self.send_private, np.concatenate(chat.recording), chat.owner, chat.owner.who)
            else:
                state.write_atomic(state.VOICE_TURN, chat.owner.who)
            self.learn(chat)
            self.sent_at = time.monotonic()
        if not self.private:
            window.press()
            if spoke and chat.owner.seconds < SHORT_ANSWER:
                in_background(self.finish_short_answer, self.target)
        voice.tone(660)

    def details(self):
        chat = self.conversation
        return f'ended by {chat.reason} after {chat.total:.0f} s, {chat.owner.seconds:.0f} s of speech'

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
        if not text or window.claude_window() != self.target or open_questions():
            state.log('nothing was written: ' + ('no words were understood' if not text else 'another window or a question is open'))
            voice.tone(300)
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
            state.log('learned a little more about your voice')
            self.loaded = None

    # Speaking to you

    def next_item(self):
        """What to say next as (audio pieces, whether to listen afterwards), or None."""
        entry = LANGUAGES[self.config['language']]
        waiting = sorted(state.QUEUE.glob('*.json'))
        if waiting:
            item = json.loads(waiting[0].read_text(encoding='utf-8'))
            waiting[0].unlink()
            if 'command' in item:
                return self.obey(item['command'])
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
            return iter([voice.phrase(entry[item['phrase']], self.config)]), False
        try:
            due = time.time() - state.ON_IT.stat().st_mtime >= ON_IT_SECONDS
        except FileNotFoundError:
            due = False
        if due:
            state.ON_IT.unlink(missing_ok=True)
            return iter([voice.phrase(random.choice(entry['on_it']), self.config)]), False
        news = self.progress.news() if self.config['updates'] else None
        return (voice.synthesize(news, self.config), False) if news else None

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

    def obey(self, command):
        entry, answer, listen = LANGUAGES[self.config['language']], 'okay', True
        if command == 'repeat':
            if state.LAST.exists():
                return voice.synthesize(state.LAST.read_text(encoding='utf-8'), self.config), True
            answer = 'nothing_to_repeat'
        elif command == 'settings':
            subprocess.Popen(state.python('app', 'open', window=True), close_fds=True)
            listen = False
        elif command == 'sleep':
            answer, listen = 'sleeping', False
        elif command in ('slower', 'faster', 'normal_speed'):
            change = {'slower': -SPEED_STEP, 'faster': SPEED_STEP, 'normal_speed': -self.config['speed']}[command]
            self.config = state.save_config(speed=max(-FASTEST, min(FASTEST, self.config['speed'] + change)))
        elif command in ('me', 'friends', 'everyone'):
            state.save_config(listen_to=command)
        return iter([voice.phrase(entry[answer], self.config)]), listen

    def speak_forever(self):
        while True:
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
                self.speaking.set()
                to_the_end = voice.play(itertools.chain([first], pieces), self.interrupted,
                                        lambda level, pitches: self.live.show('speaking', level, pitches))
                time.sleep(ECHO_SECONDS)
                if listen or not to_the_end:
                    self.reply_finished.set()
            except Exception as error:
                state.log(f'could not speak: {error!r}')
                voice.tone(300, 300)
            finally:
                self.speaking.clear()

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
        """Tells the widget what is going on, and keeps it open."""
        started, widget, look_at = 0, None, 0.0
        while True:
            mood = self.mood()
            if mood not in ('speaking', 'listening'):   # these two are shown together with their sound
                self.live.show(mood)
            if state.HUSH.exists():
                state.HUSH.unlink(missing_ok=True)
                self.interrupted.set()
                self.talking = False
            if time.monotonic() > look_at:
                look_at = time.monotonic() + 3
                if self.config['widget'] and started < OPEN_TRIES and (widget is None or widget.poll() is not None):
                    if not state.is_running(state.APP_LOCK):
                        started += 1
                        widget = subprocess.Popen(state.python('app', window=True), close_fds=True)
                        if started == OPEN_TRIES:
                            state.log('the widget closed several times; open it with: friday settings')
            time.sleep(0.1)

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
                    state.log(f'listening for "{state.names(self.config)}"')
                    self.listen(blocks)
            except (sounddevice.PortAudioError, queue.Empty) as error:
                state.log(f'microphone problem, trying again: {error!r}')
                self.start_sound_again()
                time.sleep(3)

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
        while not state.STOP.exists():
            if state.PAUSED.exists():
                self.stop_listening()
                return
            self.hear(blocks.get(timeout=5))
            if not self.conversation.capturing and self.config_time() != self.loaded:
                self.load()

    def stop_listening(self):
        """Paused in the middle of your message: it is thrown away."""
        if self.conversation.capturing and not self.private and window.claude_window() == self.target:
            window.press(window.VK_ESCAPE)
        self.talking = False
        self.load()

    def hear(self, block):
        self.watch_questions()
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
                if self.talking and self.config['conversation']:
                    self.conversation.start(self.begin_follow_up, self.config['follow_up_seconds'])
        self.conversation.feed(block)
        self.report_near_miss()

    def watch_questions(self):
        """A permission question is over once you pressed an answer key in a Claude Code window."""
        questions = open_questions()
        if questions and window.touched(window.ANSWER_KEYS) and window.claude_window():
            for question in questions:
                question.unlink(missing_ok=True)

    def report_near_miss(self):
        wake = self.conversation.wake
        if wake.near_miss and wake.closest > wake.threshold + 0.15:
            state.log(f'almost woke up (distance {wake.near_miss:.2f}, limit {wake.threshold:.2f})')
            wake.near_miss = None


def main():
    lock = state.hold_lock()
    if lock is None:
        return
    for old in (state.STOP, state.PAUSED, state.ON_IT, state.VOICE_TURN, state.HUSH):
        old.unlink(missing_ok=True)
    for folder in (state.QUEUE, state.TURNS, state.BUSY, state.ASKING, state.ANSWERS):
        for old in folder.glob('*'):
            # A restart in the middle of a task must not make its reply silent.
            if folder not in (state.TURNS, state.BUSY) or time.time() - old.stat().st_mtime > FORGOTTEN:
                old.unlink()
    try:
        Listener().run()
    except Exception as error:
        state.log(f'stopped because of an error: {error!r}')
        raise
    finally:
        state.STOP.unlink(missing_ok=True)
        lock.close()


if __name__ == '__main__':
    main()
