"""The sending part of the background program: the keys that start, send and throw away a recording, what is decided at the end of a message, and what became of it."""
import threading
import time

import numpy as np

from friday.logic import group
from friday.outside import box, recording, state, stt, voice, window
from friday.outside.state import open_questions
from friday.rules.languages import command_in
from friday.rules.sound import RATE
from friday.rules.voices import CLEARLY_OTHER

SHORT_COMMAND = 3        # seconds of speech; "turn off" is not longer
SHORT_ANSWER = 4         # seconds of speech; Claude Code does not send fewer than three words by itself
TRANSCRIPT_SECONDS = 2.5
RECORDING_STARTS = 3     # seconds after the key in which Claude Code must have opened the microphone; Windows shows it after about 0.3
TAKEN_SECONDS = 20       # a message that Claude Code has not taken by then will not come; hook.py waits as long
LOAD_SECONDS = 60        # until speech-to-text is in memory


def in_background(work, *details):
    def run():
        try:
            work(*details)
        except Exception as error:
            state.log(f'{work.__name__} failed: {error!r}')
    threading.Thread(target=run, daemon=True).start()


class Sending:
    """A part of `Listener`, which holds everything that is shared with the other parts."""

    def open_microphone(self):
        """In private mode the assistant records by itself, so Claude Code's voice input stays closed."""
        self.recorded, self.since_key = None, 0.0
        return self.private or self.press(self.target)

    # Does Claude Code really record?

    def records_now(self):
        """Whether Claude Code in the window you talk to has a microphone open. None when Windows does not tell."""
        programs = recording.programs()
        return None if programs is None else any(self.belongs_to(self.target, program) for program in programs)

    def records_by_now(self):
        """The same, but a recording that you asked for only just now gets the time to begin. Otherwise it would begin after the assistant looked, and nobody would end it."""
        began = time.monotonic()
        while (now := self.records_now()) is False and not self.recorded and self.since_key + time.monotonic() - began < RECORDING_STARTS:
            time.sleep(0.05)
        return now

    def watch_recording(self, block):
        """With words already in Claude Code's box, Space types a space. Then nothing may be sent, and you should know it soon."""
        if self.private or self.recorded:
            return
        self.since_key += len(block) / RATE
        now = self.records_now()
        if now:
            self.recorded = True
        elif now is False and self.since_key >= RECORDING_STARTS:
            self.not_recording()

    def not_recording(self):
        """No key at all: Enter would send what you have written there, and Escape would stop Claude's work."""
        state.log('Claude Code did not record; is there something in its input box? Nothing was sent')
        chat, self.talking = self.conversation, False
        if chat.called:
            self.explain('box_not_empty', again=False)
        elif chat.spoke:
            state.queue_speech(phrase='box_not_empty')
        else:
            voice.tone(300)
        chat.drop()

    def cancel_recording(self):
        """Claude Code records until a key ends it, for up to ten minutes and also behind another window, so it is not simply left alone."""
        if self.records_by_now() is False:   # Escape would stop Claude's work instead
            return
        here = self.within_reach() == self.target
        if not here and self.target and self.config['any_window'] and not window.touched(window.TYPING_KEYS):
            here = self.bring(self.target) == self.target
        if self.asked_meanwhile():   # it ended the recording, and Escape would answer it
            return
        if here:
            self.press(self.target, window.VK_ESCAPE)
        else:   # you are typing somewhere else: do not take the keyboard away
            state.log('Claude Code may still be recording; look for its red REC')

    # The end of a message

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
        if not self.private and self.within_reach() != self.target:
            return self.other_window(spoke and mine)
        if spoke and not mine:
            return self.not_yours(stopped)
        if spoke:
            self.pass_on(stopped)
        elif not self.private and not stopped:
            self.press(self.target)   # nothing was said, so this only ends the recording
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

    # Words in a voice that was not certain

    def keep_words(self, stopped):
        """It may well have been you: your words stay in Claude Code's box, and only your Enter sends them. One sign that is written there ends the recording, and Claude Code leaves the words where they are.
        'kept' only when that was seen on the screen; 'over' when the recording ended without them; '' when nothing was tried, and it is thrown away as always. Nothing here can send anything."""
        chat = self.conversation
        if self.private or stopped or not (chat.called and chat.yours) or self.config['group']:
            return ''
        claude = {window.claude_above(program) for program in recording.programs() or () if self.belongs_to(self.target, program)}
        if len(claude) != 1 or 0 in claude or self.asked_meanwhile():
            return ''
        claude, = claude
        mark, goes_on = box.keep(claude), self.records_now()
        if goes_on is not False:   # thrown away after all. Seconds have passed, so it looks again for the window and for a question
            self.cancel_recording()
            return 'over'
        if mark:
            self.kept = claude, mark
        return 'kept' if mark else 'over'

    def take_back_kept(self):
        """You called again instead of pressing Enter: what waits in the box makes room, but only if it is still exactly what was left there."""
        kept, self.kept = self.kept, None
        if kept and self.belongs_to(self.target, kept[0]):
            box.take_back(*kept)

    def not_yours(self, stopped):
        chat = self.conversation
        call = f', the call {chat.call_voice:.2f}' if chat.called and chat.call_voice is not None else ''
        state.log(f'that was not a voice I know (likeness {chat.owner.best:.2f}{call}); nothing was sent; {self.details()}')
        word = chat.said if chat.called and chat.yours and stt.ready() and chat.owner.seconds <= SHORT_COMMAND else None   # perhaps "turn off"
        kept = self.keep_words(stopped) if word is None else ''
        if not self.private and not stopped and not kept:   # with a recording that is over, Escape would stop Claude's work
            self.press(self.target, window.VK_ESCAPE)
        in_background(self.keep_refused, chat.owner, chat.said)
        if kept == 'kept':
            state.log('your words wait in the input box for your Enter')
            return self.explain('kept_for_you', again=False)
        if not (chat.called and (chat.yours or chat.owner.best >= CLEARLY_OTHER)):
            return voice.tone(440, 330)
        # it may well have been you: say so, and listen again
        chat.yours = True
        self.missed.append(time.monotonic())
        if word is None:
            self.explain('not_known')
        else:
            in_background(self.perhaps_turn_off, word)

    def pass_on(self, stopped):
        chat = self.conversation
        whose = {'': '', 'me': ', me'}.get(chat.owner.who, ', a friend')   # no names in the log
        state.log(f'sent (likeness {chat.owner.best:.2f}{whose}); {self.details()}')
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

    def details(self):
        chat = self.conversation
        return f'ended by {chat.reason} after {chat.total:.0f} s, {chat.owner.seconds:.0f} s of speech; {chat.quiet:.1f} s after the last word'

    # Your message

    def message_goes(self, who):
        """The next prompt in Claude Code is this message, see `hook.who_spoke`. Returns its number."""
        self.message += 1
        state.write_atomic(state.VOICE_TURN, who)
        return self.message

    def tell_who_said_what(self, chat):
        """Before the key: the hook then knows that it has to wait for it."""
        number = group.expect(chat.group)
        if chat.group:
            chat.group.cut()   # its last words
            in_background(group.tell, chat.group, number)

    def follow_message(self, number, target, short=False):
        """Until Claude Code has taken your message. When it never does, a prompt that you type later must not count as spoken.
        Presses Enter for a `short` one, such as a "yes", which Claude Code writes down but does not send, and for one whose recording ended by itself."""
        time.sleep(0.3)
        window.touched(window.TYPING_KEYS)   # the assistant's own keys
        began = time.monotonic()
        while state.VOICE_TURN.exists() and self.message == number:
            waited = time.monotonic() - began
            if window.touched(window.WRITING_KEYS) and self.looking_at() == target:
                self.message_is_lost('you are typing in Claude Code')
            elif waited >= TAKEN_SECONDS:
                self.message_is_lost('Claude Code did not take it')
            elif short and window.touched(window.SENDING_KEYS):   # you did it yourself
                short = False
            elif short and waited >= TRANSCRIPT_SECONDS:
                short = False
                if open_questions():   # Enter would answer it
                    self.message_is_lost('a permission question came first')
                    state.queue_speech(phrase='answer_first')
                elif self.within_reach() == target:
                    self.press(target, window.VK_RETURN)
            time.sleep(0.05)

    @staticmethod
    def message_is_lost(why):
        state.log(f'your message does not count as sent any more: {why}')
        state.write_atomic(state.VOICE_LOST, '')   # should it come after all, it is not known whose it is
        state.remove(state.VOICE_TURN)
        state.remove(state.MANNER)
        group.expect(None)

    def send_private(self, audio, owner, who):
        """Writes the words of known voices into Claude Code."""
        until = time.monotonic() + LOAD_SECONDS
        while self.transcriber is None:
            if time.monotonic() > until:
                state.log('nothing was written: speech-to-text on this computer did not start')
                voice.tone(300)
                return
            time.sleep(0.1)
        text = self.transcriber.text(audio if self.config['group'] else stt.only_known(audio, owner))
        why = 'not_caught' if not text else 'answer_first' if open_questions() else 'window_changed' if not self.back_to_target() else None
        if why:
            state.log('nothing was written: ' + ('no words were understood' if not text else 'another window or a question is open'))
            state.queue_speech(phrase=why, again=why != 'answer_first')   # it was your voice, so you should know
            return
        number, target = self.message_goes(who), self.target
        if not self.write(target, text):
            self.message_is_lost('the keys were refused')
            voice.tone(300)
            return
        time.sleep(0.15)  # a terminal takes an Enter that comes at once for part of a pasted text
        if open_questions():   # it came while your words were written, and Enter would answer it
            self.message_is_lost('a permission question came first')
            state.queue_speech(phrase='answer_first')
            return
        self.press(target, window.VK_RETURN)
        self.follow_message(number, target)

    def send(self, chat, stopped):
        """The key that ends the recording also sends it. `stopped`: it ended by itself, then your words wait in the box for Enter.
        A permission question ends it, too, and is known to the assistant only a moment later. So that Enter is not pressed at once, see `follow_message`."""
        self.tell_who_said_what(chat)
        if self.private:
            in_background(self.send_private, np.concatenate(chat.recording), chat.owner, chat.owner.who)
            return
        number = self.message_goes(chat.owner.who)
        if not stopped:
            self.press(self.target, window.VK_SPACE)
        in_background(self.follow_message, number, self.target, stopped or chat.owner.seconds < SHORT_ANSWER and self.recorded is True)
