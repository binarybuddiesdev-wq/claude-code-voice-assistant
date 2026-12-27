"""A single short word such as "turn off" must reach the voice check as it was said: with its beginning, and without the silence behind it."""
import unittest
from unittest import mock

import numpy as np
from test_friday import BLOCK   # it also gives every test an empty FRIDAY_HOME, before Friday is loaded

from friday.logic import listener, sending
from friday.outside import state, voice
from friday.rules.voices import WORD_AFTER_CALL, WORD_ALONE, Owner
from friday.outside.wake import Speech
from friday.rules.conversation import Conversation, Spoken
from friday.rules.sound import RATE
from friday.rules import settings


def spoken(words):
    """A real voice, from the small one on this computer."""
    sound = np.concatenate(list(voice.synthesize(words, {**settings.DEFAULTS, 'language': 'english', 'local_voice': True})))
    sound = np.interp(np.arange(0, len(sound), voice.SPEECH_RATE / RATE), np.arange(len(sound)), sound).astype(np.float32)
    loud = np.flatnonzero(np.abs(sound) > 0.02 * np.abs(sound).max())
    return sound[loud[0]:loud[-1] + 1] / np.abs(sound).max() * 0.3


class ShortWords(unittest.TestCase):
    def say(self, sound):
        ended = []
        chat = Conversation(mock.Mock(), Speech(), Owner(mock.Mock(describe=lambda _: np.array([1.0, 0.0])), {'me': np.array([[1.0, 0.0]])}), lambda: True, lambda *how: ended.append(how), settings.DEFAULTS)
        chat.start(chat.begin, 8)
        sound = np.concatenate([np.zeros(RATE), sound, np.zeros(5 * RATE)]).astype(np.float32)
        for i in range(0, len(sound) - BLOCK.size + 1, BLOCK.size):
            if chat.capturing:
                chat.listen(sound[i:i + BLOCK.size])
        return ended, chat.said

    def test_the_voice_check_gets_the_whole_word_and_little_else(self):
        for words in ('Turn off.', 'Stop.', 'Yes.'):
            behind = []
            for _ in range(3):
                word = spoken(words)
                ended, compared = self.say(word)
                self.assertEqual(ended, [(True, True)], words)
                self.assertGreater(np.abs(np.correlate(compared, word[:1600], 'valid')).max(), 0.95 * np.sum(word[:1600] ** 2), f'{words} the beginning is missing')
                behind.append((len(compared) - np.flatnonzero(np.abs(compared) > 0.006)[-1]) / RATE)
            if words != 'Stop.':   # its last sound is so soft that its end is not clear. Measured 715 times: 0.10 to 0.35 seconds; with the silence 0.50 to 0.68
                self.assertLess(sorted(behind)[1], 0.4, f'{words} too much silence behind it')   # the middle one: this voice says a word a little differently each time, and once in some 700 its end was too soft to be found (0.41)

    def test_pieces(self):
        pieces = [np.full(1, i) for i in range(40)]
        words = Spoken()
        self.assertIsNone(words.sound(pieces))
        for place in range(40):
            words.add(place, 2 <= place < 9 or 20 <= place < 30)
        self.assertEqual(words.sound(pieces).tolist(), [*range(5), *range(17, 26)])
        self.assertEqual(words.sound(pieces, not_before=8).tolist(), [*range(17, 26)])      # without the end of the name
        self.assertEqual(words.sound(pieces, not_before=39).tolist(), [*range(5), *range(17, 26)])
        self.assertEqual(words.sound(pieces[:30]).tolist()[-1], 29)                         # still talking: nothing is cut off

    def judged(self, to_print, to_call, call_to_print, seconds=0.6):
        """`to_print`, `to_call`: how much the word is like the voiceprint and like the call."""
        third = (to_call - to_print * call_to_print) / np.sqrt(1 - call_to_print ** 2)
        word = np.array([to_print, third, np.sqrt(max(0, 1 - to_print ** 2 - third ** 2))])
        sounds = {1: word, 2: np.array([call_to_print, np.sqrt(1 - call_to_print ** 2), 0])}
        owner = Owner(mock.Mock(describe=lambda sound: sounds[int(sound[0])]), {'me': np.array([[1.0, 0, 0]])})
        owner.decide(np.full(int(seconds * RATE), 1), np.full(RATE // 2, 2) if to_call is not None else None)
        return bool(owner.heard)

    def test_the_call_just_before_helps_only_the_same_voice(self):
        self.assertTrue(self.judged(0.40, 0.60, 0.6))
        self.assertFalse(self.judged(0.40, 0.10, 0.6))    # you called, somebody else talks
        self.assertFalse(self.judged(0.20, 0.60, 0.3))    # a call that was not yours says nothing
        self.assertFalse(self.judged(0.45, 0.95, 0.3))

    def test_the_limits_are_not_loosened(self):
        """They stand for 1 % of the strangers. New ones need a new measurement, see speaker.py."""
        self.assertGreaterEqual(min(WORD_ALONE), 0.46)
        self.assertGreaterEqual(min(WORD_AFTER_CALL), 0.44)


class TurningOff(unittest.TestCase):
    """After your own call, a short "turn off" counts even when the voice check is not certain."""

    def setUp(self):
        for file in state.QUEUE.glob('*'):
            file.unlink()
        for name in ('window', 'voice'):
            patch = mock.patch.object(sending, name)
            setattr(self, name, patch.start())
            self.addCleanup(patch.stop)
        for patch in (mock.patch('friday.logic.aiming.window', self.window), mock.patch.object(listener.stt, 'ready', return_value=True), mock.patch.object(sending, 'in_background', lambda work, *details: work(*details))):
            patch.start()
            self.addCleanup(patch.stop)

    def refused(self, text, yours=True, called=True, seconds=1.0):
        import json
        it = listener.Listener.__new__(listener.Listener)
        chat = mock.Mock(called=called, yours=yours, call_voice=0.5, only_the_name=False, owner=mock.Mock(best=0.2, seconds=seconds), said=np.zeros(RATE // 2))
        chat.called_again.return_value = False
        it.conversation, it.private, it.missed, it.recorded, it.config = chat, False, [], True, dict(settings.DEFAULTS)
        it.records_by_now, it.details, it.asked_meanwhile = lambda: True, lambda: '', lambda: False
        it.target, it.refused = self.window.claude_window.return_value, mock.Mock()
        it.transcriber = mock.Mock(text=mock.Mock(side_effect=text) if isinstance(text, Exception) else mock.Mock(return_value=text))
        try:
            it.end(True, False)
        except ValueError:
            pass
        said = [json.loads(file.read_text(encoding='utf-8')) for file in state.QUEUE.glob('*')]
        for file in state.QUEUE.glob('*'):
            file.unlink()
        self.window.press.assert_called_once_with(self.window.VK_ESCAPE)   # nothing reaches Claude Code
        self.window.press.reset_mock()
        return [item.get('command') or item.get('phrase') for item in said]

    def test_only_ending_and_only_after_your_call(self):
        self.assertEqual([self.refused(text) for text in ('turn off', 'టర్న్ ఆఫ్', 'go to sleep')], [['off'], ['off'], ['sleep']])
        for text in ('listen to everyone', 'cancel', 'group mode on', 'delete it', '', 'do not turn off the light'):
            self.assertEqual(self.refused(text), ['not_known'], text)
        self.assertEqual(self.refused('turn off', yours=False), [])          # somebody else called: only a tone
        self.assertEqual(self.refused('turn off', called=False), [])
        self.assertEqual(self.refused('turn off', seconds=9.0), ['not_known'])

    def test_as_the_model_on_this_computer_really_writes_it(self):
        """All of these came from the model itself, with six voices. It spells a word or two by its sound."""
        off = ('tern of', 'ternof', 'tnof', 'tnf', 'donof', 'jnof', 'tun of', 'swich of', 'switchoff', 'swetch of', 'swycof', 'af aipo', 'af ip', 'of abo', 'ఆఫ్ iపో', 'ఆf aipో', 'ఆఫ్ అయపో')
        sleep = ('gotusli', 'gో tusl', 'గో టo స్లీ', 'గోటుసలీ')
        other = ('', 'n', 'tn', 'turn on', 'tonon', 'tntov', 'turnit over', 'open it', 'tak off', 'tekof', 'tnlf', 'turn left', 'half of it', 'hafoft', 'ton of voice', 'donaf wois', 'gotds', 'go to the shop',
                 'turn of the life', 'turn of tests', 'చసే', 'what time')
        self.assertEqual([words for words in off if self.refused(words) != ['off']], [])
        self.assertEqual([words for words in sleep if self.refused(words) != ['sleep']], [])
        self.assertEqual([words for words in other if self.refused(words) != ['not_known']], [])

    def test_you_hear_something_also_when_it_cannot_be_read(self):
        self.assertEqual(self.refused(ValueError('no')), ['not_known'])
        with mock.patch.object(listener.stt, 'ready', return_value=False):
            self.assertEqual(self.refused('turn off'), ['not_known'])


if __name__ == '__main__':
    unittest.main()
