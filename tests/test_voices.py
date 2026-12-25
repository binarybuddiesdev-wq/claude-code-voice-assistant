"""Learning a voice, and the ways to say who may talk. The model is a stand-in: a sound's loudness says which person it is."""
import unittest
from unittest import mock

import numpy as np
from test_friday import forget_settings   # it also gives every test an empty FRIDAY_HOME, before the assistant is loaded

from friday.logic import choices
from friday.logic.channel import Refused
from friday.outside import microphone, speaker, state
from friday.rules.sound import RATE

PEOPLE = {1: np.array([1.0, 0.1, 0.0]), 2: np.array([0.1, 1.0, 0.0])}


class LearningAVoice(unittest.TestCase):
    def learn(self, *seconds_of):
        """[(person, seconds)] one after the other."""
        voices = speaker.Voices.__new__(speaker.Voices)
        voices.describe = lambda audio: speaker.unit(sum(share * PEOPLE[person] for person in PEOPLE if (share := float(np.mean(np.abs(np.abs(audio) - person) < 0.5)))))
        with mock.patch.object(speaker, '_with_noise', lambda speech: speech):
            return voices.learn(np.concatenate([np.full(seconds * RATE, person, dtype=np.float32) for person, seconds in seconds_of]))

    def test_one_person_becomes_two_voiceprints(self):
        """One for quiet rooms and one for noisy ones."""
        learned = self.learn((1, 12))
        self.assertEqual(learned.shape, (2, 3))
        self.assertGreater(float(learned[0] @ speaker.unit(PEOPLE[1])), 0.99)

    def test_two_people_are_not_learned_as_one(self):
        self.assertIsNone(self.learn((1, 6), (2, 6)))

    def test_too_little_speech_is_not_learned(self):
        self.assertIsNone(self.learn((1, 2)))
        self.assertIsNone(self.learn((1, 3)))

    def test_noise_is_added_quieter_than_the_voice(self):
        speech = np.sin(np.arange(RATE) / 9).astype(np.float32)
        added = speaker._with_noise(speech) - speech
        self.assertAlmostEqual(float(np.sqrt(np.mean(added ** 2)) / np.sqrt(np.mean(speech ** 2))), 10 ** (-speaker.NOISE_DB / 20), places=3)


class WhoMayTalk(unittest.TestCase):
    def setUp(self):
        self.addCleanup(forget_settings)
        speaker.VOICEPRINT.unlink(missing_ok=True)

    def test_only_me_needs_your_voice_on_every_way_there(self):
        """Without it everybody would go on counting as you, while you believe that nobody else does."""
        for who in ('me', 'friends'):
            for way in (lambda who=who: choices.listen_to(who), lambda who=who: choices.change('listen_to', who)):
                with self.assertRaises(Refused):
                    way()
        self.assertNotIn('listen_to', state.CONFIG.read_text(encoding='utf-8') if state.CONFIG.exists() else '')

    def test_a_value_that_does_not_fit_changes_nothing(self):
        before = state.load_config()
        for setting, value in (('listen_to', 'nobody'), ('listen_to', None), ('private', True), ('group', True), ('wake_phrase', 'x'), ('speed', '1'), ('speed', 10 ** 9), ('speed', float('nan')), ('quiet_from', '25:00'),
                               ('quiet_from', None), ('material', 'x'), ('no_such_thing', True), ('no_such_thing', 'x'), ('widget', 1), ('talk_key', 'A')):
            with self.subTest(setting=setting, value=value), self.assertRaises(Refused):
                choices.change(setting, value)
        self.assertEqual(state.load_config(), before)


class TheMicrophone(unittest.TestCase):
    def test_no_test_can_open_the_real_one(self):
        """A stand-in at a function's old place replaces nothing, and once a test listened to the room because of it."""
        with self.assertRaisesRegex(AssertionError, 'real microphone'):
            microphone.microphone(mock.Mock())


if __name__ == '__main__':
    unittest.main()
