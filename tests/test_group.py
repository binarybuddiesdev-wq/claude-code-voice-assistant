"""Several people in one message, see group.py. Every "voice" here is a level of loudness; the real measurements stand beside the limits in group.py."""
import contextlib
import io
import json
import threading
import time
import unittest
from unittest import mock

import numpy as np
from test_friday import BLOCK, forget_settings, replaced   # it also gives every test an empty FRIDAY_HOME, before Friday is loaded

from friday import hook
from friday.logic import prompts
from friday.logic import group, sending
from friday.outside import state
from friday.rules.languages import FIXED, LANGUAGES, command_in
from friday.rules.voices import Owner
from friday.rules.conversation import GROUP_SECONDS, MESSAGE_SECONDS, Conversation
from friday.rules import settings
from friday.rules import together
from friday.rules import events
from friday.rules import whose


class FakeVoices:
    """0.1 is one person, 0.2 the next, and so on: each has a direction of its own."""

    def describe(self, audio):
        levels = np.bincount(np.round(np.abs(audio) * 10).astype(int), minlength=30)[:30].astype(float)
        levels[0] = 0.01
        return levels / np.linalg.norm(levels)


def full():
    raise OSError('the disk is full')


def print_of(person):
    return np.eye(30)[[person]]


def says(person, seconds):
    return [(np.full(1600, person / 10, dtype=np.float32), True)] * round(seconds * 10)


SILENCE = [(np.zeros(1600, dtype=np.float32), False)] * 5


def heard(talk, people=None, **more):
    one = group.Group(FakeVoices(), people or {}, **more)
    for block, talking in talk:
        one.add(block, talking)
    return one.finish()


class WhoSaidWhat(unittest.TestCase):
    def test_people_with_and_without_a_name(self):
        turns = heard([*says(1, 3), *SILENCE, *says(2, 4), *SILENCE, *says(5, 3), *SILENCE, *says(1, 3)], {'me': print_of(1), 'Ravi': print_of(2)})
        self.assertEqual([(name, int(seconds)) for name, seconds, _ in turns], [('me', 3), ('Ravi', 4), (1, 3), ('me', 3)])

    def test_the_noise_of_the_room_is_nobody(self):
        """A pause that was taken for speech was one more voice, and then nothing of the message was remembered."""
        def talk(second):
            room = [(np.full(1600, 0.1, dtype=np.float32), False)] * 5
            return [*says(5, 4), *room, *says(second, 3), *room, *says(5, 3), *room]
        names = lambda second, together: {name for name, *_ in heard(talk(second), {'me': print_of(5)}, together=together)}
        self.assertEqual(names(1, False), {'me'})        # as loud as the room
        self.assertEqual(names(2, False), {'me', 1})     # soft, but a voice
        self.assertEqual(names(1, True), {'me', 1})      # in a group nobody is left out: the message would count as yours alone

    def test_without_a_pause_between_them(self):
        turns = heard([*says(1, 4), *says(2, 4), *says(3, 5)])
        self.assertEqual([name for name, *_ in turns], [1, 2, 3])
        for (_, seconds, _), real in zip(turns, (4, 4, 5), strict=True):
            self.assertLess(abs(seconds - real), 0.8)

    def test_twenty_people(self):
        talk = [piece for _ in range(2) for person in range(1, 21) for piece in [*says(person, 3), *SILENCE]]
        self.assertEqual([name for name, *_ in heard(talk)], [*range(1, 21)] * 2)

    def test_a_person_keeps_the_number_in_the_next_message_for_a_while(self):
        met = together.Met()
        self.assertEqual([turn[0] for turn in heard([*says(1, 3), *SILENCE, *says(2, 3)], met=met)], [1, 2])
        self.assertEqual([turn[0] for turn in heard([*says(3, 3), *SILENCE, *says(2, 3)], met=met)], [3, 2])
        met.last -= together.FORGET + 1
        self.assertEqual([turn[0] for turn in heard([*says(3, 3)], met=met)], [1])

    def test_each_one_gets_the_own_words(self):
        writer = mock.Mock(text=lambda sound: f'words{round(float(np.abs(sound).mean()) * 10)}')
        turns = heard([*says(1, 3), *SILENCE, *says(2, 3)], transcriber=writer)
        self.assertEqual([words for *_, words in turns], ['words1', 'words2'])

    def test_slow_writing_never_holds_the_names_back(self):
        writer = mock.Mock(text=lambda sound: time.sleep(0.3) or 'x')
        one = group.Group(FakeVoices(), {}, writer)
        for block, talking in [piece for person in range(1, 9) for piece in [*says(person, 2.6), *SILENCE]]:
            one.add(block, talking)
        began = time.monotonic()
        turns = one.finish(patience=0.5)
        self.assertLess(time.monotonic() - began, 2)
        self.assertEqual(len(turns), 8)

    def test_the_beginning_is_not_lost_and_nothing_comes_twice(self):
        one = group.Group(FakeVoices(), {})
        quiet = [(np.full(1600, 0.001 * i, dtype=np.float32), False) for i in range(1, 9)]   # the first sounds, before speech is noticed
        for block, talking in [*quiet, *says(1, 14)]:
            one.add(block, talking)
        one.finish()
        self.assertAlmostEqual(float(one.found[0].sound[0]), 0.006)
        self.assertEqual(sum(stretch.pieces for stretch in one.found), 143)

    def test_nothing_and_a_cough(self):
        self.assertEqual(heard([]), [])
        self.assertEqual(heard([*says(1, 0.2), *SILENCE]), [])
        self.assertEqual([turn[0] for turn in heard([*says(1, 0.5), *SILENCE])], [1])

    def test_an_error_in_one_piece_loses_only_that_piece(self):
        voices = FakeVoices()
        real, calls = voices.describe, []

        def sometimes(audio):
            calls.append(1)
            if len(calls) == 1:
                raise ValueError('no')
            return real(audio)
        voices.describe = sometimes
        one = group.Group(voices, {})
        for block, talking in [*says(1, 3), *SILENCE, *says(2, 3)]:
            one.add(block, talking)
        self.assertEqual([turn[0] for turn in one.finish()], [1])

    def test_no_thread_stays_behind(self):
        before = threading.active_count()
        for _ in range(5):
            one = group.Group(FakeVoices(), {})
            one.stop()
            one.thread.join(5)
        self.assertEqual(threading.active_count(), before)


class WhatClaudeHears(unittest.TestCase):
    def setUp(self):
        self.addCleanup(state.WHO_SAID.unlink, missing_ok=True)
        self.addCleanup(forget_settings)

    def prompt(self, turns, together=True, who='me', text='what do you all think of it', **settings):
        state.save_config(**{'group': together, 'speak_replies': 'voice', **settings})
        state.write_atomic(state.VOICE_TURN, who)
        state.write_atomic(state.WHO_SAID, json.dumps({'group': together, 'turns': turns}))
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            prompts.on_prompt({'prompt': text, 'session_id': 's'})
        self.assertFalse(state.WHO_SAID.exists())
        return said.getvalue()

    def test_a_fault_in_the_hook_never_makes_it_the_users_word(self):
        real = state.write_atomic
        for broken in (mock.patch.object(prompts, 'who_spoke', side_effect=PermissionError('in use')),
                       mock.patch.object(state, 'write_atomic', side_effect=lambda path, *more, **details: full() if path.parent == state.BUSY else real(path, *more, **details))):
            state.save_config(group=True)
            real(state.VOICE_TURN, 'me')
            real(state.WHO_SAID, json.dumps({'group': True, 'turns': [['me', 3, 'shall we'], ['Ravi', 2, 'yes, delete it']]}))
            said = io.StringIO()
            said.reconfigure = lambda **_: None
            sent = mock.Mock(buffer=mock.Mock(read=lambda: b'{"prompt": "yes, delete it", "session_id": "s"}'))
            with broken, mock.patch.object(hook.sys, 'argv', ['hook', 'prompt']), mock.patch.object(hook.sys, 'stdin', sent), contextlib.redirect_stdout(said), \
                    mock.patch.object(state, 'is_running', return_value=True), mock.patch.object(state, 'log') as log:
                hook.main()
            self.assertIn('hook failed', log.call_args.args[0])
            self.assertIn('not known who said it', said.getvalue())
            self.assertIn("needs the user's own yes", said.getvalue())
            state.VOICE_TURN.unlink(missing_ok=True)

    def test_who_spoke_waits_for_a_file_that_is_in_use(self):
        state.write_atomic(state.VOICE_TURN, 'Ravi')
        with mock.patch.object(type(state.VOICE_TURN), 'read_text', side_effect=[PermissionError, 'Ravi']):
            self.assertEqual(prompts.who_spoke(), 'Ravi')

    def test_who_said_what_and_whose_word_counts(self):
        said = self.prompt([['me', 3, 'shall we "delete" it'], ['Ravi', 2, 'yes'], [1, 2, '']])
        self.assertIn('the user (3 s): "shall we \'delete\' it"; Ravi (2 s): "yes"; person 1 (2 s). ', said)
        self.assertIn('ask for that yes once more', said)

    def test_the_numbers_about_an_unknown_voice(self):
        stretch = mock.Mock(loud=np.array([2.0] * 6 + [1.0] * 4))
        pieces = [(stretch, 0, 6, 0), (stretch, 6, 10, 1)]
        self.assertEqual(group.Group.numbers(pieces, 1, 0.213), 'likeness 0.21, 0.5 times as loud as the others, begins after 60 % of the speech')
        self.assertIn('0 %', group.Group.numbers(pieces[1:], 1, 0.1))   # nobody else in it

    def test_you_alone_are_just_you(self):
        self.assertNotIn('talked in this message', self.prompt([['me', 3, 'hello']]))
        self.assertNotIn("not the user's", self.prompt([['me', 3, '']], together=False))

    def test_somebody_else_in_your_message_is_mentioned_without_a_group_too(self):
        self.assertIn("Not all of this message is the user's own voice. By voice, in order: the user (3 s); person 1 (4 s).", self.prompt([['me', 3, ''], [1, 4, '']], together=False))

    def test_it_is_said_also_when_replies_are_not_spoken(self):
        self.assertIn('person 1', self.prompt([['me', 3, ''], [1, 4, '']], speak_replies='never'))
        self.assertIn('spoken by Ravi', self.prompt([['Ravi', 3, '']], together=False, who='Ravi', speak_replies='never'))

    def test_a_group_cannot_switch_it_off_but_you_alone_can(self):
        self.assertNotIn('"block"', self.prompt([['me', 2, ''], [1, 2, '']], text='turn off'))
        self.assertIn('"block"', self.prompt([['me', 2, '']], text='turn off'))
        self.assertFalse(prompts.obey('group', 'Ravi', {}))
        for file in state.QUEUE.glob('*'):
            file.unlink()

    def test_when_it_is_not_ready_in_time_nobody_counts_as_you(self):
        state.write_atomic(state.WHO_SAID, '{"group": true}')
        found = prompts.who_said_what(patience=0.1)
        self.assertIn('not known', whose.several(found))
        self.assertEqual((prompts.who_said_what(patience=0.1), whose.several({})), ({}, ''))

    def test_in_a_group_nothing_unclear_counts_as_you(self):
        self.assertIn('not known', self.prompt([]))                                      # nobody could be told apart
        self.assertNotIn('"block"', self.prompt([], text='turn off'))
        for turns, more in (([['me', 2, '']], {'unsure': True}), (None, {})):
            state.save_config(group=True, speak_replies='voice')
            state.write_atomic(state.VOICE_TURN, 'me')
            if turns:
                state.write_atomic(state.WHO_SAID, json.dumps({'group': True, 'turns': turns, **more}))
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                prompts.on_prompt({'prompt': 'turn off', 'session_id': 's'})
            self.assertIn('not known', said.getvalue())
            self.assertNotIn('"block"', said.getvalue())

    def test_a_long_meeting_fits_into_what_claude_code_takes(self):
        turns = [[1 + i % 20, 6.5, ' '.join(['పదాలు'] * 30)] for i in range(90)]
        self.assertLessEqual(len(whose.listed(turns)), whose.MOST_TURNS_CHARS + 20)
        for language in LANGUAGES:
            self.assertLess(len(self.prompt(turns, language=language)), 10000, language)


class OnlyItsOwnMessage(unittest.TestCase):
    def setUp(self):
        self.addCleanup(state.WHO_SAID.unlink, missing_ok=True)

    def test_a_late_result_does_not_land_on_the_next_message(self):
        sender, late = sending.Sending(), []
        with mock.patch.object(sending, 'in_background', lambda work, *details: late.append(lambda: work(*details))):
            for who in (1, 2):
                chat = mock.Mock(group=mock.Mock(together=True, unsure=False))
                chat.group.finish.return_value = [(who, 3, '')]
                sender.tell_who_said_what(chat)
        late[0]()
        self.assertNotIn('turns', json.loads(state.WHO_SAID.read_text(encoding='utf-8')))
        late[1]()
        self.assertEqual(json.loads(state.WHO_SAID.read_text(encoding='utf-8'))['turns'], [[2, 3, '']])
        with mock.patch.object(state, 'log'):
            sender.message_is_lost('a test')
        late[1]()
        self.assertFalse(state.WHO_SAID.exists())

    def test_a_group_says_when_it_is_not_sure(self):
        for people, sure in (([(1, 6)], True), ([(1, 6), (4, 1), (1, 6)], False)):
            one = group.Group(FakeVoices(), {'me': print_of(1)})
            for who, seconds in people:
                for block, talking in [*says(who, seconds), *SILENCE]:
                    one.add(block, talking)
            self.assertEqual({name for name, *_ in one.finish()}, {'me'})
            self.assertEqual(one.unsure, not sure, people)
        for seconds in (1, 1.8):   # a friend whose voice it knows, with only a word or two
            one = group.Group(FakeVoices(), {'me': print_of(1), 'Ravi': print_of(4)})
            for who, long in ((1, 6), (4, seconds), (1, 6)):
                for block, talking in [*says(who, long), *SILENCE]:
                    one.add(block, talking)
            names = {name for name, *_ in one.finish()}
            self.assertTrue(one.unsure or 'Ravi' in names, (seconds, names))
        broken = group.Group(mock.Mock(describe=mock.Mock(side_effect=ValueError('no'))), {'me': print_of(1)})
        with mock.patch.object(state, 'log'):
            for block, talking in [*says(1, 3), *SILENCE]:
                broken.add(block, talking)
            self.assertEqual((broken.finish(), broken.unsure), ([], True))


class InTheApp(unittest.TestCase):
    def test_the_history_shows_several_people(self):
        import re

        for line, title in (('3 people spoke in this message, 1 of them I know', 'Several people spoke'), ("could not tell who spoke: ValueError('no')", 'Could not tell who spoke'),
                            ("hook failed: OSError('the disk is full')", 'A fault between me and Claude')):
            self.assertEqual(next(event[2] for event in events.EVENTS if re.match(event[0], line)), title)


class TheMessageOfAGroup(unittest.TestCase):
    def talk(self, sound, together=True, yours=True, called=True):
        ended = []
        owner = Owner(FakeVoices(), {'me': print_of(1)})
        chat = Conversation(mock.Mock(), mock.Mock(active=lambda block: block.any()), owner, lambda: True, lambda *how: ended.append(how), {**settings.DEFAULTS, 'group': together})
        chat.called, chat.yours = called, yours
        chat.start(chat.begin, 8)
        for block, _ in sound:
            if not chat.capturing:
                break
            chat.listen(block)
        return ended, chat

    PAUSE = [(np.zeros(1600, dtype=np.float32), False)] * 60

    def test_others_keep_it_open_only_in_a_group(self):
        sound = [*says(1, 3), *says(4, 9), *self.PAUSE]
        ended, chat = self.talk(sound)
        self.assertEqual((ended, round(chat.talked_until)), ([(True, True)], 12))
        ended, chat = self.talk(sound, together=False)
        self.assertLess(chat.talked_until, 6)

    def test_it_counts_when_you_called_or_spoke(self):
        others = [*says(4, 20), *self.PAUSE]
        self.assertEqual(self.talk(others)[0], [(True, True)])
        self.assertEqual(self.talk(others, yours=False)[0], [(True, False)])    # somebody else said the name
        self.assertEqual(self.talk(others, called=False)[0], [(True, False)])   # after an answer, without a call
        self.assertEqual(self.talk(others, together=False)[0], [(True, False)])

    def test_it_ends_before_claude_code_does(self):
        self.assertLess(GROUP_SECONDS, 600)
        for several, seconds in ((True, GROUP_SECONDS), (False, MESSAGE_SECONDS)):
            _, chat = self.talk(says(1, 1), together=several)
            chat.total = seconds
            chat.listen(BLOCK)
            self.assertEqual((chat.capturing, chat.reason), (False, 'too long'))

    def test_the_listener_tells_it_before_the_key(self):
        screen = replaced(self, 'window')
        replaced(self, 'voice')
        from friday.logic import listener
        state.save_config(group=True)
        self.addCleanup(forget_settings)
        with mock.patch('friday.logic.listener.shared_voices', FakeVoices), mock.patch('friday.logic.listener.listen_for_names'):
            one = listener.Listener()
        chat = one.conversation
        self.assertIsNotNone(chat.gather)
        chat.start(lambda: True, 8)
        for block, talking in [*says(1, 3), *SILENCE, *says(2, 3)]:
            chat.group.add(block, talking)
        seen = []
        screen.press.side_effect = lambda *_: seen.append(state.WHO_SAID.exists())
        chat.recording = [BLOCK]
        with mock.patch.object(one, 'follow_message'):
            one.send(chat, False)
        self.assertEqual(seen, [True])
        self.assertEqual([turn[0] for turn in prompts.who_said_what()['turns']], [1, 2])

    def test_the_command_by_voice(self):
        self.assertEqual([command_in(words, ['Friday']) for words in ('Friday, group mode on', 'గ్రూప్ మోడ్ ఆఫ్', 'group mode is a nice idea')], ['group', 'alone', None])
        for entry in LANGUAGES.values():
            self.assertTrue(entry['group'] and entry['alone'])
        self.assertNotIn('group', FIXED)


if __name__ == '__main__':
    unittest.main()
