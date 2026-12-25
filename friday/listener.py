"""The background program: listens for the wake phrase and to you. Its speaking half is in speaking.py, the keys that send your message in sending.py."""
import queue
import subprocess
import sys
import threading
import time

import numpy as np
import sounddevice

from friday import answers, claude_settings, group, live, missed, state, stt, tuning, voice, window
from friday.languages import command_in
from friday.progress import Progress
from friday.sending import Sending, in_background
from friday.speaker import CLEARLY_OTHER, STILL_YOU, TalkingOver, Voices, everybody_known, learn_from, load_owner, tones_known
from friday.speaking import FORGOTTEN, REMINDER_AGAIN, STILL_WORKING, Speaking, Varied
from friday.state import open_questions, question_times
from friday.turn import Turn
from friday.wake import RATE, SURE_WHEN_TINY, Conversation, Speech, learn_confirmed, learn_template, listen_for_names

BLOCK = RATE // 10
SENSITIVITY = {'easy': 0.04, 'normal': 0.0, 'strict': -0.06}
ECHO_AFTER_COMMAND = 0.6   # the same for speech from a command, whose end is noticed a little later
LEARN_SECONDS, LEARN_AGAIN = 8, 180
OPEN_TRIES = 3          # the widget is not opened again and again when it cannot start
ASLEEP = 5              # seconds without the clock and the sound moving together: the laptop slept
SILENT, SILENT_AGAIN = 10, 60   # seconds of digital silence, which no working microphone gives, until it is opened again
STUCK = 60              # a voice that made no progress for so long will not go on


def microphone(blocks):
    def on_audio(data, _frames, _time, _status):
        blocks.put(np.frombuffer(data, dtype=np.float32).copy())

    return sounddevice.RawInputStream(samplerate=RATE, channels=1, dtype='float32', blocksize=BLOCK, callback=on_audio)


TRIED_LATELY = 120   # seconds in which a message that was not taken counts as a first try of the next one
SHORT_COMMAND = 3     # seconds
CARRIED_ON = 25       # pieces of sound after a message was sent in which going on means that it was sent too early


class Listener(Sending, Speaking):
    def __init__(self):
        self.missed, self.from_elsewhere = [], False   # when your messages were not taken; whether you called from another program
        self.recorded, self.since_key, self.message = None, 0.0, 0   # did Claude Code really record; seconds since the key; the number of your message
        self.target, self.interrupted, self.speaking = None, threading.Event(), threading.Event()
        self.talking, self.reply_finished, self.learned_at = False, threading.Event(), -LEARN_AGAIN
        self.turn, self.transcriber, self.progress = Turn(), None, Progress()
        self.live, self.sent_at = live.Writer(), None
        self.leaving = False   # you said "turn off"
        self.again, self.trouble, self.speaker, self.progressed = False, None, None, time.monotonic()
        self.varied, self.reminded, self.reminding, self.reminder_pause = Varied(), 0.0, None, REMINDER_AGAIN   # when reminders were looked at; the one being said
        self.just_missed, self.met = missed.JustMissed(), group.Met()
        self.after_sending = None   # the sound just after a message was sent, see watch_for_more
        self.widget, self.opened, self.look_at = None, 0, 0.0   # its program, how often it was opened, the next check_up
        self.said_at, self.assured = -max(STILL_WORKING), (0, 0)   # the last sound; for which turn it said how often that it is still working
        self.question, self.answer_time = None, 0.0   # the reply file of a question just asked aloud
        self.watched, self.asked_before = set(), {}   # questions seen on the screen; those from before you began to speak
        self.load()

    def load(self):
        if state.mend_config():
            state.queue_speech(phrase='settings_mended')
        self.config, self.loaded = state.load_config(), self.config_time()
        wake = listen_for_names(SENSITIVITY[self.config['sensitivity']])
        owner = load_owner(self.config['listen_to'])
        self.conversation = Conversation(wake, Speech(), owner, self.begin,
                                         self.end, self.config, self.turn if self.config['smart_end'] else None, self.gatherer(owner))
        self.conversation.bar = tuning.voice_bar() if self.config['learn'] else None
        self.conversation.slack = tuning.slack() if self.config['learn'] else 1.0
        self.talking_over = TalkingOver(owner, Speech())
        self.answers = answers.Answers(owner) if owner.knows_voices and answers.known() else None
        self.private = self.config['private'] and stt.ready()
        if not self.private and not (self.config['group'] and stt.ready()):
            self.transcriber = None
        elif self.transcriber is None or self.script != self.config['you_speak']:
            self.transcriber, self.script = None, self.config['you_speak']
            in_background(self.load_transcriber)

    def gatherer(self, owner):
        """For each message something that finds out who said what, or None when every voice counts the same."""
        together = self.config['group']
        if not together and not owner.knows_voices:
            return None
        voices, people = owner.voices if owner.knows_voices else Voices(), everybody_known()
        return lambda: group.Group(voices, people, self.transcriber if together else None, self.met, together)

    def load_transcriber(self):
        self.transcriber = stt.Transcriber(self.config['you_speak'])

    @staticmethod
    def config_time():
        return state.CONFIG.stat().st_mtime if state.CONFIG.exists() else 0

    # Listening to you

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

    def explain(self, phrase, again=True):
        """Says why nothing happened, and listens once more. When it was not you who called, a tone is enough."""
        if self.conversation.called and self.conversation.yours:
            state.queue_speech(phrase=phrase, again=again)
        else:
            voice.tone(300)

    def end(self, spoke, mine):
        """A message is over. The first of these that fits decides; their order matters: no key as long as a question is open, and none that was meant for another window."""
        self.talking = spoke and mine
        chat = self.conversation
        now = None if self.private else self.records_by_now()   # this may wait, so it comes before the look for a question
        if not self.private and self.asked_meanwhile():
            return self.leave_the_question()
        if now is False and not self.recorded:
            return self.not_recording()
        self.recorded, stopped = self.recorded or now, now is False   # stopped: Claude Code ended the recording by itself
        again = chat.called and chat.called_again()
        if again or chat.called and not mine and (not spoke or chat.only_the_name):
            return self.only_called(again)
        if not self.private and window.claude_window() != self.target:
            return self.other_window(spoke and mine)
        if spoke and not mine:
            return self.not_yours(stopped)
        if spoke:
            self.pass_on(stopped)
        elif not self.private and not stopped:
            window.press()   # nothing was said, so this only ends the recording
        voice.tone(660)

    def leave_the_question(self):
        state.log('a permission question came while you were speaking; nothing was sent')
        if self.talking:
            state.queue_speech(phrase='answer_first')
        self.talking = False

    def only_called(self, again):
        state.log(f'{"you called again" if again else "you called, but I heard no message"}; {self.details()}')
        self.talking = False
        if not self.private:
            self.cancel_recording()
        self.explain('go_ahead' if again else 'not_caught')

    def other_window(self, yours):
        state.log('the active window changed while you were speaking; nothing was sent')
        self.talking = False
        self.cancel_recording()
        self.missed += [time.monotonic()] * yours
        self.explain('window_changed')

    def not_yours(self, stopped):
        chat = self.conversation
        call = f', the call {chat.call_voice:.2f}' if chat.called and chat.call_voice is not None else ''
        state.log(f'that was not a voice I know (likeness {chat.owner.best:.2f}{call}); nothing was sent; {self.details()}')
        if not self.private and not stopped:
            window.press(window.VK_ESCAPE)
        if not (chat.called and (chat.yours or chat.owner.best >= CLEARLY_OTHER)):
            return voice.tone(440, 330)
        # it may well have been you: say so, and listen again
        word = chat.said if chat.yours and stt.ready() and chat.owner.seconds <= SHORT_COMMAND else None
        chat.yours = True
        self.missed.append(time.monotonic())
        if word is None:
            self.explain('not_known')
        else:
            in_background(self.perhaps_turn_off, word)

    def pass_on(self, stopped):
        chat = self.conversation
        state.log(f'sent (likeness {chat.owner.best:.2f}{", " + chat.owner.who if chat.owner.who else ""}); {self.details()}')
        self.notice_manner(chat)
        self.send(chat, stopped)
        self.learn(chat)
        self.sent_at = time.monotonic()
        self.after_sending = [] if self.config['learn'] and not self.config['group'] and chat.turn and chat.reason == 'silence' and chat.owner.who == 'me' else None

    def perhaps_turn_off(self, word):
        """Not certainly you. But ending it has to be the easiest thing of all, and does no harm: after your own call a short "turn off" is obeyed. It is read on this computer."""
        command = None
        try:
            text = (self.transcriber or stt.Transcriber(self.config['you_speak'])).text(word)
            command = command_in(text, [self.config['wake_phrase'], *self.config['also_called']]) or stt.ending_in(text)
        finally:   # also when it could not be read: you called, so you hear something
            if command in ('off', 'sleep'):
                state.log(f'not certain that it was you, but you called and said: {command}')
                state.queue_speech(command=command)
            else:
                state.queue_speech(phrase='not_known', again=True)

    def notice_manner(self, chat):
        """Lets Claude know what is special about this message, such as a faster way of talking. Judged on this computer; only a few words go along."""
        state.remove(state.MANNER)
        tries, self.missed = sum(time.monotonic() - at < TRIED_LATELY for at in self.missed), []
        if chat.owner.who not in ('me', '') or self.config['group']:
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

    def learn(self, chat):
        """A message that was certainly yours teaches the assistant your voice and your way of calling it."""
        owner = chat.owner
        if not self.config['learn'] or self.config['group'] or owner.who != 'me' or owner.best < STILL_YOU:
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

    def learn_what_you_say_was_you(self, call):
        result = learn_confirmed(call)
        if result == 'learned':
            state.log('learned from a call that you said was yours')
            self.loaded = None
        return result

    def learn_voice(self, owner, audio):
        speech = Speech()
        blocks = [audio[i:i + BLOCK] for i in range(0, len(audio) - BLOCK + 1, BLOCK)]
        spoken = [block for block in blocks if speech.active(block)]
        if spoken and learn_from(owner.voices, np.concatenate(spoken)):
            state.log(f'learned a little more about your voice; it knows {tones_known()} of your tones now')
            self.loaded = None

    def check_up(self):
        """Every few seconds: nothing that went wrong may leave the assistant deaf or silent for good."""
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
        if state.MINE.exists():
            self.just_missed.answer(self.learn_what_you_say_was_you)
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
            except Exception as error:   # whatever it was, the assistant must not stay deaf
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
        if self.conversation.capturing and not self.private and self.target and self.records_by_now() is not False and not self.asked_meanwhile():
            if window.claude_window() == self.target or by_you and window.go_to_claude(self.target) == self.target:
                window.press(window.VK_ESCAPE)
        self.conversation.capturing = self.talking = False

    def hear(self, block):
        self.watch_questions()
        if self.conversation.capturing or self.speaking.is_set():
            self.after_sending = None
        self.watch_for_more(block)
        if self.conversation.capturing:
            self.watch_recording(block)
            self.live.show('listening', live.loudness(block))
        else:
            # The assistant's own voice can say the wake phrase and would wake it up again.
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
            self.just_missed.add(wake.missed[-1][1])


def hand_over_space(on):
    """A problem with Claude Code's settings must stop neither the start nor the end."""
    try:
        claude_settings.follow_voice(on, state.load_config()['private'])
    except Exception as error:
        state.log(f'the Space key of Claude Code could not be changed: {error!r}')


def clear_leftovers():
    """What the last run left lying: marks, and questions that nobody will answer any more."""
    for old in (state.STOP, state.PAUSED, state.ON_IT, state.VOICE_TURN, state.VOICE_LOST, state.HUSH, state.SEND_NOW, state.NEAR, state.MINE, state.WHO_SAID):
        state.remove(old)
    for folder in (state.QUEUE, state.TURNS, state.TALKS, state.GIVEN, state.BUSY, state.ASKING, state.ANSWERS):
        for old in folder.glob('*'):
            # A restart in the middle of a task must not make its reply silent.
            try:
                if folder not in (state.TURNS, state.TALKS, state.BUSY) or time.time() - old.stat().st_mtime > FORGOTTEN:
                    state.remove(old)
            except OSError as error:   # gone at this moment, or in use: no reason not to start
                state.log(f'could not tidy up in {folder.name}: {type(error).__name__}')
    for old in (state.HOME / state.SMALL_TALK).glob('*-*.*'):   # a question that was left lying when the computer stopped
        state.remove(old)


def main():
    by_itself = sys.argv[1:] == ['signin']   # Windows or the hook starts it, not you
    if by_itself and not state.WANTED.exists():   # you switched it off, so it does not come on
        return
    lock = state.hold_lock()
    for _ in range(10):   # another part may just be looking whether the assistant runs, and holds it for a moment
        if lock is None:
            time.sleep(0.05)
            lock = state.hold_lock()
    if lock is None:
        return
    listener = None
    clear_leftovers()
    if not by_itself:
        state.write_atomic(state.WANTED, '')
    elif not state.WANTED.exists():   # you switched it off while it was starting; from here on the file `stop` ends it
        lock.close()
        return
    hand_over_space(True)
    try:
        listener = Listener()
        listener.run()
        state.log('turned off; the microphone is closed')
    except Exception as error:
        state.log(f'stopped because of an error: {error!r}')
        raise
    finally:
        if listener:
            listener.live.end()
        for mark in (state.STOP, state.PAUSED, state.NEAR):
            state.remove(mark)
        hand_over_space(False)
        lock.close()


if __name__ == '__main__':
    main()
