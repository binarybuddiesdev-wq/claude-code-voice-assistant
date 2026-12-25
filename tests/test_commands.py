"""The `friday` command, turning on and off, and `friday check`: above all what they say and leave alone when something is wrong. Nothing is started, opened or sent."""
import contextlib
import io
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from test_friday import BLOCK   # noqa: F401  it gives every test an empty FRIDAY_HOME, before the assistant is loaded

from friday.logic import checkup, choices, upkeep
from friday.outside import claude_settings, fetch, programs, speaker, state, wake, window
from friday.logic.channel import Refused
from friday.ui import cli, terminal
from friday.rules import settings


def told(work, *details, **more):
    """What a command prints, together with its last words when it gives up."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            work(*details, **more)
        except (Refused, SystemExit) as end:
            out.write(f'GAVE UP: {end}')
    return out.getvalue()


def clean(test, *files):
    state.HOME.mkdir(parents=True, exist_ok=True)
    for file in files:   # other tests share some of them, so they come back
        before = file.read_bytes() if file.exists() else None
        test.addCleanup(lambda file=file, before=before: file.unlink(missing_ok=True) if before is None else file.write_bytes(before))
        file.unlink(missing_ok=True)


class OnAndOff(unittest.TestCase):
    def setUp(self):
        clean(self, wake.TEMPLATES, state.WANTED, state.STOP, state.PAUSED)
        for patch in (mock.patch.object(upkeep.time, 'sleep'), mock.patch.object(upkeep, 'connect_again'), mock.patch.object(upkeep, 'follow_name'), mock.patch.object(upkeep, 'startup'),
                      mock.patch.object(upkeep, 'give_space_back')):
            patch.start()
            self.addCleanup(patch.stop)
        begins = mock.patch.object(programs.subprocess, 'Popen')
        self.begins = begins.start()
        self.addCleanup(begins.stop)

    def test_without_a_name_nothing_is_started(self):
        self.assertIn('GAVE UP: Teach me my name first', told(upkeep.on))
        self.begins.assert_not_called()

    def test_it_says_on_only_when_it_really_hears_you(self):
        np.savez(wake.TEMPLATES, np.ones(3))
        with mock.patch.object(state, 'is_running', side_effect=[False] + [True] * 9), mock.patch('friday.outside.live.Reader', return_value=mock.Mock(now=lambda: ('waiting', 0, []))):
            self.begins.side_effect = lambda *_, **__: state.write_atomic(state.WANTED, '')
            self.assertIn(' is on. Say ', told(upkeep.on))
        with mock.patch.object(state, 'is_running', return_value=False), mock.patch('friday.outside.live.Reader', return_value=mock.Mock(now=lambda: ('off', 0, []))):
            self.assertIn('did not start', told(upkeep.on))

    def test_a_second_one_is_never_started(self):
        np.savez(wake.TEMPLATES, np.ones(3))
        state.write_atomic(state.PAUSED, '')
        with mock.patch.object(state, 'is_running', return_value=True):
            self.assertIn('already on', told(upkeep.on))
        self.begins.assert_not_called()
        self.assertFalse(state.PAUSED.exists())

    def test_off_says_so_only_when_it_has_stopped(self):
        state.write_atomic(state.WANTED, '')
        with mock.patch.object(state, 'is_running', return_value=True):
            self.assertIn('GAVE UP', told(upkeep.off))
        self.assertTrue(state.STOP.exists())
        self.assertFalse(state.WANTED.exists())   # so that nothing starts it again
        with mock.patch.object(state, 'is_running', side_effect=[True, True, False]):
            self.assertIn('The microphone is closed', told(upkeep.off))


class SecretsAreTypedByYou(unittest.TestCase):
    def test_neither_a_key_nor_a_password_is_asked_for_where_claude_can_see_it(self):
        with mock.patch.object(terminal, 'is_yours', return_value=False), mock.patch('getpass.getpass') as asked, tempfile.TemporaryDirectory() as folder:
            self.assertIn('stays private', told(terminal.sarvam_key))
            self.assertIn('stays private', told(terminal.save_backup, folder))
            self.assertEqual(list(Path(folder).iterdir()), [])
        asked.assert_not_called()

    def test_two_different_passwords_or_an_empty_key_change_nothing(self):
        with mock.patch.object(terminal, 'is_yours', return_value=True), tempfile.TemporaryDirectory() as folder, mock.patch('friday.outside.sarvam.save_key') as saved:
            with mock.patch('getpass.getpass', side_effect=['one password', 'another password']):
                self.assertIn('not the same', told(terminal.save_backup, folder))
            with mock.patch('getpass.getpass', return_value=' '):
                self.assertIn('Nothing was changed', told(terminal.sarvam_key))
            self.assertEqual(list(Path(folder).iterdir()), [])
        saved.assert_not_called()

    def test_the_terminal_that_the_app_opened_stays_until_you_have_read_it(self):
        with mock.patch('builtins.input') as waits:
            self.assertIn('There is no folder', told(terminal.save_backup, 'Z:/not there', stay=True))
            waits.assert_called_once()

    def test_a_backup_is_not_put_back_while_the_assistant_uses_these_files(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch('friday.logic.backup.restore') as restored:
            file = Path(folder, 'x.backup')
            self.assertIn('There is no file', told(terminal.restore_backup, str(file)))
            file.write_bytes(b'x')
            with mock.patch.object(state, 'is_running', return_value=True):
                self.assertIn('Turn me off first', told(terminal.restore_backup, str(file)))
        restored.assert_not_called()


class TheCheck(unittest.TestCase):
    """Something damaged or missing must never look good."""

    def setUp(self):
        clean(self, wake.TEMPLATES, speaker.VOICEPRINT, state.CONFIG, state.LAST_GOOD, state.LOG)

    def test_the_name_and_your_voice(self):
        for file, look in ((wake.TEMPLATES, checkup.name), (speaker.VOICEPRINT, checkup.your_voice)):
            self.assertFalse(look()[0], 'missing')
            file.write_bytes(b'damaged')
            self.assertEqual((look()[0], 'damaged' in look()[1]), (False, True))
        np.savez(wake.TEMPLATES, np.ones(3), np.ones(3))
        self.assertEqual(checkup.name(), (True, 'I know it from 2 recordings of yours.'))
        with mock.patch.object(speaker, 'load_owner'):
            self.assertEqual(checkup.your_voice(), (True, 'I know it.'))
            state.save_config(listen_to='everyone')
            self.assertEqual(checkup.your_voice(), (True, 'I know it, but you let me listen to everyone.'))

    def test_claude_code(self):
        with mock.patch.object(claude_settings, 'read', side_effect=ValueError):
            self.assertIn('cannot be read', checkup.claude_code()[1])
        with mock.patch.object(claude_settings, 'read', return_value={}):
            self.assertIn('not connected', checkup.claude_code()[1])
            with mock.patch.object(claude_settings, 'connected', return_value=True), mock.patch.object(state, 'is_running', return_value=True):
                self.assertIn('voice input is off', checkup.claude_code()[1])
            with mock.patch.object(claude_settings, 'connected', return_value=True), mock.patch.object(state, 'is_running', return_value=False):
                for signed_in in (True, False, None):
                    with mock.patch.object(claude_settings, 'sign_in', return_value=(signed_in, 'words')):
                        self.assertEqual(checkup.claude_code()[0], signed_in)

    def test_a_voice_service_that_cannot_be_reached(self):
        with mock.patch.object(fetch.socket, 'create_connection', side_effect=OSError):
            self.assertFalse(checkup.speaking()[0])
        with mock.patch.object(fetch.socket, 'create_connection') as reached:
            self.assertTrue(checkup.speaking()[0])
            self.assertEqual(reached.call_args.args[0], ('speech.platform.bing.com', 443))

    def test_only_todays_problems_are_counted_and_none_of_their_words_shown(self):
        now, before = (time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() - ago)) for ago in (60, 3 * 86400))
        self.assertTrue(checkup.lately()[0])
        state.LOG.write_text(f'{before} could not speak: old\n{now} could not speak: SECRET\n{now} woke up\n', encoding='utf-8')
        good, words = checkup.lately()
        self.assertIsNone(good)
        self.assertIn('1 small problem ', words)
        self.assertNotIn('SECRET', words)


class SmallSettings(unittest.TestCase):
    def setUp(self):
        clean(self, state.CONFIG, state.LAST_GOOD)

    def test_what_is_not_possible_changes_nothing(self):
        before = state.load_config()
        with mock.patch('friday.outside.sarvam.has_key', return_value=False):
            for work, detail, words in ((cli.set_voice, 'nobody', 'Choose one of'), (cli.set_voice, 'kavitha', 'This voice needs a Sarvam key'), (cli.language, 'klingon', 'Not available'), (cli.silence, 99, 'Choose between'),
                                        (cli.follow_up, 0, 'Choose between'), (cli.quiet, '22:00-22:00', 'Say it like this'), (cli.quiet, '25:00-07:00', 'Say it like this')):
                self.assertIn('GAVE UP: ' + words, told(work, detail), detail)
        self.assertEqual(state.load_config(), before)

    def test_what_is_possible(self):
        for _ in range(20):
            told(cli.speed, 'faster')
        self.assertEqual(state.load_config()['speed'], settings.LIMITS['speed'][1])
        told(cli.speed, 'normal')
        told(cli.quiet, '22:00-07:00')
        told(cli.language, 'Hindi')
        config = state.load_config()
        self.assertEqual((config['speed'], config['quiet'], config['quiet_from'], config['quiet_until'], config['language']), (0, True, '22:00', '07:00', 'hindi'))

    def test_a_download_that_fails_switches_nothing_on(self):
        for problem in (ValueError('no room'), None):
            with mock.patch('friday.outside.stt.ready', return_value=False), mock.patch('friday.outside.stt.download', side_effect=problem), mock.patch.object(claude_settings, 'follow_voice') as changed:
                self.assertIn('GAVE UP', told(choices.private, True))
            changed.assert_not_called()
            self.assertFalse(state.load_config()['private'])


class WhoseWindow(unittest.TestCase):
    """Keys go only where Claude Code runs. The numbers are made-up processes: number: (started by, name)."""
    FOUND = {1: (0, 'explorer.exe'), 10: (1, 'terminal.exe'), 11: (10, 'cmd.exe'), 12: (11, 'claude.exe'), 13: (12, 'python.exe'), 20: (1, 'notepad.exe'), 30: (1, 'claude.exe'), 31: (30, 'claude.exe'), 40: (41, 'claude.exe'), 41: (40, 'claude.exe')}

    def setUp(self):
        for patch in (mock.patch.object(window, 'processes', return_value=self.FOUND), mock.patch.object(window, '_process_of', side_effect=lambda handle: handle)):
            patch.start()
            self.addCleanup(patch.stop)

    def test_only_a_window_with_claude_code_in_it(self):
        self.assertEqual([number for number in (*self.FOUND, 99) if window.hosts_claude(number, self.FOUND)], [10, 11])   # not the desktop app, not Explorer, and no endless circle

    def test_which_question_belongs_to_which_window(self):
        self.assertTrue(window.holds(10, 12))
        self.assertFalse(window.holds(20, 12))
        for unknown in (0, None, 77):
            self.assertTrue(window.holds(20, unknown), 'not known, so no key may be pressed')
        self.assertFalse(window.holds(20, 40))

    def test_whose_recording_and_whose_hook(self):
        self.assertTrue(window.belongs_to(10, 13))
        self.assertFalse(window.belongs_to(20, 13))
        self.assertFalse(window.belongs_to(None, 13))
        self.assertEqual([window.claude_above(number) for number in (13, 20, 99)], [12, 0, 0])

    def test_another_window_that_stays_in_front_gets_no_keys(self):
        with mock.patch.object(window, 'user32') as screen, mock.patch.object(window.time, 'sleep'), mock.patch.object(window, 'claude_windows', return_value=[10, 11]):
            screen.GetForegroundWindow.return_value = 20
            self.assertIsNone(window.go_to_claude())
            screen.GetForegroundWindow.return_value = 11
            self.assertEqual(window.go_to_claude(11), 11)
            self.assertIsNone(window.go_to_claude(20))   # this one has no Claude Code any more; the other did not come
        with mock.patch.object(window, 'claude_windows', return_value=[]):
            self.assertIsNone(window.go_to_claude(10))


if __name__ == '__main__':
    unittest.main()
