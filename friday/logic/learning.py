"""The learning part of the background program: what one message of yours teaches it. Your tones, how you call, how long you pause, and how this message differs from your usual way."""
import time

import numpy as np

from friday.logic import tuning
from friday.logic.sending import in_background
from friday.outside import speaker, state
from friday.outside.speaker import learn_from, tones_known
from friday.outside.wake import learn_confirmed, learn_template, Speech
from friday.rules.conversation import SURE_WHEN_TINY
from friday.rules.sound import BLOCK, RATE
from friday.rules.voices import STILL_YOU

LEARN_SECONDS, LEARN_AGAIN = 8, 180   # of speech in a message that it learns your voice from; until the next one
TRIED_LATELY = 120   # seconds in which a message that was not taken counts as a first try of the next one
CARRIED_ON = 25      # pieces of sound after a message was sent in which going on means that it was sent too early


class Learning:
    """A part of `Listener`, which holds everything that is shared with the other parts. `self.loaded = None` makes it load again what was learned."""

    def notice_manner(self, chat):
        """Lets Claude know what is special about this message, such as a faster way of talking. Judged on this computer; only a few words go along."""
        state.remove(state.MANNER)
        tries, self.missed = sum(time.monotonic() - at < TRIED_LATELY for at in self.missed), []
        if chat.owner.who not in ('me', '') or self.config['group']:
            return
        signs = []
        try:
            if self.config['learn'] and chat.owner.who == 'me' and (manner := tuning.manner_of(np.concatenate(chat.recording[-300:]), lambda *kept: in_background(tuning.keep, *kept))):
                signs.append(f'they said this {manner} than usual')
        except Exception as error:   # your message matters more
            state.log(f'could not compare your way of talking: {error!r}')
        if tries:
            signs.append(f'this assistant did not take their last {"try" if tries == 1 else f"{tries} tries"}, so they had to say it again')
        if self.from_elsewhere:
            signs.append('they called while working in another program')
        if signs:
            state.write_atomic(state.MANNER, '; '.join(signs))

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
        if chat.called and not chat.by_key:   # otherwise there was no call to learn from
            in_background(self.learn_calls, chat.wake.calls())
            for likeness in chat.call_voices:
                tuning.call_was_yours(likeness)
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

    def keep_refused(self, owner, said):
        """A message in a voice that was not certain. Only what the voice is like is kept, as numbers and for some minutes: perhaps you say that it was you."""
        if self.config['learn'] and not self.config['group'] and said is not None and (sounds := owner.voices.learn(said)) is not None:
            self.refused.add(sounds)

    def learn_refused(self, sounds):
        result = speaker.learn_confirmed(sounds)
        if result == 'learned':
            state.log(f'learned from a message that you said was yours; it knows {tones_known()} of your tones now')
            self.loaded = None
        return result

    def that_was_you(self):
        """You pressed "That was me" in the window."""
        if self.refused.has(state.patiently(state.MINE.read_text, encoding='utf-8')):
            self.refused.answer(self.learn_refused)
        else:
            self.just_missed.answer(self.learn_what_you_say_was_you)

    def learn_voice(self, owner, audio):
        speech = Speech()
        blocks = [audio[i:i + BLOCK] for i in range(0, len(audio) - BLOCK + 1, BLOCK)]
        spoken = [block for block in blocks if speech.active(block)]
        if spoken and learn_from(owner.voices, np.concatenate(spoken)):
            state.log(f'learned a little more about your voice; it knows {tones_known()} of your tones now')
            self.loaded = None
