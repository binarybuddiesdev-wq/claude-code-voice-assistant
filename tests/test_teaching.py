"""Teaching the assistant a name and a voice. The microphone, the tones and the models are stand-ins: what counts here is what is saved, and that nothing is lost when it fails."""
import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

import numpy as np
from test_friday import BLOCK   # it also gives every test an empty FRIDAY_HOME, before the assistant is loaded

from friday.logic import answers, learning, teaching
from friday.logic.channel import Refused
from friday.outside import speaker, state
from friday.rules import voices


def quietly(test):
    """No sound and no waiting. What would have been said and shown is in `test.said` and `test.printed`."""
    state.HOME.mkdir(parents=True, exist_ok=True)
    test.said, test.printed = [], io.StringIO()
    for patch in (mock.patch.object(teaching.time, 'sleep'), mock.patch('friday.outside.voice.tone'), mock.patch.object(teaching, 'speak_aloud', lambda message, **_: test.said.append(message)),
                  contextlib.redirect_stdout(test.printed)):
        patch.__enter__()
        test.addCleanup(patch.__exit__, None, None, None)
    for file in (state.PAUSED, speaker.VOICEPRINT):
        file.unlink(missing_ok=True)
        test.addCleanup(file.unlink, missing_ok=True)


@contextlib.contextmanager
def speech(blocks, *pattern):
    """A microphone that hears these blocks: True is speech, False is silence."""
    for block in pattern:
        blocks.put(BLOCK + 1 if block else BLOCK * 0)
    yield


def hears(*pattern):
    return mock.patch.multiple('friday.outside.microphone', microphone=lambda blocks: speech(blocks, *pattern)), mock.patch('friday.outside.wake.Speech', return_value=mock.Mock(active=lambda block: bool(block.any())))


class AName(unittest.TestCase):
    def setUp(self):
        quietly(self)

    def learn(self, *takes, alike=True):
        """`takes`: what the microphone gave each time. None: nothing was heard; 'short': not usable; a number: a good recording."""
        numbers = iter(takes)
        with mock.patch.object(teaching, 'record_take', lambda: None if (take := next(numbers)) is None else np.full(16000, 0 if take == 'short' else take, dtype=np.float32)), \
                mock.patch('friday.outside.wake.make_template', lambda audio: audio[:1] if audio[0] else None), \
                mock.patch.multiple('friday.rules.matching', agree=lambda one, others: alike, spoken_part=lambda audio: audio,
                                    matching=lambda known, wanted: known if alike and len(known) >= wanted else None):
            return teaching.learn_name('  Hey   Nova ')

    def test_three_good_recordings_are_enough_whatever_went_wrong_between(self):
        phrase, templates = self.learn(1, None, 2, 'short', 3)
        self.assertEqual((phrase, [int(one[0]) for one in templates]), ('Hey Nova', [1, 2, 3]))
        self.assertIn('I heard nothing', self.printed.getvalue())
        self.assertIn('too short or too long', self.printed.getvalue())
        self.assertFalse(state.PAUSED.exists())

    def test_it_gives_up_after_nine_and_says_that_the_old_name_still_works(self):
        with self.assertRaises(Refused) as end:
            self.learn(*range(1, 10), alike=False)
        self.assertIn('The old name still works', str(end.exception))
        self.assertEqual(self.said, ['learn_name', 'name_failed'])
        self.assertFalse(state.PAUSED.exists())

    def test_a_pause_of_your_own_stays(self):
        state.write_atomic(state.PAUSED, '')
        self.learn(1, 2, 3)
        self.assertTrue(state.PAUSED.exists())

    def test_a_pause_that_you_ask_for_during_a_recording_stays_too(self):
        """Otherwise the microphone would be open again although you paused it."""
        with teaching.not_listening():
            self.assertTrue(state.PAUSED.exists())
            state.pause()
        self.assertTrue(state.PAUSED.exists())

    def test_when_you_go_on_during_a_recording_nothing_is_paused_afterwards(self):
        with teaching.not_listening():
            state.remove(state.PAUSED)
        self.assertFalse(state.PAUSED.exists())

    def test_one_recording_ends_soon_after_you_stop(self):
        for pattern, seconds in (((False, True, True) + (False,) * 30, 1.0), ((False,) * 60, None)):
            microphone, models = hears(*pattern)
            with microphone, models:
                audio = teaching.record_take()
            self.assertEqual(None if audio is None else round(len(audio) / 16000, 1), seconds)


class TryingTheName(unittest.TestCase):
    def test_the_assistant_does_not_wake_up_meanwhile(self):
        """It says that nothing is sent. The assistant in the background hears the same name, and would open Claude Code and send what you say."""
        paused, told = [], []
        wake = mock.Mock(threshold=0.5, closest=0.9, heard_in=mock.Mock(side_effect=lambda block: paused.append(state.PAUSED.exists())))
        self.addCleanup(state.PAUSED.unlink, missing_ok=True)
        with hears(*(True,) * 300)[0], mock.patch('friday.outside.wake.listen_for_names', return_value=wake), mock.patch.object(teaching, 'tell', told.append):
            teaching.test()
        self.assertEqual((len(paused), all(paused)), (300, True))
        self.assertFalse(state.PAUSED.exists())
        self.assertIn('Nothing is sent', told[0])


class AVoice(unittest.TestCase):
    OLD, NEW = np.ones((2, 3)), np.full((3, 3), 2.0)

    def setUp(self):
        quietly(self)

    def learn(self, seconds, voiceprint):
        np.save(speaker.VOICEPRINT, self.OLD)
        microphone, models = hears(*(True,) * (seconds * 10), *(False,) * 450)
        with microphone, models, mock.patch.object(speaker, 'Voices', return_value=mock.Mock(learn=lambda audio: voiceprint)):
            teaching.learn_voice('learn_voice', speaker.VOICEPRINT)

    def test_a_new_voice_replaces_the_old_one(self):
        self.learn(20, self.NEW)
        self.assertTrue((np.load(speaker.VOICEPRINT) == self.NEW).all())
        self.assertFalse(state.PAUSED.exists())

    def test_the_old_voice_stays_when_too_little_was_said_or_somebody_else_talked(self):
        for seconds, voiceprint, words in ((5, self.NEW, 'voice_too_short'), (20, None, 'voice_mixed')):
            with self.assertRaises(Refused) as end:
                self.learn(seconds, voiceprint)
            self.assertIn('Nothing was changed', str(end.exception))
            self.assertEqual(self.said[-1], words)
            self.assertTrue((np.load(speaker.VOICEPRINT) == self.OLD).all())
            self.assertFalse(state.PAUSED.exists())

    def test_the_microphone_is_free_again_after_a_fault(self):
        with mock.patch('friday.outside.microphone.microphone', side_effect=OSError('unplugged')), self.assertRaises(OSError):
            teaching.learn_voice('learn_voice', speaker.VOICEPRINT)
        self.assertFalse(state.PAUSED.exists())


class TheStartOfTheHook(unittest.TestCase):
    def test_off_costs_next_to_nothing(self):
        """Every prompt in every project starts the hook, also when the assistant is off."""
        state.WANTED.unlink(missing_ok=True)
        done = subprocess.run([sys.executable, '-I', '-X', 'importtime', str(state.ROOT / 'friday' / 'hook.py'), 'prompt'], input=b'{"prompt": "x"}', capture_output=True, check=False)
        loaded = {line.rsplit(b'|', 1)[-1].strip().decode() for line in done.stderr.splitlines()}
        self.assertEqual((done.returncode, done.stdout), (0, b''))
        self.assertEqual({name for name in loaded if name.startswith('friday.')}, {'friday.logic', 'friday.logic.awake', 'friday.outside', 'friday.outside.state', 'friday.rules', 'friday.rules.languages', 'friday.rules.settings'})
        self.assertFalse(loaded & {'subprocess', 'ctypes'})


class YesAndNo(unittest.TestCase):
    def setUp(self):
        quietly(self)
        for file in (*answers.files().values(), state.CONFIG, state.LAST_GOOD):
            file.parent.mkdir(parents=True, exist_ok=True)
            file.unlink(missing_ok=True)
            self.addCleanup(file.unlink, missing_ok=True)
        np.save(speaker.VOICEPRINT, np.ones(3))
        state.save_config(voice_answers=False)

    def teach(self, *takes, alike=False):
        """`takes`: one number for each word that is recorded, or None when that fails. Returns whether it was learned."""
        words = iter(takes)

        def learn(phrase, _request):
            if (number := next(words)) is None:
                raise Refused('nothing was heard')
            return phrase, [np.full(3, number)]
        with mock.patch.object(teaching, 'learn_name', learn), mock.patch.object(answers, 'too_similar', return_value=alike) as compared:
            try:
                teaching.learn_answers()
            except Refused:
                return False
            self.compared = [int(one[0][0]) for one in compared.call_args.args]
            return True

    def known(self):
        return [int(one[0][0]) if one else None for one in answers.load()]

    def test_the_old_two_stay_until_both_new_ones_are_good(self):
        self.assertTrue(self.teach(1, 2))
        for takes, alike in (((None,), False), ((3, None), False), ((3, 4), True)):
            self.assertFalse(self.teach(*takes, alike=alike))
            self.assertEqual(self.known(), [1, 2], takes)
        self.assertTrue(self.teach(3, 4))
        self.assertEqual((self.known(), self.compared), ([3, 4], [3, 4]))

    def test_the_first_time_a_good_yes_is_not_asked_for_again_and_half_of_it_allows_nothing(self):
        self.assertFalse(self.teach(1, None))
        self.assertEqual((self.known(), answers.known(), state.load_config()['voice_answers']), ([1, None], False, False))
        self.assertTrue(self.teach(2))   # only the "no"
        self.assertEqual((self.known(), self.compared), ([1, 2], [1, 2]))

    def test_the_first_time_two_that_sound_alike_leave_nothing(self):
        self.assertFalse(self.teach(1, 2, alike=True))
        self.assertEqual((self.known(), state.load_config()['voice_answers']), ([None, None], False))


class LearningFromAMessage(unittest.TestCase):
    """What it takes for your voice today counts as you tomorrow, so nothing doubtful may teach it."""

    def taught(self, *, learn=True, group=False, who='me', best=0.9, called=True, seconds=20.0):
        it = learning.Learning()
        it.config, it.learned_at, it.loaded = {'learn': learn, 'group': group}, -1000.0, 1
        chat = mock.Mock(called=called, by_key=False, call_voices=[0.8], recording=[BLOCK] * 9, owner=mock.Mock(who=who, best=best, seconds=seconds))
        with mock.patch.object(learning, 'in_background') as begun, mock.patch.object(learning, 'tuning') as tuned:
            it.learn(chat)
        return [call.args[0].__name__ for call in begun.call_args_list], tuned.call_was_yours.called

    def test_only_a_message_that_was_certainly_yours_alone(self):
        self.assertEqual(self.taught(), (['learn_calls', 'learn_voice'], True))
        for doubt in ({'who': 'Ravi'}, {'who': ''}, {'who': None}, {'group': True}, {'learn': False}, {'best': voices.STILL_YOU - 0.01}):
            self.assertEqual(self.taught(**doubt), ([], False), doubt)
        self.assertEqual(self.taught(called=False, seconds=2.0), ([], False))

    def test_only_speech_is_learned_from_and_then_everything_is_loaded_again(self):
        it, sounds = learning.Learning(), np.concatenate([BLOCK + 1, BLOCK * 0, BLOCK + 1])
        for learned in (True, False):
            it.loaded = 1
            with mock.patch.object(learning, 'Speech', return_value=mock.Mock(active=lambda block: bool(block.any()))), mock.patch.object(learning, 'learn_from', return_value=learned) as heard, \
                    mock.patch.object(learning, 'tones_known', return_value=2):
                it.learn_voice(mock.Mock(), sounds)
            self.assertEqual((len(heard.call_args.args[1]), it.loaded), (2 * len(BLOCK), None if learned else 1))
        for results, loaded in (((False, False), 1), ((True, False), None)):
            it.loaded = 1
            with mock.patch.object(learning, 'learn_template', side_effect=results) as tried:
                it.learn_calls(['a', 'b'])
            self.assertEqual((tried.call_count, it.loaded), (2, loaded))


class WhatTheWindowReads(unittest.TestCase):
    def typed(self, steps):
        """What the command prints, and what a program that it starts would find in its environment."""
        done = subprocess.run([sys.executable, '-X', 'utf8', '-c', 'import os\nfrom friday.ui import cli\ncli.show("  Good.", step="name", good=1)\nprint(os.environ.get("FRIDAY_STEPS"))'], cwd=state.ROOT, capture_output=True, encoding='utf-8', check=True,
                              env={**{name: value for name, value in os.environ.items() if name != 'FRIDAY_STEPS'}, **({'FRIDAY_STEPS': '1'} if steps else {})})
        return done.stdout.splitlines()

    def test_the_window_gets_the_facts_and_nobody_else(self):
        """The mark for it once went on to the background program, to the windows that this one opened, and to every command in them."""
        self.assertEqual(self.typed(steps=False), ['  Good.', 'None'])
        self.assertEqual(self.typed(steps=True), [json.dumps({'words': '  Good.', 'step': 'name', 'good': 1}), 'None'])


if __name__ == '__main__':
    unittest.main()
