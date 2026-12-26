"""The key that makes the assistant listen, and words in a voice that was not certain, which wait in the input box. No real key is pressed here."""
import itertools
import json
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_friday import BLOCK, Anyone, patient, text_window  # it also gives every test an empty FRIDAY_HOME, before the assistant is loaded

from friday.rules import settings
from friday.logic import checkup, listener, sending
from friday.logic.channel import Refused
from friday.outside import box, state, talk_key, window
from friday.ui import app, cli
from friday.rules.conversation import REST_OF_THE_NAME, Conversation


def tidy(test):
    def clean():
        for file in (state.CONFIG, state.LAST_GOOD, state.KEY_TAKEN, state.PAUSED, *state.QUEUE.glob('*')):
            state.remove(file)
    clean()
    test.addCleanup(clean)
    test.addCleanup(window.NOT_TYPING.clear)


def said():
    found = [json.loads(file.read_text(encoding='utf-8')) for file in sorted(state.QUEUE.glob('*'))]
    for file in state.QUEUE.glob('*'):
        file.unlink()
    return [one.get('phrase') for one in found]


class Choosing(unittest.TestCase):
    setUp = tidy

    def test_what_can_be_used(self):
        for keys in ('Ctrl+Alt+T', 'Ctrl+Shift+K', 'F9', 'Shift+F9', 'Insert', 'Pause', 'Ctrl+Alt+Shift+Home', talk_key.SUGGESTED):
            self.assertIsNone(talk_key.problem(keys), keys)
        for keys in ('T', 'Shift+T', 'Ctrl+C', 'Alt+T', 'Alt+F4', 'Ctrl+Alt+1', '1', 'Ctrl+Space', 'Enter', 'Ctrl+Escape', 'Tab', 'F12', 'Home', 'Ctrl+Pause', 'Win+F9', 'Ctrl+Ctrl+T', '', 'x', 'Ctrl+Alt+Other', 5, None, 'F9\n', 'Ctrl+Alt+T; x'):
            self.assertTrue(talk_key.problem(keys), keys)

    def test_no_key_that_answers_a_question_or_sends_something(self):
        """Pressing it would look like your answer to a permission question."""
        self.assertFalse(set(talk_key.CODES.values()) & {*window.ANSWER_KEYS, *window.SENDING_KEYS, 0x08, 0x09, 0x2E})

    def test_it_is_off_until_you_choose_one(self):
        self.assertEqual(talk_key.chosen(state.load_config()), '')
        state.save_config(by_key=True)
        self.assertEqual(talk_key.chosen(state.load_config()), '')      # switched on, nothing chosen yet
        with mock.patch.object(talk_key, 'is_free', return_value=True):
            self.assertIsNone(talk_key.choose('Alt+Ctrl+T'))
        self.assertEqual(talk_key.chosen(state.load_config()), 'Ctrl+Alt+T')
        state.pause()
        self.assertEqual(talk_key.chosen(state.load_config()), '')      # paused: other programs get it
        state.PAUSED.unlink()
        state.save_config(by_key=False)
        self.assertEqual(talk_key.chosen(state.load_config()), '')
        self.assertEqual(state.load_config()['talk_key'], 'Ctrl+Alt+T')  # it is remembered for the next time

    def test_a_key_of_another_program_is_refused_and_nothing_changes(self):
        with mock.patch.object(talk_key, 'is_free', return_value=False):
            self.assertIn('another program', talk_key.choose('F9'))
        self.assertEqual((state.load_config()['by_key'], state.load_config()['talk_key']), (False, ''))

    def test_settings_changed_by_hand(self):
        for bad in (5, None, 'ctrl+t; del', 'F9\n', ['F9'], ' '):
            state.write_atomic(state.CONFIG, json.dumps({'by_key': True, 'talk_key': bad}))
            self.assertEqual(state.load_config()['talk_key'], '', bad)
        state.write_atomic(state.CONFIG, json.dumps({'by_key': True, 'talk_key': 'T'}))   # it would take the letter away from every program
        self.assertEqual(talk_key.chosen(state.load_config()), '')

    def test_the_app_and_the_command(self):
        asked = app.Asked(mock.Mock())
        with mock.patch.object(talk_key, 'is_free', return_value=True), mock.patch('builtins.print'):
            self.assertIsNone(asked.choose_key('F9'))
            self.assertTrue(asked.choose_key({'x': 1}))
            self.assertEqual(state.load_config()['talk_key'], 'F9')
            cli.key('off')
            self.assertFalse(state.load_config()['by_key'])
            cli.key('on')                       # the one from before
            self.assertEqual((state.load_config()['by_key'], state.load_config()['talk_key']), (True, 'F9'))
            state.save_config(talk_key='', by_key=False)
            cli.key('on')                       # none yet: the suggested one
            self.assertEqual(state.load_config()['talk_key'], talk_key.SUGGESTED)
            with self.assertRaises(Refused):
                cli.key('T')
        self.assertIsNone(asked.change('by_key', False))
        self.assertTrue(asked.change('talk_key', 'F9'))   # only `choose_key`, which looks whether it can be used

    def test_the_check(self):
        self.assertTrue(checkup.your_key()[0])
        state.save_config(by_key=True)
        self.assertIsNone(checkup.your_key()[0])
        state.save_config(talk_key='F9')
        self.assertTrue(checkup.your_key()[0])
        state.write_atomic(state.KEY_TAKEN, '')
        self.assertFalse(checkup.your_key()[0])


class WithWindows(unittest.TestCase):
    """Windows' own part, with a message instead of a real key press."""
    setUp = tidy
    KEYS = 'Ctrl+Alt+Shift+F24'   # no keyboard has it

    def test_windows_tells_only_about_this_key(self):
        key, seen = talk_key.KeyToTalk(), []

        def work():
            key.look(self.KEYS)
            seen.append(key.held)
            key.look(self.KEYS)
            seen.append(key.pressed())
            window.user32.PostThreadMessageW(window.kernel32.GetCurrentThreadId(), talk_key.WM_HOTKEY, talk_key.NUMBER, 0)
            key.look(self.KEYS)
            seen.append(key.pressed())
            seen.append(talk_key.is_free('Ctrl+Alt+Shift+F23'))
            key.done()
            seen.append(key.pressed())
            key.look('')
            seen.append(key.held)
        with mock.patch.object(window.user32, 'GetAsyncKeyState', return_value=0):
            one = threading.Thread(target=work)
            one.start()
            one.join(5)
        self.assertEqual(seen, [self.KEYS, False, True, True, False, ''])
        self.assertTrue(talk_key.is_free(self.KEYS))       # given back

    def test_two_programs_cannot_have_the_same_key(self):
        first, second = talk_key.KeyToTalk(), talk_key.KeyToTalk()
        first.look(self.KEYS)
        self.addCleanup(first.look, '')
        other = threading.Thread(target=lambda: second.look(self.KEYS))   # as Windows sees it, another one asks
        other.start()
        other.join(5)
        self.assertEqual((first.held, second.held, state.KEY_TAKEN.exists()), (self.KEYS, '', True))
        self.assertIn('used by another program', state.LOG.read_text(encoding='utf-8'))

    def test_nothing_happens_before_you_let_go(self):
        """With Ctrl and Alt still down the Space that starts the recording would be Ctrl+Alt+Space."""
        key, down = talk_key.KeyToTalk(), iter([0x8000, 0x8000, 0x8000])
        key.held = 'Ctrl+Alt+T'
        with mock.patch.object(window.user32, 'GetAsyncKeyState', side_effect=lambda code: next(down, 0)) as asked:
            self.assertTrue(key.was_let_go())
        self.assertGreater(asked.call_count, 6)
        with mock.patch.object(window.user32, 'GetAsyncKeyState', return_value=0x8000), mock.patch.object(talk_key, 'LET_GO', 0.05):
            self.assertFalse(key.was_let_go())

    def test_an_old_press_is_forgotten(self):
        key = talk_key.KeyToTalk()
        key.pressed_at = time.monotonic() - talk_key.FRESH - 1
        self.assertFalse(key.pressed())

    def test_the_key_itself_is_no_typing(self):
        """Otherwise the assistant would think that you write something, and leave your message."""
        self.assertIn(ord('T'), window.WRITING_KEYS)
        with mock.patch.object(window.user32, 'GetAsyncKeyState', side_effect=lambda code: 1 if code == ord('T') else 0):
            self.assertTrue(window.touched(window.WRITING_KEYS))
            window.NOT_TYPING.add(ord('T'))
            self.assertFalse(window.touched(window.WRITING_KEYS))


class Pressed(unittest.TestCase):
    """What the listener does when you press it."""

    def setUp(self):
        tidy(self)
        self.window = mock.MagicMock(TYPING_KEYS=(), ANSWER_KEYS=())
        for patch in (mock.patch('friday.logic.listener.window', self.window), mock.patch('friday.logic.sending.window', self.window), mock.patch('friday.logic.aiming.window', self.window), mock.patch('friday.logic.listener.voice'), mock.patch('friday.logic.sending.voice'),
                      mock.patch('friday.logic.listener.in_background'), mock.patch('friday.logic.sending.in_background'), mock.patch('friday.logic.sending.recording.programs', return_value={1})):
            patch.start()
            self.addCleanup(patch.stop)
        self.window.claude_window.return_value, self.window.press.return_value = 7, True
        self.it = listener.Listener()
        self.chat = self.it.conversation
        self.addCleanup(self.it.live.end)

    def press(self):
        self.it.key.pressed_at = time.monotonic()
        self.it.hear(BLOCK)

    def test_it_listens_without_the_name(self):
        self.it.hear(BLOCK)
        self.assertFalse(self.chat.capturing)
        self.press()
        self.assertTrue(self.chat.capturing and self.chat.called and self.chat.by_key)
        self.window.press.assert_called_once_with()                       # Space, once
        self.assertFalse(self.it.key.pressed())
        self.assertIn('you pressed the key to talk', state.LOG.read_text(encoding='utf-8'))

    def test_pressed_again_your_message_is_complete(self):
        self.press()
        with mock.patch.object(self.it, 'end') as end:
            self.chat.end, self.chat.spoke = end, True
            self.press()
        end.assert_called_once()
        self.assertFalse(self.chat.capturing)
        self.assertEqual(self.chat.reason, 'your key')

    def test_while_it_speaks_it_stops_first(self):
        self.it.speaking.set()
        self.press()
        self.assertTrue(self.it.interrupted.is_set())
        self.assertFalse(self.chat.capturing)
        self.it.speaking.clear()
        self.it.reply_finished.set()                                       # as after every interruption
        self.it.hear(BLOCK)
        self.assertTrue(self.chat.capturing and self.chat.by_key)
        self.assertFalse(self.it.reply_finished.is_set())

    def test_not_while_paused_and_not_into_a_question(self):
        state.pause()
        self.press()
        self.assertFalse(self.chat.capturing)
        state.PAUSED.unlink()
        self.it.question = 'x'
        with mock.patch.object(self.it, 'hear_answer'):
            self.press()
        self.assertFalse(self.chat.capturing)
        self.it.question = None
        with mock.patch('friday.logic.listener.open_questions', return_value=['one']):
            self.press()
        self.assertFalse(self.chat.capturing or self.chat.called)
        self.window.press.assert_not_called()

    def test_with_the_switch_off_nothing_is_asked_of_windows(self):
        with mock.patch.object(talk_key, '_take') as take:
            self.it.key.look(talk_key.chosen(state.load_config()))
        take.assert_not_called()


class WhoseVoice(unittest.TestCase):
    def test_the_key_says_nothing_about_who_speaks(self):
        """Somebody may sit at your keyboard, and a television can talk while you press it."""
        decided, ended = [], []
        owner = type('Owner', (Anyone,), {'heard': False, 'knows_voices': True, 'decide': lambda _, sound, call: decided.append((len(sound), call))})()
        talk = iter([True] * 5)
        chat = Conversation(mock.Mock(near_miss=None), mock.Mock(active=lambda _: next(talk, False)), owner, lambda: True, lambda spoke, mine: ended.append((spoke, mine)), settings.DEFAULTS)
        chat.call_by_key()
        self.assertTrue(chat.yours)                                        # so you are told what went wrong
        while chat.capturing:
            chat.feed(BLOCK)
        self.assertEqual(ended, [(True, False)])                           # not sent
        self.assertIsNone(decided[0][1])                                   # no call that could speak for the words
        self.assertEqual(chat.by_key, True)

    def test_your_first_words_are_not_taken_for_the_rest_of_a_name(self):
        chat = Conversation(mock.Mock(near_miss=None), mock.Mock(), Anyone(), lambda: True, None, settings.DEFAULTS)
        chat.call_by_key()
        chat.talked_until = REST_OF_THE_NAME / 2
        self.assertFalse(chat.only_the_name)
        chat.recording = [np.full(1, number) for number in range(8)]
        for place in range(8):
            chat.words.add(place, place < 3)
        self.assertEqual(chat.said.tolist()[0], 0)
        chat.by_key = False
        self.assertTrue(chat.only_the_name)

    def test_no_call_is_learned_from_it(self):
        it = listener.Listener.__new__(listener.Listener)
        it.config, it.learned_at = {**settings.DEFAULTS, 'learn': True}, time.monotonic()
        chat = mock.Mock(called=True, by_key=True, owner=mock.Mock(who='me', best=0.9, seconds=1))
        with mock.patch('friday.logic.learning.in_background') as learn:
            it.learn(chat)
            learn.assert_not_called()
            chat.by_key, chat.call_voice = False, None
            it.learn(chat)
            learn.assert_called_once()


RULED = '─' * 40


class Screen:
    """Claude Code's box, as far as it is needed: what happens with it when a key comes."""

    def __init__(self, *rows, box=True, after=None):
        self.rows, self.box, self.after, self.keys, self.typed = list(rows) or ['❯ '], box, after, [], ''

    def lines(self):
        return ['❯ an old message', '● done', *([RULED, *self.rows, RULED] if self.box else ['Do you want to proceed?', '❯ 1. Yes']), '  ● REC']

    def write(self, text):
        self.typed += text
        self.rows = self.after(self.rows) if self.after else [*self.rows[:-1], self.rows[-1] + text]

    def press_control_u(self):
        self.keys.append('U')
        self.rows = self.rows[:-1] or ['❯ ']
        if self.rows == ['❯ ']:
            self.rows = ['❯ Try "fix the tests"']


def quick(_):
    return None


class KeptWords(unittest.TestCase):
    """The screen part."""

    def test_the_words_stay_and_are_found_again(self):
        screen = Screen('❯ fix the login page', '  and run the tests')
        mark = box.keep_here(screen, sleep=quick)
        self.assertTrue(mark)
        self.assertEqual(screen.typed, '.')                                # one sign, and never Enter
        self.assertTrue(box.take_back_here(screen, mark, sleep=quick))
        self.assertEqual(screen.rows, ['❯ Try "fix the tests"'])           # grey words of Claude Code itself: not touched
        self.assertEqual(len(screen.keys), 2)

    def test_what_you_wrote_is_never_taken_away(self):
        screen = Screen('❯ fix the login page')
        mark = box.keep_here(screen, sleep=quick)
        for rows in (['❯ my own words'], ['❯ fix the login page. and the header'], ['❯ '], ['❯ fix the login page']):
            screen.rows = rows
            self.assertFalse(box.take_back_here(screen, mark, sleep=quick), rows)
        self.assertEqual(screen.keys, [])

    def test_without_words_or_without_a_box(self):
        with mock.patch.object(box, 'KEEP_SECONDS', 0.05):
            screen = Screen('❯ ')
            self.assertEqual(box.keep_here(screen, sleep=quick), '')
            self.assertEqual(screen.keys, ['U'])                           # the sign goes again
            question = Screen(box=False)
            self.assertEqual(box.keep_here(question, sleep=quick), '')
            self.assertEqual(question.typed, '')                           # a question is open: no key at all

    def test_words_that_still_change_are_not_settled(self):
        numbers = itertools.count()
        screen = Screen('❯ one')
        lines = screen.lines
        screen.lines = lambda: [line.replace('one', f'one {next(numbers)}') for line in lines()]
        with mock.patch.object(box, 'KEEP_SECONDS', 0.05):
            self.assertEqual(box.keep_here(screen, sleep=quick), '')

    def test_a_slow_window_shows_the_sign_late(self):
        """Else the words are remembered without the sign, and later not known any more."""
        for late in (3, 6):
            screen, looks = Screen('❯ fix the login page'), itertools.count()
            lines, write = screen.lines, screen.write
            screen.write, screen.typed = lambda text, screen=screen: setattr(screen, 'typed', screen.typed + text), ''
            def slowly(screen=screen, looks=looks, lines=lines, write=write, late=late):
                if screen.typed == '.' and next(looks) == late:
                    write('')
                    screen.rows = [screen.rows[0] + '.']
                return lines()
            screen.lines = slowly
            mark = box.keep_here(screen, sleep=quick)
            self.assertTrue(box.take_back_here(screen, mark, sleep=quick), late)

    def test_a_window_that_does_not_show_the_sign_keeps_the_words_all_the_same(self):
        screen = Screen('❯ fix the login page', after=lambda rows: rows)
        with mock.patch.object(box, 'KEEP_SECONDS', 0.05):
            self.assertTrue(box.keep_here(screen, sleep=quick))

    def test_a_window_that_does_not_empty_is_left_in_time(self):
        """The listener waits for this when you call again, and gives up after HELPER_SECONDS: 60 keys took five of the six seconds here, and more on GitHub's computers."""
        screen = Screen('❯ fix the login page')
        mark = box.keep_here(screen, sleep=quick)
        screen.press_control_u = lambda: screen.keys.append('U')
        with mock.patch.object(box, 'SECONDS', 0.05), mock.patch.object(box, 'MOST_KEYS', 10 ** 9):
            self.assertFalse(box.take_back_here(screen, mark, sleep=quick))   # and it does not say that it did
        self.assertLessEqual(max(box.SECONDS, box.KEEP_SECONDS), box.HELPER_SECONDS / 2)   # the rest is for starting the program

    def test_letters_that_a_terminal_loses(self):
        """Seen in the usual text window of Windows with Claude Code 2.1.358."""
        text = 'Tell the shop project to run the tests, మరి తర్వాత status చెప్పు. And then stop'
        shown = box.pieces('Tell the shop project to run the tests, మరితర్వాstatus చప్పు.And then stop')
        self.assertTrue(box.is_all_of(shown, text))
        for other in ('Tell the shop project to run the tests, మరితర్వాstatus చప్పు.And then stop it', 'Tell the shop project to run the test, మరితర్వాstatus చప్పు.And then stop',
                      'not Tell the shop project to run the tests, మరితర్వాstatus చప్పు.And then stop', 'Tell the shop project to run the tests, status And then stop', 'Tell the shop project', ''):
            self.assertFalse(box.is_all_of(box.pieces(other), text), other)
        rows = ['❯ ' + 'Tell the shop project to run the tests, మరితర్వాstatus', '  చప్పు.And then stop']
        screen = Screen(*rows)
        self.assertEqual(box.empty(screen, text, sleep=quick), 2)          # a joke in Telugu no longer stays in the box

    def test_only_letters_are_written(self):
        terminal = box.Terminal.__new__(box.Terminal)
        with mock.patch.object(box.Terminal, '_press') as press:
            terminal.write('a\x1b\t\r\nక😀')
        self.assertEqual(''.join(call.args[0] for call in press.call_args_list).encode('utf-16-le', 'surrogatepass').decode('utf-16-le'), 'aక😀')

    def test_a_real_console(self):
        """A hidden text window whose program draws such a box and ends with what it got."""
        code = ('got = ""\ndef draw():\n    print("\\n" * 40 + "─" * 40); print("❯ " + ("fix the login page" + got if "\\x15" not in got else "")); print("─" * 40, flush=True)\n'
                'draw()\nready()\nuntil = time.time() + 90\n'
                'while time.time() < until:\n    if msvcrt.kbhit():\n        got += msvcrt.getwch()\n        draw()\n        if got.endswith("\\x15"): sys.exit(got != ".\\x15")\n    time.sleep(0.01)\nsys.exit(5)\n')
        patient(self)
        shown = text_window(self, code)
        mark = box.keep(shown.pid)
        self.assertEqual(len(mark), 64)
        self.assertFalse(box.take_back(shown.pid, 'another mark'))
        self.assertTrue(box.take_back(shown.pid, mark))
        self.assertEqual(shown.wait(100), 0)                               # only the sign, then Ctrl+U


class NotCertain(unittest.TestCase):
    """The deciding part."""

    def setUp(self):
        tidy(self)
        for name in ('window', 'voice', 'box'):
            patch = mock.patch.object(sending, name)
            setattr(self, name, patch.start())
            self.addCleanup(patch.stop)
        for patch in (mock.patch('friday.logic.aiming.window', self.window), mock.patch.object(listener.stt, 'ready', return_value=False), mock.patch.object(sending, 'in_background'), mock.patch.object(sending.recording, 'programs', return_value={5})):
            patch.start()
            self.addCleanup(patch.stop)
        self.window.claude_above.return_value, self.window.belongs_to.return_value, self.asked = 42, True, []

    asked = ()

    def refuse(self, mark='m' * 64, goes_on=False, **more):
        it = listener.Listener.__new__(listener.Listener)
        about = {'called': True, 'yours': True, 'by_key': False, 'call_voice': 0.5, 'only_the_name': False, **more}
        chat = mock.Mock(owner=mock.Mock(best=0.4, seconds=6.0), said=np.zeros(9), **{name: about[name] for name in ('called', 'yours', 'by_key', 'call_voice', 'only_the_name')})
        chat.called_again.return_value = False
        it.conversation, it.private, it.missed, it.recorded, it.config, it.kept = chat, more.get('private', False), [], True, {**settings.DEFAULTS, 'group': more.get('group', False)}, None
        looks = iter([True, goes_on])
        it.records_by_now, it.records_now, it.details, it.asked_meanwhile = lambda: next(looks, goes_on), lambda: next(looks, goes_on), lambda: '', lambda: bool(self.asked)
        it.target, it.refused = self.window.claude_window.return_value, mock.Mock()
        self.box.keep.return_value = mark
        it.end(True, False)
        return it

    def test_the_words_wait_for_your_enter(self):
        it = self.refuse()
        self.box.keep.assert_called_once_with(42)
        self.window.press.assert_not_called()                              # no Escape, and above all no Space and no Enter
        self.assertEqual(said(), ['kept_for_you'])
        self.assertEqual(it.kept, (42, 'm' * 64))
        self.assertFalse(state.VOICE_TURN.exists())                        # whatever is sent now counts as typed

    def test_when_it_was_not_seen_to_work_everything_is_as_before(self):
        self.refuse(mark='', goes_on=True)
        self.window.press.assert_called_once_with(self.window.VK_ESCAPE)
        self.assertEqual(said(), ['not_known'])
        self.window.press.reset_mock()
        self.refuse(mark='m' * 64, goes_on=True)                           # it still records: thrown away
        self.window.press.assert_called_once_with(self.window.VK_ESCAPE)
        self.window.press.reset_mock()
        said()
        self.refuse(mark='', goes_on=False)                                # it ended, but the words are not there
        self.window.press.assert_not_called()                              # Escape would stop Claude's work now
        self.assertEqual(said(), ['not_known'])

    def test_a_question_or_another_window_that_came_meanwhile_gets_no_escape(self):
        """Looking at the screen takes seconds."""
        self.box.keep.side_effect = lambda _: self.asked.append(1) or ''
        self.refuse(goes_on=True)
        self.window.press.assert_not_called()
        self.box.keep.side_effect = lambda _: setattr(self.window.claude_window, 'return_value', 99) or ''
        self.window.touched.return_value = True                            # you are typing there
        self.refuse(goes_on=True)
        self.window.press.assert_not_called()

    def test_only_after_your_own_call(self):
        for more in ({'yours': False, 'call_voice': 0.1}, {'called': False}, {'group': True}):
            self.refuse(**more)
            self.box.keep.assert_not_called()
            self.window.press.assert_called_once_with(self.window.VK_ESCAPE)
            self.window.press.reset_mock()

    def test_not_when_it_is_unclear_which_window_records(self):
        for above, belongs in ((0, True), (42, False)):
            self.window.claude_above.return_value, self.window.belongs_to.return_value = above, belongs
            self.refuse()
            self.box.keep.assert_not_called()

    def test_calling_again_makes_room(self):
        it = self.refuse()
        it.take_back_kept()
        self.box.take_back.assert_called_once_with(42, 'm' * 64)
        it.take_back_kept()
        self.box.take_back.assert_called_once()                            # once, and never again
        it.kept, self.window.belongs_to.return_value = (42, 'x'), False    # you talk to another window now
        it.take_back_kept()
        self.box.take_back.assert_called_once()


if __name__ == '__main__':
    unittest.main()
