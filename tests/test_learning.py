"""What it learns from day to day: nothing of it may get lost, stand still or come from somebody else. One test for each fault that the review of 27 December 2026 found."""
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from test_faults import at_once, forget
from test_friday import BLOCK, word   # it also gives every test an empty FRIDAY_HOME, before the assistant is loaded

from friday.logic import learning, sorting, tuning
from friday.outside import speaker, state, wake
from friday.rules import matching, settings
from friday.rules.conversation import Conversation
from friday.rules.manner import LOWEST_BAR
from friday.rules.voices import Anyone, unit

STEP = 1600


def in_use(name, function='read_text', times=1000):
    """Another program has this file open, so Windows refuses it."""
    owner, real, left = (Path, Path.read_text, [times]) if function == 'read_text' else (np, np.load, [times])

    def refused(path, *details, **more):
        if Path(path).name == name and left[0]:
            left[0] -= 1
            raise PermissionError(13, 'in use')
        return real(path, *details, **more)
    return mock.patch.object(owner, function, refused)


def like(*numbers):
    return np.array([unit(np.array(numbers, dtype=float))] * 2)


class NothingLearnedIsLost(unittest.TestCase):
    def setUp(self):
        forget(self, tuning.FILE, speaker.VOICEPRINT, speaker.LEARNED, wake.TEMPLATES, wake.LEARNED)
        patch = mock.patch('friday.outside.state.time.sleep')
        patch.start()
        self.addCleanup(patch.stop)

    def test_your_way_while_its_file_is_in_use(self):
        for _ in range(20):
            tuning.call_was_yours(0.4)
        with in_use('your-way.json', times=3):
            tuning.call_was_yours(0.5)
        self.assertEqual(len(tuning.load()['calls']), 21)
        with in_use('your-way.json'):   # all the time: then this one is not kept, and your message goes on
            tuning.call_was_yours(0.5)
        self.assertEqual(len(tuning.load()['calls']), 21)

    def test_your_tones_while_their_file_is_in_use(self):
        np.save(speaker.VOICEPRINT, like(1, 0, 0, 0))
        speaker._keep_tone(like(1, 0.9, 0, 0))
        speaker._keep_tone(like(1, 0, 0.9, 0))
        with in_use(speaker.LEARNED.name, 'load', 3):
            speaker._keep_tone(like(1, 0, 0, 0.9))
        self.assertEqual(speaker.tones_known(), 3)
        with in_use(speaker.LEARNED.name, 'load'), self.assertRaises(PermissionError):
            speaker._keep_tone(like(1, 0.6, 0.6, 0))
        self.assertEqual(speaker.tones_known(), 3)

    def test_a_damaged_file_of_tones_is_kept_beside_the_new_one(self):
        np.save(speaker.VOICEPRINT, like(1, 0, 0, 0))
        for bad in (b'', b'x' * 30, b'PK\x03\x04 half of one'):
            speaker.LEARNED.write_bytes(bad)
            speaker._keep_tone(like(1, 0.9, 0, 0))
            self.assertEqual(speaker.tones_known(), 1)
            kept = list(speaker.LEARNED.parent.glob('voiceprint-learned.damaged-*'))
            self.assertEqual([file.read_bytes() for file in kept], [bad])
            kept[0].unlink()


    def test_the_name_you_call_it_by_stays_out_of_the_log(self):
        """The file is called like the name."""
        file = wake.learned_file(wake.extra_name_file('Hey Quokka'))
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b'not an array')
        before = state.LOG.read_text(encoding='utf-8') if state.LOG.exists() else ''
        self.assertIsNone(wake.before_learning(wake._saved, file))
        [kept] = file.parent.glob('*damaged*')
        kept.unlink()
        said = state.LOG.read_text(encoding='utf-8')[len(before):]
        self.assertEqual(('damaged' in said, 'quokka' in said.lower()), (True, False))


class AtTheSameMoment(unittest.TestCase):
    def setUp(self):
        forget(self, speaker.VOICEPRINT, speaker.LEARNED, wake.TEMPLATES, wake.LEARNED, sorting.FILE)

    def test_several_tones(self):
        np.save(speaker.VOICEPRINT, like(1, 0, 0, 0, 0, 0, 0))
        at_once(lambda number: speaker._keep_tone(like(1, *(0.9 if place == number else 0 for place in range(6)))), 6)
        self.assertEqual(speaker.tones_known(), 6)

    def test_several_calls(self):
        call = np.random.default_rng(0).normal(size=(12, 96))
        wake.save_templates([call])
        with mock.patch.object(matching, 'closest', side_effect=lambda one, other: 0.5 * matching.SAME_WORD + 0.5 * matching.WELL_KNOWN if len(other) < 50 else 9.0):
            at_once(lambda number: wake.learn_template(call + number), 6)
        self.assertEqual(len(wake.load_learned()), 6)

    def test_a_word_that_is_learned_while_you_forget_others(self):
        sorting.learned('the garden party', 'talk', from_you=True)
        real = sorting._change

        def meanwhile(work):
            with mock.patch.object(sorting, '_change', real):
                sorting.learned('garden gnomes', 'talk', from_you=True)
            return real(work)
        with mock.patch.object(sorting, '_change', meanwhile):
            sorting.plug_forgotten('garden')
        self.assertEqual((sorting._saved()[1], 'garden' in sorting._saved()[0]), ([], False))


class TheListOfWords(unittest.TestCase):
    def test_a_full_one_still_takes_new_words(self):
        """Every new word begins with one count, and those said least. So the newest was thrown away at once, for ever."""
        forget(self, sorting.FILE)
        sorting._save({**{f'old{number}': [1, 0] for number in range(sorting.MOST_WORDS - 1)}, 'login': [90, 1]}, [])
        for _ in range(5):
            sorting.learned('kubernetes', 'work')
        counts = sorting._saved()[0]
        self.assertEqual((counts.get(sorting.key('kubernetes')), counts['login'], len(counts)), ([5, 0], [90, 1], sorting.MOST_WORDS))


class NobodyElseIsLearned(unittest.TestCase):
    def setUp(self):
        self.friend = speaker.FRIENDS / 'sam.npy'
        forget(self, speaker.VOICEPRINT, speaker.LEARNED, self.friend)
        np.save(speaker.VOICEPRINT, like(1, 0, 0))
        self.friend.parent.mkdir(exist_ok=True)

    def learn(self, prints):
        return speaker.learn_from(mock.Mock(learn=lambda _: prints), None)

    def test_a_friend_who_sounds_a_little_like_you(self):
        sam = like(1, 1, 0)
        np.save(self.friend, sam)
        self.assertFalse(self.learn(sam))
        self.assertTrue(self.learn(like(1, 0.1, 0.9)))

    def test_what_was_learned_from_somebody_before_they_became_your_friend(self):
        sam = like(1, 1, 0)
        self.assertTrue(self.learn(sam))
        self.assertTrue(self.learn(like(1, 0, 0.9)))
        self.assertEqual(len(speaker._yours()), 6)
        np.save(self.friend, sam)
        self.assertEqual(len(speaker._yours()), 4)   # it does not count as you any more
        self.friend.unlink()
        self.assertEqual(len(speaker._yours()), 6)   # and nothing was deleted


class WhatYourCallTeaches(unittest.TestCase):
    def setUp(self):
        self.name, other = word(500, 900, 700), word(1500, 400, 2100)
        self.pieces = [[sound[at:at + STEP] for at in range(0, len(sound) - STEP, STEP)] for sound in (np.concatenate([BLOCK * 0] * 10 + [self.name]), other)]
        self.wake = wake.WakeWord([wake.make_template(self.name)], 0.4)

    def test_one_call_is_one_call(self):
        """On its way to waking up it comes close, too. That is no failed try, but the same call without its end."""
        self.assertTrue(any(self.wake.heard_in(piece) for piece in self.pieces[0]))
        self.assertTrue(self.wake.missed)
        self.assertEqual(len(self.wake.calls()), 1)

    def test_a_try_that_really_failed_is_learned_too(self):
        failed = np.ones((9, 96))
        self.wake.missed.append((0.0, failed))
        self.assertTrue(any(self.wake.heard_in(piece) for piece in self.pieces[0]))
        self.assertIs(self.wake.calls()[0], failed)

    def test_looking_for_the_name_in_your_message_teaches_nothing(self):
        any(self.wake.heard_in(piece) for piece in self.pieces[0])
        chat = Conversation(self.wake, mock.Mock(), Anyone(), None, None, settings.DEFAULTS)
        chat.spoke = True
        before = self.wake.heard, self.wake.clock, list(self.wake.missed), list(self.wake.misses)
        for chat.recording, found in ((self.pieces[0], True), (self.pieces[1], False)):
            self.assertEqual(chat.called_again(), found)
            after = self.wake.heard, self.wake.clock, list(self.wake.missed), list(self.wake.misses)
            self.assertIs(after[0], before[0])
            self.assertEqual((after[1], len(after[2]), after[3]), (before[1], len(before[2]), before[3]))

    def call(self, *likenesses):
        """Calls that all sound like the name, one second after the other. The last one is followed by a message of yours."""
        ears = mock.Mock(near_miss=None, weak=None, closest=0.39, threshold=0.4, clock=20.0, heard_in=lambda _: True)
        chat = Conversation(ears, mock.Mock(active=lambda _: False), mock.Mock(knows_voices=True), lambda: True, None, settings.DEFAULTS)
        chat.bar = 0.3
        for chat.likeness in (lambda _, one=one: one for one in likenesses):
            ears.clock += 1
            chat.feed(BLOCK)
        return chat

    def test_a_call_that_was_ignored_wrongly_counts_too(self):
        """Without it only the calls above the limit are remembered, so the limit goes up and up, and twice as many of your calls are ignored."""
        self.assertEqual(self.call(0.2, 0.5).call_voices, [0.2, 0.5])
        self.assertEqual(self.call(0.5).call_voices, [0.5])
        self.assertEqual(self.call(LOWEST_BAR - 0.01, 0.5).call_voices, [0.5])   # a noise, not you
        it = learning.Learning()
        it.config, it.learned_at = {'learn': True, 'group': False}, -1000.0
        chat = self.call(0.2, 0.5)
        chat.owner.who, chat.owner.best, chat.owner.seconds = 'me', 0.9, 1.0
        with mock.patch.object(learning, 'in_background'), mock.patch.object(learning, 'tuning') as tuned:
            it.learn(chat)
        self.assertEqual([one.args[0] for one in tuned.call_was_yours.call_args_list], [0.2, 0.5])


if __name__ == '__main__':
    unittest.main()
