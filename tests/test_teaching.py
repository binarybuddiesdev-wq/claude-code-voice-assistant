"""Teaching the assistant a name and a voice. The microphone, the tones and the models are stand-ins: what counts here is what is saved, and that nothing is lost when it fails."""
import contextlib
import io
import subprocess
import sys
import unittest
from unittest import mock

import numpy as np
from test_friday import BLOCK   # it also gives every test an empty FRIDAY_HOME, before the assistant is loaded

from friday import speaker, state, teaching


def quietly(test):
    """No sound and no waiting. What would have been said and shown is in `test.said` and `test.printed`."""
    state.HOME.mkdir(parents=True, exist_ok=True)
    test.said, test.printed = [], io.StringIO()
    for patch in (mock.patch.object(teaching.time, 'sleep'), mock.patch('friday.voice.tone'), mock.patch.object(teaching, 'speak_aloud', lambda message, **_: test.said.append(message)),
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
    return mock.patch.multiple('friday.listener', microphone=lambda blocks: speech(blocks, *pattern)), mock.patch('friday.wake.Speech', return_value=mock.Mock(active=lambda block: bool(block.any())))


class AName(unittest.TestCase):
    def setUp(self):
        quietly(self)

    def learn(self, *takes, alike=True):
        """`takes`: what the microphone gave each time. None: nothing was heard; 'short': not usable; a number: a good recording."""
        numbers = iter(takes)
        with mock.patch.object(teaching, 'record_take', lambda: None if (take := next(numbers)) is None else np.full(16000, 0 if take == 'short' else take, dtype=np.float32)), \
                mock.patch.multiple('friday.wake', make_template=lambda audio: audio[:1] if audio[0] else None, agree=lambda one, others: alike, spoken_part=lambda audio: audio,
                                    matching=lambda known, wanted: known if alike and len(known) >= wanted else None):
            return teaching.learn_name('  Hey   Nova ')

    def test_three_good_recordings_are_enough_whatever_went_wrong_between(self):
        phrase, templates = self.learn(1, None, 2, 'short', 3)
        self.assertEqual((phrase, [int(one[0]) for one in templates]), ('Hey Nova', [1, 2, 3]))
        self.assertIn('I heard nothing', self.printed.getvalue())
        self.assertIn('too short or too long', self.printed.getvalue())
        self.assertFalse(state.PAUSED.exists())

    def test_it_gives_up_after_nine_and_says_that_the_old_name_still_works(self):
        with self.assertRaises(SystemExit) as end:
            self.learn(*range(1, 10), alike=False)
        self.assertIn('The old name still works', str(end.exception))
        self.assertEqual(self.said, ['learn_name', 'name_failed'])
        self.assertFalse(state.PAUSED.exists())

    def test_a_pause_of_your_own_stays(self):
        state.write_atomic(state.PAUSED, '')
        self.learn(1, 2, 3)
        self.assertTrue(state.PAUSED.exists())

    def test_one_recording_ends_soon_after_you_stop(self):
        for pattern, seconds in (((False, True, True) + (False,) * 30, 1.0), ((False,) * 60, None)):
            microphone, models = hears(*pattern)
            with microphone, models:
                audio = teaching.record_take()
            self.assertEqual(None if audio is None else round(len(audio) / 16000, 1), seconds)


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
            with self.assertRaises(SystemExit) as end:
                self.learn(seconds, voiceprint)
            self.assertIn('Nothing was changed', str(end.exception))
            self.assertEqual(self.said[-1], words)
            self.assertTrue((np.load(speaker.VOICEPRINT) == self.OLD).all())
            self.assertFalse(state.PAUSED.exists())

    def test_the_microphone_is_free_again_after_a_fault(self):
        with mock.patch('friday.listener.microphone', side_effect=OSError('unplugged')), self.assertRaises(OSError):
            teaching.learn_voice('learn_voice', speaker.VOICEPRINT)
        self.assertFalse(state.PAUSED.exists())


class TheStartOfTheHook(unittest.TestCase):
    def test_off_costs_next_to_nothing(self):
        """Every prompt in every project starts the hook, also when the assistant is off."""
        state.WANTED.unlink(missing_ok=True)
        done = subprocess.run([sys.executable, '-I', '-X', 'importtime', str(state.ROOT / 'friday' / 'hook.py'), 'prompt'], input=b'{"prompt": "x"}', capture_output=True, check=False)
        loaded = {line.rsplit(b'|', 1)[-1].strip().decode() for line in done.stderr.splitlines()}
        self.assertEqual((done.returncode, done.stdout), (0, b''))
        self.assertEqual({name for name in loaded if name.startswith('friday.')}, {'friday.state', 'friday.languages'})
        self.assertFalse(loaded & {'subprocess', 'ctypes'})


if __name__ == '__main__':
    unittest.main()
