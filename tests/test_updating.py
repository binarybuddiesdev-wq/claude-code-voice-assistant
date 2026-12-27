"""Newer versions: only the original is taken, nothing is changed before all of it is here, and the old one comes back when something goes wrong. The files that are exchanged are small ones in folders of their own; nothing goes online.
A real one, with a real Python and real libraries, is tried by tools/try_update.py."""
import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from cryptography.hazmat.primitives import serialization
from test_commands import clean, told


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from friday.logic import history, updating, upkeep  # noqa: E402
from friday.logic.channel import Refused  # noqa: E402
from friday.outside import claude_settings, programs, fetch, state, swap  # noqa: E402
from friday.ui import app, cli  # noqa: E402
from friday.rules import settings  # noqa: E402
from friday.rules import versions  # noqa: E402
import installer  # noqa: E402  both are in the folder tools
import release  # noqa: E402

SECRET, PUBLIC = release.new_key('made up')
KEY = serialization.load_pem_private_key(SECRET, b'made up')
FILES = {'friday/outside/state.py': b"VERSION = '9.1 beta'\n", 'friday/run.py': b'new', 'friday/outside/swap.py': b'new', 'friday/logic/updating.py': b'new', 'friday/update.pub': PUBLIC.encode(), 'requirements.txt': b'one==1\n', 'models/a.onnx': b'model',
         'CHANGELOG.md': b'# Changes\n\n## After it\n\n- **Not this.** x\n\n## 9.1 beta, today: words\n\n- **Quicker.** More words.\n- **Safer:** words\n- no\n\n## 9.0 beta, before\n\n- **Old.** x\n'}


def offer(sign=KEY.sign, **more):
    return release.build({**FILES, **more}, sign)


class Folder(unittest.TestCase):
    """A program of a few files, in a folder of its own, and what GitHub has."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve()
        clean(self, updating.FOUND, state.ON_AFTER, state.PAUSED, state.CLOSE)
        self.online = offer()
        for where, name, value in ((state, 'ROOT', self.root), (updating, 'KEY', self.root / 'friday' / 'update.pub'), (updating, 'WORK', self.root / '.update'),
                                   (fetch, 'small', lambda place, _: self.found(place)), (fetch, 'load', self.load)):
            patch = mock.patch.object(where, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.write({'friday/outside/state.py': b'old', 'friday/run.py': b'old', 'friday/left.py': b'old', 'friday/update.pub': PUBLIC.encode(), 'requirements.txt': b'one==1\r\n', 'models/a.onnx': b'model', 'mine.txt': b'mine', '.env': b'mine'})
        self.before = self.all()

    def found(self, place):
        name = place.removeprefix(updating.PLACE)
        if name not in self.online:
            raise FileNotFoundError(name)
        return self.online[name]

    def load(self, place, archive, report, most):
        archive.write_bytes(self.found(place))
        return True

    def write(self, files):
        for name, content in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_bytes(content)

    def all(self):
        return {file.relative_to(self.root).as_posix(): file.read_bytes() for file in self.root.rglob('*') if file.is_file() and '.update' not in file.parts}

    def refused(self, words, work=updating.update):
        with self.assertRaisesRegex(updating.Wrong, words), contextlib.redirect_stdout(io.StringIO()):
            work()
        self.assertEqual(self.all(), self.before)

    def job(self, answers=lambda *part: '9.1 beta'):
        """The job as updating.py leaves it, with a stand-in for the parts of the assistant that are started."""
        job = updating.prepare(updating.newest(), report=lambda _: None)
        (self.root / '.update' / 'job.json').write_text(json.dumps({**job, 'window': False}), encoding='utf-8')
        one, self.started = swap.Job(self.root / '.update' / 'job.json'), []
        one.run = lambda *part, **_: self.started.append(' '.join(part)) or answers(*part)
        return one


class OnlyTheOriginal(unittest.TestCase):
    setUp, found, load, write, all, refused = Folder.setUp, Folder.found, Folder.load, Folder.write, Folder.all, Folder.refused

    def test_versions_are_compared_by_their_numbers(self):
        rising = ['0.9 beta', '0.9.1 beta', '0.9.10 beta', '0.10 beta', '1.0 beta', '1.0', '1.0.1']
        self.assertEqual(sorted(rising, key=versions.number), rising)
        for wrong in ('', '1', '1.0 gamma', '1.0\n', '٣.0', '1.0 beta beta', '1.1111', None, 1.0, ['1.0'], '../1.0'):
            self.assertFalse(versions.number(wrong), wrong)
            self.assertFalse(updating.is_newer(wrong), wrong)

    def test_a_list_that_is_not_signed_by_the_makers_is_refused(self):
        stranger = serialization.load_pem_private_key(release.new_key('x')[0], b'x')
        for online in (offer(stranger.sign), {**self.online, 'update.json': self.online['update.json'].replace(b'Quicker', b'Quacker')}, {**self.online, 'update.json.sig': b''}, {**self.online, 'update.json.sig': b'\xff'},
                       offer(lambda text: KEY.sign(text.removeprefix(updating.SIGNED)))):   # the last: signed as something else
            self.online = online
            self.refused('not signed')
        (self.root / 'friday' / 'update.pub').write_bytes(b'')
        self.before = self.all()
        self.refused('not signed')
        (self.root / 'friday' / 'update.pub').unlink()
        self.before = self.all()
        self.refused('not set up')

    def test_an_older_or_equal_version_is_never_taken(self):
        for version in ('0.1', state.VERSION):
            self.online = offer(**{'friday/outside/state.py': f"VERSION = '{version}'\n".encode(), 'CHANGELOG.md': f'## {version}, x\n'.encode()})
            self.assertIn('newest version', told(updating.update))
            self.assertEqual(self.all(), self.before)
            self.assertNotIn('news', updating.known())

    def test_a_download_that_is_not_the_original_is_refused(self):
        good = self.online
        self.online = {**good, 'program.zip': good['program.zip'][:-1] + b'x'}
        self.refused('not the original')
        self.online = {name: content for name, content in good.items() if name != 'program.zip'}
        self.refused('could not be prepared')

    def test_a_place_outside_of_the_program_is_refused(self):
        for name in ('../x', '/x', 'C:/x', 'C:x', 'a\\b', 'friday/../../x', 'x.', 'x ', 'friday/con', 'NUL.txt', 'a//b', '', 'venv/x', 'VENV/x', 'python/x', 'Python/x', '.git/config', '.update/swap.py', '.claude/settings.json', '.claude/settings.local.json', 'x:y', 'x\n', 'é'):
            self.assertFalse(versions.inside(name), name)
        for name in subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, encoding='utf-8').stdout.splitlines():   # noqa: S607  git has no fixed place
            self.assertTrue(versions.inside(name), name)
        self.online = offer(**{'../x': b'x'})
        self.refused('do not understand')

    def test_a_signed_list_that_makes_no_sense_is_refused(self):
        good = json.loads(self.online['update.json'])
        for change in ({'version': 'x'}, {'files': {}}, {'files': []}, {'news': [1]}, {'news': None}, {'python': '3'}, {'archives': {}}, {'archives': {'program': 1, 'models': 2}}, {'files': {**good['files'], 'Friday/run.py': '0' * 64}},
                       {'files': {**good['files'], 'x': 'y'}}):
            text = json.dumps({**good, **change}).encode()
            self.online = {**self.online, 'update.json': text, 'update.json.sig': release.base64.b64encode(KEY.sign(updating.SIGNED + text))}
            self.refused('do not understand')

    def test_what_it_says_when_there_is_nothing_to_get(self):
        self.online = {}
        self.refused('no finished version')
        with mock.patch.object(fetch, 'small', side_effect=OSError):
            self.refused('could not reach')
        (self.root / '.git').mkdir()
        self.refused('made with Git')
        self.assertFalse(updating.possible())


class TheExchange(unittest.TestCase):
    setUp, found, load, write, all, job = Folder.setUp, Folder.found, Folder.load, Folder.write, Folder.all, Folder.job

    def test_the_new_version_comes_and_what_is_yours_stays(self):
        one = self.job()
        self.assertEqual(self.all(), self.before)   # nothing is changed until all of it is here
        one.finish(one.exchange())
        self.assertEqual(self.all(), {**FILES, 'requirements.txt': FILES['requirements.txt'], 'mine.txt': b'mine', '.env': b'mine'})
        self.assertEqual(self.started, ['updating try', 'shim'])   # it was off, so it stays off
        self.assertEqual((updating.known()['result'], updating.known()['version']), ('updated', '9.1 beta'))
        self.assertFalse((self.root / '.update' / 'old').exists() or one.mark.exists())
        self.assertEqual((state.HOME / 'before-update' / '9.1 beta' / 'friday' / 'left.py').read_bytes(), b'old')   # it could have been yours

    def test_the_old_one_comes_back_when_the_new_one_does_not_start(self):
        for answer in (None, '', '9.0 beta'):
            one = self.job(lambda *part, answer=answer: answer)
            one.finish(one.exchange())
            self.assertEqual(self.all(), self.before)
            self.assertEqual(updating.known()['result'], 'failed')

    def test_it_comes_back_from_every_step(self):
        """A file in use, or a computer that stops: after each number of files that were moved."""
        moves = 0
        while True:
            one, left, real = self.job(), [moves], swap.move

            def move(source, target, left=left, real=real):
                if not left[0]:
                    raise PermissionError
                left[0] -= 1
                real(source, target)
            with mock.patch.object(swap, 'move', move):
                try:
                    one.forward()
                    break
                except PermissionError:
                    self.assertTrue(one.mark.exists())
            one.back()
            one.back()
            self.assertEqual(self.all(), self.before, moves)
            moves += 1
        self.assertGreater(moves, 6)

    def test_no_file_that_both_versions_have_is_ever_missing(self):
        """run.py puts an exchange right that was cut off, so it has to be there at each moment."""
        one, real, missing = self.job(), swap.move, []

        def move(source, target):
            real(source, target)
            missing.extend(name for name in one.changed if not (self.root / name).exists())
        with mock.patch.object(swap, 'move', move):
            one.forward()
            one.back()
        self.assertEqual(missing, [])
        self.assertEqual(self.all(), self.before)

    def test_other_libraries_come_and_go_with_it(self):
        self.write({'venv/old': b'old'})
        self.before = self.all()
        one = self.job()
        (self.root / '.update' / 'venv').mkdir()
        (self.root / '.update' / 'venv' / 'new').write_bytes(b'new')
        one.forward()
        self.assertIn('venv/new', self.all())
        one.back()
        self.assertEqual(self.all(), self.before)

    def test_it_is_on_again_only_when_it_was_on_and_nobody_turned_it_off(self):
        state.write_atomic(state.ON_AFTER, '')
        one = self.job()
        one.finish(one.exchange())
        self.assertIn('command on', self.started)
        self.assertFalse(state.ON_AFTER.exists())

        state.write_atomic(state.ON_AFTER, '')
        told(upkeep.off)   # in the seconds in which the files are exchanged
        one = self.job()
        one.finish(one.exchange())
        self.assertNotIn('command on', self.started)

        state.write_atomic(state.ON_AFTER, '')
        state.write_atomic(state.PAUSED, '')
        one = self.job()
        one.finish(one.exchange())
        self.assertNotIn('command on', self.started)

    def test_a_new_one_that_does_not_listen_is_taken_back_and_the_old_one_turned_on(self):
        state.write_atomic(state.ON_AFTER, '')
        listens = iter([None, 'on'])
        one = self.job(lambda *part: next(listens) if part == ('command', 'on') else '9.1 beta')
        one.finish(one.exchange())
        self.assertEqual(self.all(), self.before)
        self.assertEqual(self.started, ['updating try', 'shim', 'command on', 'command on'])

    def test_turned_off_or_paused_while_the_new_one_begins_to_listen_it_stays_off(self):
        """In each way you have, whether the new one would have listened or not."""
        ways = {'off': upkeep.off, 'pause': state.pause, 'app': app.App().asked.pause, 'voice': state.end_listener}
        for way, work in ways.items():
            for listens in ('on', None):
                with self.subTest(way, listens=listens):
                    self.write(self.before)
                    clean(self, state.PAUSED, state.WANTED, state.STOP)
                    state.write_atomic(state.ON_AFTER, '')

                    def answers(*part, work=work, listens=listens):
                        if part != ('command', 'on'):
                            return '9.1 beta'
                        told(work)
                        return listens
                    one = self.job(answers)
                    one.finish(one.exchange())
                    self.assertEqual(self.started, ['updating try', 'shim', 'command on', 'command off'])
                    self.assertFalse(state.ON_AFTER.exists())

    def test_off_and_pause_hold_while_the_files_are_mixed(self):
        """The real run.py: it cannot start the command then, but what you want counts."""
        self.write({'friday/run.py': (ROOT / 'friday' / 'run.py').read_bytes(), '.update/swapping': b'', '.update/swap.py': b'', '.update/job.json': b''})
        for word, stays in (('off', False), ('pause', False), ('status', True)):
            state.write_atomic(state.ON_AFTER, '')
            done = subprocess.run([sys.executable, '-I', str(self.root / 'friday' / 'run.py'), 'command', word], capture_output=True, encoding='utf-8', timeout=30)
            self.assertEqual(state.ON_AFTER.exists(), stays, word)
            self.assertEqual('stays off' in done.stdout + done.stderr, not stays)

    def test_it_waits_for_what_runs_and_gives_up_without_a_change(self):
        self.job()
        with state.hold_lock(state.APP_LOCK), mock.patch.object(swap.patiently, '__kwdefaults__', {'seconds': 0}), mock.patch.object(swap.Job, 'run'):
            swap.main(self.root / '.update' / 'job.json', 'forward')
        self.assertEqual(self.all(), self.before)
        self.assertIn('still running', state.LOG.read_text(encoding='utf-8').splitlines()[-1])

    def test_an_exchange_that_was_cut_off_is_put_right_by_the_next_start(self):
        """The real run.py starts the real swap.py, as after a power cut."""
        run, program = (ROOT / 'friday' / 'run.py').read_bytes(), (ROOT / 'friday' / 'outside' / 'swap.py').read_bytes()
        self.write({'friday/run.py': run})
        self.before = self.all()
        self.online = offer(**{'friday/run.py': run})
        one = self.job()
        (self.root / '.update' / 'swap.py').write_bytes(program)
        one.forward()
        one.mark.write_text('')   # it never came to its end
        state.write_atomic(state.ON_AFTER, '')
        done = subprocess.run([sys.executable, '-I', str(self.root / 'friday' / 'run.py'), 'command', 'on'], capture_output=True, encoding='utf-8', timeout=30)
        self.assertIn('being finished', done.stderr)
        until = time.monotonic() + 20
        while time.monotonic() < until and updating.known().get('result') != 'failed':
            time.sleep(0.1)
        self.assertEqual(self.all(), self.before)
        self.assertFalse(state.ON_AFTER.exists())   # the power was gone for who knows how long: it stays off

    def test_only_what_is_different_is_fetched(self):
        with mock.patch.object(updating, '_get', side_effect=updating._get) as get:
            self.job()
            self.assertEqual([call.args[0] for call in get.call_args_list], ['program'])
            self.online = offer(**{'models/a.onnx': b'another'})
            self.job()
            self.assertEqual([call.args[0] for call in get.call_args_list[1:]], ['program', 'models'])

    def test_newer_libraries_are_checked_by_their_fingerprints_and_a_failure_changes_nothing(self):
        self.online = offer(**{'requirements.txt': b'two==2\n'})
        with mock.patch.object(programs.subprocess, 'run', return_value=mock.Mock(returncode=0)) as run:
            self.job()
        venv, pip = (call.args[0] for call in run.call_args_list)
        self.assertEqual(Path(venv[0]).parent, Path(sys._base_executable).parent)
        self.assertIn('--require-hashes', pip)
        with mock.patch.object(programs.subprocess, 'run', return_value=mock.Mock(returncode=1)), self.assertRaisesRegex(updating.Wrong, 'libraries'):
            self.job()
        self.assertEqual(self.all(), self.before)

    def test_an_older_python_and_a_full_disk_are_said_before_anything_is_fetched(self):
        with mock.patch.object(updating, '_get') as get, mock.patch.object(release, 'OLDEST_PYTHON', (3, 99)):
            self.online = offer()
            with self.assertRaisesRegex(updating.Wrong, r'needs Python 3\.99'):
                self.job()
            get.assert_not_called()
        with mock.patch.object(updating.shutil, 'disk_usage', return_value=mock.Mock(free=1000)), mock.patch.object(release, 'OLDEST_PYTHON', (3, 12)):
            self.online = offer()
            with self.assertRaisesRegex(updating.Wrong, 'too little room'):
                self.job()


class TheLastStep(unittest.TestCase):
    setUp, found, load, write, all, refused = Folder.setUp, Folder.found, Folder.load, Folder.write, Folder.all, Folder.refused

    def begun(self, **more):
        self.write({'friday/outside/swap.py': b'swap'})
        with mock.patch.object(programs.subprocess, 'Popen') as begins, mock.patch('friday.logic.upkeep.off', **more) as off:
            said = told(updating.update, True)
        return begins, off, said

    def test_it_is_handed_over_only_when_it_has_stopped(self):
        begins, off, said = self.begun()
        off.assert_called_once()
        self.assertIn('9.1 beta', said)
        self.assertEqual(begins.call_args.args[0][-1], 'forward')
        self.assertEqual(Path(begins.call_args.args[0][0]).parent, Path(sys._base_executable).parent)   # not one inside of venv
        self.assertTrue(state.CLOSE.exists())
        self.assertTrue(json.loads((self.root / '.update' / 'job.json').read_text(encoding='utf-8'))['window'])
        self.assertFalse(state.ON_AFTER.exists())
        state.CLOSE.unlink()
        begins, _, said = self.begun(side_effect=Refused('has not stopped'))
        begins.assert_not_called()
        self.assertFalse(state.CLOSE.exists())

    def test_it_remembers_that_it_was_on_but_not_when_it_was_paused(self):
        with mock.patch.object(state, 'is_running', return_value=True):
            self.begun()
            self.assertTrue(state.ON_AFTER.exists())
            state.ON_AFTER.unlink()
            state.write_atomic(state.PAUSED, '')
            self.begun()
            self.assertFalse(state.ON_AFTER.exists())

    def test_turned_off_while_the_update_itself_turns_it_off(self):
        with mock.patch.object(state, 'is_running', return_value=True):
            self.begun(side_effect=lambda **_: state.ON_AFTER.unlink())   # as every way of turning off does
            self.assertFalse(state.ON_AFTER.exists())
            self.begun(side_effect=Refused('has not stopped'))
            self.assertFalse(state.ON_AFTER.exists())

    def test_a_download_that_cannot_go_on_is_said_in_words(self):
        """Another try would not help. The command showed a page of Python for it."""
        for problem in ('The makers no longer have it.', 'Is the disk full?'):
            with mock.patch.object(updating, 'prepare', side_effect=fetch.Stopped(problem)):
                self.refused(re.escape(problem) + ' Nothing was changed')

    def test_two_at_once_are_not_possible(self):
        with state.hold_lock(updating.LOCK):
            self.refused('going on already')


class LookingForOne(unittest.TestCase):
    setUp, found, load, write, all = Folder.setUp, Folder.found, Folder.load, Folder.write, Folder.all

    def test_the_app_shows_what_was_found(self):
        self.assertEqual(updating.known(), {'possible': True, 'git': False})
        one = app.App()
        self.assertEqual(one.asked.look_for_update(), 'Version 9.1 beta is ready.')
        self.assertEqual(updating.known()['news'], ['Quicker', 'Safer'])
        self.assertIn('- Quicker', told(cli.update, True, False))
        self.online = {}
        self.assertIn('no finished version', one.asked.look_for_update())
        self.assertIn('GAVE UP: There is no finished', told(cli.update, False, False))
        with mock.patch.object(one, '_run', return_value=None) as run:
            one.asked.update()
        run.assert_called_once_with('update', '--window')

    def test_a_damaged_note_is_no_news(self):
        for text in ('', '[]', '{"version": "9.1"}', '{"version": "9.1", "news": 1, "size": 2}', '{"version": "9.1", "news": [], "size": "2"}', '{"result": "updated", "version": "<b>"}', '{"result": "x", "version": "9.1"}'):
            updating.FOUND.write_text(text, encoding='utf-8')
            self.assertEqual(updating.known(), {'possible': True, 'git': False}, text)

    def test_nobody_is_asked_without_your_yes_and_then_once_a_day(self):
        self.assertFalse(settings.DEFAULTS['update_check'])
        yes = {'update_check': True}
        self.assertFalse(updating.due({'update_check': False}))
        self.assertTrue(updating.due(yes))
        updating.put_off()
        self.assertFalse(updating.due(yes))
        for at, now in ((time.time() - updating.DAY - 1, True), (time.time() + 9999, True), ('x', True), (time.time() - 60, False)):
            updating.FOUND.write_text(json.dumps({'at': at}), encoding='utf-8')
            self.assertEqual(updating.due(yes), now, at)
        updating.FOUND.unlink()
        (self.root / '.git').mkdir()
        self.assertFalse(updating.due(yes))

    def test_a_look_that_fails_waits_until_tomorrow_and_shows_nothing(self):
        self.online = {}
        app.App().look_for_update()
        self.assertFalse(updating.due({'update_check': True}))
        self.assertIn('could not look for a newer version', state.LOG.read_text(encoding='utf-8').splitlines()[-1])

    def test_the_window_closes_for_an_update(self):
        one, window = app.App(), mock.Mock()
        one.windows, one.looks, one.looked = {'window': window}, {}, time.monotonic()
        state.write_atomic(state.CLOSE, '')
        with mock.patch.object(one, '_live', return_value=['off', 0, []]), mock.patch.object(one, 'step_aside'), mock.patch.object(one, 'follow_settings'):
            one.look()
        window.destroy.assert_called_once()
        self.assertFalse(state.CLOSE.exists())

    def test_the_history_page_says_it(self):
        clean(self, state.LOG)
        state.log('updated to 9.1 beta')
        state.log('the update to 9.2 beta did not work: x')
        state.log('the update to 9.3 was interrupted; x')
        self.assertEqual([line[4] for line in history.shown()], ['Version 9.3 could not be put in. The one from before is here again.', 'Version 9.2 beta could not be put in. The one from before is here again.', 'You have version 9.1 beta now.'])


class Fetching(unittest.TestCase):
    def test_every_part_of_this_version_answers_the_try(self):
        self.assertEqual(told(updating.try_out).strip(), state.VERSION)

    def test_more_than_was_said_is_not_taken(self):
        with tempfile.TemporaryDirectory() as folder:
            answer = mock.MagicMock(status=200, headers={'Content-Length': '20'})
            answer.__enter__.return_value = answer
            answer.read.side_effect = [b'x' * 10, b'x' * 10, b'']
            with mock.patch('urllib.request.urlopen', return_value=answer), self.assertRaisesRegex(ValueError, 'larger'):
                fetch.load('https://x.y', Path(folder, 'a'), print, most=15)
            answer.read.side_effect = lambda most: b'x' * most
            with mock.patch('urllib.request.urlopen', return_value=answer), self.assertRaises(OSError):
                fetch.small('https://x.y', 10)


class MakingAVersion(unittest.TestCase):
    def setUp(self):
        self.place = Path(tempfile.mkdtemp()).resolve()
        for where, name, value in ((release, 'SECRET', self.place / 'secret' / 'key.pem'), (release, 'ROOT', self.place), (updating, 'KEY', self.place / 'update.pub')):
            patch = mock.patch.object(where, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_a_key_is_made_once_and_only_with_a_real_password(self):
        self.assertIn('GAVE UP', told(release.make_key, lambda _: 'short'))
        answers = iter(['a long password', 'another password'])
        self.assertIn('GAVE UP', told(release.make_key, lambda _: next(answers)))
        self.assertFalse(release.SECRET.exists())
        self.assertIn('Made.', told(release.make_key, lambda _: 'a long password'))
        secret = release.SECRET.read_bytes()
        self.assertIn(b'ENCRYPTED', secret)
        self.assertIn('GAVE UP: There is a key already', told(release.make_key, lambda _: 'a long password'))
        self.assertEqual(release.SECRET.read_bytes(), secret)

    def test_what_is_made_is_what_the_assistant_takes(self):
        self.assertIn('Made.', told(release.make_key, lambda _: 'a long password'))
        files = {**FILES, 'friday/update.pub': updating.KEY.read_bytes()}
        git = lambda *words, **_: '' if words[0] == 'status' else 'abc'
        with mock.patch.object(release, 'git', git), mock.patch.object(release, 'files_of', return_value=files):
            self.assertIn('GAVE UP: That is not the password', told(release.make, lambda _: 'wrong'))
            said = told(release.make, lambda _: 'a long password')
        self.assertIn('v9.1-beta', said)
        made = {file.name: file.read_bytes() for file in (self.place / 'releases' / 'v9.1-beta').iterdir()}
        self.assertEqual(set(made), {'update.json', 'update.json.sig', 'program.zip', 'models.zip'})
        self.assertEqual(updating.opened(made['update.json'], made['update.json.sig'])['news'], ['Quicker', 'Safer'])

    def test_only_what_is_committed_goes_out(self):
        with mock.patch.object(release, 'git', return_value=' M x'):
            self.assertIn('GAVE UP: Something is not committed', told(release.make, lambda _: 'x'))
        self.assertIn('GAVE UP', told(lambda: release.news('## 1.0, x\n', '2.0')))



class TheSetupFile(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def test_only_the_original_python_goes_in(self):
        other = self.folder / 'python.zip'
        other.write_bytes(b'something else')
        with self.assertRaises(SystemExit) as refused:
            installer.small_python(other, self.folder / 'python')
        self.assertIn('not the original', str(refused.exception))
        self.assertFalse((self.folder / 'python').exists())

    def test_nothing_in_it_says_who_built_it(self):
        (self.folder / 'good.py').write_text('nothing', encoding='utf-8')
        self.assertEqual(installer.names_this_computer(self.folder), [])
        (self.folder / 'bad.pyc').write_bytes(b'x' + str(Path.home()).encode('utf-16-le'))
        (self.folder / 'worse.cfg').write_text(f'home = {self.folder.as_posix()}', encoding='utf-8')
        (self.folder / 'worst.json').write_text(json.dumps(str(Path.home() / 'x')).upper(), encoding='utf-8')
        self.assertEqual(sorted(installer.names_this_computer(self.folder)), ['bad.pyc', 'worse.cfg', 'worst.json'])

    def test_it_is_for_one_user_and_ends_no_terminal(self):
        text = (ROOT / 'tools' / 'setup' / 'assistant.iss').read_text(encoding='utf-8')
        for line in ('PrivilegesRequired=lowest', 'CloseApplications=no', r'DefaultDirName={localappdata}\Programs\friday-voice'):
            self.assertIn(f'\n{line}\n', text)
        self.assertNotIn('taskkill', text.lower())
        self.assertIn("if Runs(Place + '\\venv\\Scripts')", text, 'that a folder can be moved does not show that nothing in it runs')
        self.assertNotRegex(text, r'Type: .*(USERPROFILE|\.friday-voice)', 'what is yours stays')


class AnotherCopy(unittest.TestCase):
    def test_a_copy_that_claude_code_does_not_use_takes_nothing_out(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        theirs = folder / 'friday' / 'hook.py'
        theirs.parent.mkdir()
        theirs.write_text('', encoding='utf-8')
        entry = {'hooks': {'Stop': [{'hooks': [{'type': 'command', 'command': 'python.exe', 'args': ['-I', str(theirs), 'stop']}]}]}}
        with mock.patch.object(upkeep.claude_settings, 'read', return_value=entry), mock.patch.object(upkeep.claude_settings, 'uninstall') as out, mock.patch.object(upkeep, 'off') as off, mock.patch.object(upkeep.shim, 'remove') as command:
            with self.assertRaises(Refused):
                upkeep.uninstall()
            for untouched in (out, off, command):
                untouched.assert_not_called()
        self.assertIsNone(claude_settings.other_copy(claude_settings.with_friday(entry, 'python.exe')), 'this one is used')
        self.assertIsNone(claude_settings.other_copy({}))
        theirs.unlink()
        self.assertIsNone(claude_settings.other_copy(entry), 'it is gone, so there is nothing to spare')


if __name__ == '__main__':
    unittest.main()
