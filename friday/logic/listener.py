"""The background program: listens for the wake phrase and to you. Its other parts: what becomes of a message (sending.py), what it learns from one (learning.py), and what it says (speaking.py)."""
import queue
import sys
import threading
import time


from friday.logic import answers, group, missed, tuning
from friday.logic.aiming import Aiming
from friday.logic.learning import LEARN_AGAIN, Learning
from friday.logic.progress import Progress
from friday.logic.sending import in_background, Sending
from friday.logic.speaking import FORGOTTEN, REMINDER_AGAIN, Speaking, STILL_WORKING, Varied
from friday.outside import claude_settings, live, programs, state, stt, talk_key, voice, window
from friday.outside.microphone import look_again, microphone, TROUBLES
from friday.outside.speaker import everybody_known, load_owner, shared_voices
from friday.outside.state import open_questions, question_times
from friday.outside.turn import Turn
from friday.outside.wake import listen_for_names, Speech
from friday.rules import settings, together
from friday.rules.conversation import Conversation
from friday.rules.voices import TalkingOver

SENSITIVITY = {'easy': 0.04, 'normal': 0.0, 'strict': -0.06}
ECHO_AFTER_COMMAND = 0.6   # the same for speech from a command, whose end is noticed a little later
OPEN_TRIES = 3          # the widget is not opened again and again when it cannot start
ASLEEP = 5              # seconds without the clock and the sound moving together: the laptop slept
SILENT, SILENT_AGAIN = 10, 60   # seconds of digital silence, which no working microphone gives, until it is opened again
STUCK = 60              # a voice that made no progress for so long will not go on


class Listener(Aiming, Sending, Learning, Speaking):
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
        self.just_missed, self.refused, self.met = missed.JustMissed(), missed.JustMissed(state.REFUSED), together.Met()   # calls, and messages in a voice that was not certain
        self.key, self.kept = talk_key.KeyToTalk(), None   # the key that makes it listen; what waits in the input box for your Enter, see keep_words
        self.after_sending = None   # the sound just after a message was sent, see watch_for_more
        self.widget, self.opened, self.look_at = None, 0, 0.0   # its program, how often it was opened, the next check_up
        self.said_at, self.assured = -max(STILL_WORKING), (0, 0)   # the last sound; for which turn it said how often that it is still working
        self.ready_at = None   # when the line that is said next was there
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
        voices, people = owner.voices if owner.knows_voices else shared_voices(), everybody_known()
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
        elsewhere = self.choose_target()
        if not self.target:
            state.log('woke up, but the active window is not running Claude Code')
            self.explain('open_claude', again=False)
            return False
        if open_questions(('shown',)):  # the voice key would answer the question
            state.log('woke up, but a permission question is open')
            state.queue_speech(phrase='answer_first')
            return False
        state.log('you pressed the key to talk' if self.conversation.by_key else f'woke up (distance {self.conversation.wake.closest:.2f}, limit {self.conversation.wake.threshold:.2f})')
        self.asked_before, self.from_elsewhere = question_times(), elsewhere
        self.take_back_kept()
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

    def heed_the_key(self):
        """You pressed your key: listen now. While it speaks, it stops first; while you are talking, your message is complete."""
        chat = self.conversation
        if not self.key.pressed():
            return
        if self.speaking.is_set() and not chat.capturing:
            self.interrupted.set()   # it is quiet in a moment, and until then the key is not forgotten
            return
        self.key.done()
        if chat.capturing:
            chat.over('your key')
        elif state.PAUSED.exists() or self.question or state.another_part_speaks(ECHO_AFTER_COMMAND):
            voice.tone(300)
        else:
            self.reply_finished.clear()
            self.again = False
            chat.call_by_key()

    def heed_the_page(self):
        """You clicked "Send now" or "Cancel" in the app while you were speaking."""
        try:
            wish = state.BUTTON.read_text(encoding='utf-8')
        except OSError:
            return
        state.remove(state.BUTTON)
        if self.conversation.capturing and wish == 'send':
            self.conversation.over('your click')
        elif self.conversation.capturing and wish == 'cancel':
            state.log('you cancelled your message')
            self.let_go(by_you=True)

    def back_to_target(self):
        """In private mode your words are still here when another window came to the front, so nothing needs to be lost."""
        if self.within_reach() == self.target:
            return True
        if not self.private or not self.config['any_window'] or not self.target or window.touched(window.TYPING_KEYS):
            return False   # you are typing somewhere else: do not take the keyboard away
        return self.bring(self.target) == self.target

    def asked_meanwhile(self):
        """A permission question came in this window while you spoke. Claude Code stops recording then, and a key would answer the question."""
        return any(self.asked_before.get(file) != at and self.holds(self.target, state.question_owner(file)) for file, at in question_times().items())

    def explain(self, phrase, again=True):
        """Says why nothing happened, and listens once more. When it was not you who called, a tone is enough."""
        if self.conversation.called and self.conversation.yours:
            state.queue_speech(phrase=phrase, again=again)
        else:
            voice.tone(300)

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
            self.that_was_you()
        self.send_now()
        if time.monotonic() > self.look_at:
            self.look_at = time.monotonic() + 3
            self.check_up()
            if self.config['widget'] and self.opened < OPEN_TRIES and (self.widget is None or self.widget.poll() is not None):
                if not state.is_running(state.APP_LOCK):
                    self.opened += 1
                    self.widget = programs.begin_window()
                    if self.opened == OPEN_TRIES:
                        state.log('the widget closed several times; open it with: friday settings')

    # The loop

    def run(self):
        threading.Thread(target=self.speak_forever, daemon=True).start()
        in_background(self.keep_phrases_ready)
        in_background(self.show)
        in_background(self.key.watch, lambda: talk_key.chosen(self.config))
        while not state.STOP.exists():
            if state.PAUSED.exists():   # the microphone itself is off, not only ignored
                time.sleep(0.1)
                continue
            blocks = queue.Queue()
            try:
                with microphone(blocks):
                    if self.trouble != 'silent':
                        state.log(f'listening for "{settings.names(self.config)}"')
                    self.listen(blocks)
                self.start_sound_again()
            except Exception as error:   # whatever it was, the assistant must not stay deaf
                known = isinstance(error, TROUBLES)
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
        if not self.speaking.is_set():
            look_again()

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
        name, look_at, last, self.silent_since = window.default_microphone(), 0.0, time.time(), None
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
            if self.hears_nothing(block, now):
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

    def hears_nothing(self, block, now):
        """Whether there was no sound at all for too long. A working microphone always gives a little."""
        if block.any():
            self.silent_since, self.trouble = None, None
            return False
        self.silent_since = self.silent_since or now
        if now - self.silent_since <= (SILENT_AGAIN if self.trouble == 'silent' else SILENT):
            return False
        if self.trouble != 'silent':
            state.log('the microphone gives no sound at all; is it switched off?')
        self.trouble = 'silent'
        return True

    def stop_listening(self):
        self.let_go()
        self.load()

    def let_go(self, by_you=False):
        """Stopped in the middle of your message: it is thrown away. When you paused or switched off, Claude Code's own recording must
        end too, even though the click brought another window to the front."""
        if self.conversation.capturing and not self.private and self.target and self.records_by_now() is not False and not self.asked_meanwhile():
            if self.within_reach() == self.target or by_you and self.bring(self.target) == self.target:
                self.press(self.target, window.VK_ESCAPE)
        self.conversation.capturing = self.talking = False

    def hear(self, block):
        self.watch_questions()
        self.heed_the_key()
        self.heed_the_page()
        if self.conversation.capturing or self.speaking.is_set():
            self.after_sending = None
        self.watch_for_more(block)
        if self.conversation.capturing:
            self.watch_recording(block)
            self.live.show('listening', live.loudness(block))
        elif self.is_no_call(block):
            return
        elif self.reply_finished.is_set():
            self.reply_finished.clear()
            again, self.again = self.again, False
            if again or self.talking and self.config['conversation']:
                self.conversation.start(self.begin_follow_up, self.config['follow_up_seconds'])
        self.conversation.feed(block)
        if self.conversation.ignored:
            self.conversation.ignored = False
            state.log('something sounded like my name, but not in your voice; ignored')
        self.report_near_miss()

    def is_no_call(self, block):
        """Sound that must not wake it up: its own voice, which can say the wake phrase, a pause, or your answer to a question."""
        if self.speaking.is_set():
            self.conversation.wake.reset()
            if not self.interrupted.is_set() and not state.PAUSED.exists() and self.talking_over.heard_in(block):
                state.log('you started talking, so I stopped')
                self.interrupted.set()
                self.talking = self.target is not None
        elif state.PAUSED.exists() or state.another_part_speaks(ECHO_AFTER_COMMAND):
            self.conversation.wake.reset()
        elif self.question:
            self.hear_answer(block)
        else:
            return False
        return True

    def watch_questions(self):
        """A permission question is over once you pressed an answer key in its own Claude Code window. Windows also reports keys from
        before the question, such as the Enter that sent your prompt, so the first look at a new one does not count."""
        questions, known = open_questions(), self.watched
        self.watched = set(questions)
        if questions and window.touched(window.ANSWER_KEYS) and (front := self.looking_at()):
            for question in questions:
                if question in known and self.holds(front, state.question_owner(question)):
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


def clear_leftovers(by_itself=False):
    """What the last run left lying: marks, and questions that nobody will answer any more. But when you had paused it, and it starts again `by_itself` after a crash or when you sign in, the microphone stays closed."""
    if not by_itself or state.paused_by():
        state.remove(state.PAUSED)
    for old in (state.STOP, state.ON_IT, state.VOICE_TURN, state.VOICE_LOST, state.HUSH, state.BUTTON, state.AIMED, state.NAMED, state.SEND_NOW, state.NEAR, state.REFUSED, state.MINE, state.WHO_SAID, state.KEY_TAKEN):
        state.remove(old)
    for mark in state.ASKING.glob('*'):   # it may still be on the screen; `forget_leftovers` drops those of closed windows
        state.lose_question(mark)
    for folder in (state.QUEUE, state.TURNS, state.TALKS, state.GIVEN, state.BUSY, state.ANSWERS, state.HANDED):
        for old in folder.glob('*'):
            # A restart in the middle of a task must not make its reply silent.
            try:
                if folder not in (state.TURNS, state.TALKS, state.BUSY) or time.time() - old.stat().st_mtime > FORGOTTEN:
                    state.remove(old)
            except OSError as error:   # gone at this moment, or in use: no reason not to start
                state.log(f'could not tidy up in {folder.name}: {type(error).__name__}')
    for old in (state.HOME / state.SMALL_TALK).glob('*-*.*'):   # a question that was left lying when the computer stopped
        state.remove(old)


def only_one():
    """The lock of the running assistant, or None when there is one already."""
    lock = state.hold_lock()
    for _ in range(10):   # another part may just be looking whether the assistant runs, and holds it for a moment
        if lock is None:
            time.sleep(0.05)
            lock = state.hold_lock()
    return lock


def main():
    by_itself = sys.argv[1:] == ['signin']   # Windows or the hook starts it, not you
    if by_itself and not state.WANTED.exists():   # you switched it off, so it does not come on
        return
    lock = only_one()
    if lock is None:
        return
    listener = None
    clear_leftovers(by_itself)
    if not by_itself:
        state.write_atomic(state.WANTED, '')
    elif not state.WANTED.exists():   # you switched it off while it was starting; from here on the file `stop` ends it
        lock.close()
        return
    hand_over_space(True)
    try:
        listener = Listener()
        listener.run()
        state.remove(state.PAUSED)   # not after an error: it will be started again, and your pause still counts then
        state.log('turned off; the microphone is closed')
    except Exception as error:
        state.log(f'stopped because of an error: {error!r}')
        raise
    finally:
        if listener:
            listener.live.end()
        for mark in (state.STOP, state.NEAR, state.REFUSED, state.KEY_TAKEN):
            state.remove(mark)
        hand_over_space(False)
        lock.close()


if __name__ == '__main__':
    main()
