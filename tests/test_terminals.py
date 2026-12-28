"""The terminals of the app: what is decided about them, what a keeper remembers, and real ones in a copy of the data folder. Nothing here opens a window."""
import _winapi
import base64
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_friday  # noqa: F401  it sets the temporary folder before the assistant's code is loaded
from friday.logic import choices, terminals
from friday.logic.channel import Refused
from friday.logic.aiming import Aiming
from friday.outside import aim, changes, console, keeper, programs, state, window
from friday.rules import settings, shells


class Rules(unittest.TestCase):
    def test_only_a_folder_on_a_drive_of_this_computer(self):
        for good, kept in (('C:\\projects\\shop', 'C:\\projects\\shop'), ('d:/work/my site/', 'd:\\work\\my site'), ('"C:\\a b"', 'C:\\a b'), ('C:\\', 'C:\\'), ('C:\\తెలుగు', 'C:\\తెలుగు')):
            self.assertEqual(shells.folder(good), kept)
        for bad in ('', 'shop', 'C:shop', '\\\\server\\share', '//server/share', '\\\\?\\C:\\x', '\\\\.\\pipe\\x', 'C:\\x\\..\\..\\y', 'C:\\x:stream', 'C:\\con', 'C:\\a\\NUL.txt', 'C:\\a\nb', 'C:\\a|b', 'C:\\a\u202eb', 'C:\\' + 'x' * 300, 'http://x.com', None, 5):
            self.assertEqual(shells.folder(bad), '', bad)

    def test_no_two_terminals_have_the_same_name(self):
        self.assertEqual(shells.name('shop'), 'shop')
        self.assertEqual(shells.name('shop', ['shop']), 'shop 2')
        self.assertEqual(shells.name('shop', ['shop', 'shop 2']), 'shop 3')
        long = shells.name('x' * 60, ['x' * 24])
        self.assertTrue(len(long) <= 24 and long.endswith(' 2'), long)
        self.assertEqual(shells.name('<b>\u200b\n'), 'b')
        self.assertEqual(shells.name('\u200b'), 'terminal')

    def test_only_pages_of_the_internet_are_opened(self):
        for good in ('http://localhost:5173', 'https://example.com/a?b=c&d=%20#e', 'http://[::1]:80/'):
            self.assertEqual(shells.address(good), good)
        for bad in ('file:///C:/x.exe', 'javascript:alert(1)', 'C:\\x.exe', 'https://', ' https://x.com', 'https://x.com\n', 'https://x.com/"&calc', 'https://x.com/ a', 'ms-settings:', 'HTTPS//x', 'https://x' + 'y' * 3000):
            self.assertEqual(shells.address(bad), '', bad)

    def test_a_dropped_file_stays_a_name(self):
        self.assertEqual(shells.quoted("C:\\it's $(calc)\\a.txt", 'powershell'), "'C:\\it''s $(calc)\\a.txt' ")
        self.assertEqual(shells.quoted('C:\\a\u2019; calc; \u2018', 'powershell'), "'C:\\a\u2019\u2019; calc; \u2018\u2018' ")
        self.assertEqual(shells.quoted("C:\\it's $(calc)", 'bash'), "'C:\\it'\\''s $(calc)' ")
        self.assertEqual(shells.quoted('C:\\a & calc', 'cmd'), '"C:\\a & calc" ')
        for path in ("C:\\it's $(calc)", 'C:\\a & calc'):
            self.assertEqual([shells.quoted(path, f'vs-{one}') for one in ('cmd', 'powershell')], [shells.quoted(path, one) for one in ('cmd', 'powershell')])

    def test_the_shells_of_visual_studio_are_the_usual_ones_with_its_tools(self):
        tools = 'C:\\Program Files\\Microsoft Visual Studio\\2022\\Community\\Common7\\Tools'
        cmd, environment = shells.starts('vs-cmd', 'cmd.exe', 'word', tools)
        only = 'NoDefaultCurrentDirectoryInExePath'
        self.assertEqual((cmd, environment), (['cmd.exe', '/k', 'call', tools + '\\VsDevCmd.bat', '-no_logo', '&', 'set', only + '='], {**shells.starts('cmd', 'cmd.exe', 'word')[1], only: '1'}))
        (*begin, does), environment = shells.starts('vs-powershell', 'powershell.exe', 'word', tools)
        self.assertEqual(environment, {only: '1'})
        self.assertLess(does.index('Enter-VsDevShell'), does.index('Remove-Item Env:' + only))
        *usual, prompt = shells.starts('powershell', 'powershell.exe', 'word')[0]
        self.assertEqual((begin, does.endswith('; ' + prompt)), (usual, True), 'it says in which folder it is, as the usual one does')
        self.assertIn("-VsInstallPath 'C:\\Program Files\\Microsoft Visual Studio\\2022\\Community' -SkipAutomaticLocation", does)
        self.assertEqual([shells.studio_number(name) for name in ('2017', '2022', '18', 'Installer', 'Shared', '', "18'; calc")], [15, 17, 18, 0, 0, 0, 0])

    def test_the_script_of_visual_studio_runs_nothing_of_the_project(self):
        with tempfile.TemporaryDirectory() as tools, tempfile.TemporaryDirectory() as project:
            Path(tools, 'VsDevCmd.bat').write_text('@call reg query HKCU >nul 2>nul\n')   # as the real one does
            for name in ('reg', 'mine'):
                Path(project, name + '.bat').write_text(f'@echo PLANTED-{name}>>ran.txt\n')
            command, environment = shells.starts('vs-cmd', window.system_program('cmd.exe'), 'word', tools)
            subprocess.run(command, input=b'mine\r\nexit\r\n', capture_output=True, cwd=project, env={**{name: value for name, value in os.environ.items() if name.lower() != 'nodefaultcurrentdirectoryinexepath'}, **environment}, timeout=20, check=False)
            self.assertEqual(Path(project, 'ran.txt').read_text().split(), ['PLANTED-mine'], 'only what you typed yourself')

    def test_the_newest_visual_studio_is_found_only_where_its_installer_puts_it(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {'ProgramFiles': str(Path(folder).resolve()), 'ProgramFiles(x86)': '\\\\server\\share'}):
            self.assertEqual(programs.visual_studio(), ('', ''))
            self.assertEqual([one for one, _ in terminals._shells() if one.startswith('vs-')], [], 'the menu shows only what is here')
            for name in ('2022/Community', '18/BuildTools', '18/Community', "18/x'; calc", '19/Empty', 'Shared/Community'):
                tools = Path(folder, 'Microsoft Visual Studio', name, 'Common7', 'Tools')
                tools.mkdir(parents=True)
                for file in ('VsDevCmd.bat', 'Microsoft.VisualStudio.DevShell.dll')[:0 if 'Empty' in name else 2]:
                    (tools / file).touch()
            name, tools = programs.visual_studio()
            self.assertEqual((name, Path(tools).parts[-4:]), ('18', ('18', 'Community', 'Common7', 'Tools')))
            self.assertIn(['vs-cmd', 'Developer Command Prompt for VS 18'], terminals._shells())

    def test_a_shell_that_is_not_there_is_refused_with_a_reason(self):
        with mock.patch.object(programs, 'visual_studio', return_value=('', '')), mock.patch.object(keeper, 'begin') as begun:
            for shell, words in (('vs-cmd', 'Visual Studio is not on this computer'), ('calc', 'not possible')):
                with self.assertRaisesRegex(Refused, words):
                    terminals.Terminals().new('C:\\', '', shell)
        begun.assert_not_called()

    def test_the_signs_of_the_shells_are_the_real_ones(self):
        entry = lambda wide, size, begin: bytes([wide, wide, 0, 0, 1, 0, 32, 0]) + size.to_bytes(4, 'little') + begin.to_bytes(4, 'little')
        ico = b'\0\0\1\0\3\0' + entry(0, 3, 54) + entry(16, 2, 57) + entry(32, 4, 59) + b'BIGxxGOOD'
        self.assertEqual(shells.small_icon(ico), b'\0\0\1\0\1\0' + entry(32, 4, 22) + b'GOOD')
        for bad in (b'', b'\x89PNG', ico[:30], ico[:54], b'\0\0\1\0\xff\xff'):
            self.assertEqual(shells.small_icon(bad), b'')
        with tempfile.TemporaryDirectory() as folder:
            good, large = Path(folder, 'a.png'), Path(folder, 'b.png')
            good.write_bytes(b'picture')
            large.write_bytes(b'x' * (terminals.LARGEST_ICON + 1))
            with mock.patch.object(programs, 'shell_icons', return_value={'powershell': good, 'cmd': large, 'vs-cmd': Path(folder, 'none.png')}), mock.patch.object(changes, 'git', return_value=''):
                self.assertEqual(terminals.Asked().terminal_icons(), {'powershell': 'data:image/png;base64,cGljdHVyZQ=='})

    def test_icons_come_only_from_where_windows_keeps_its_apps(self):
        for folder, found in (('C:\\Program Files\\WindowsApps\\Microsoft.WindowsTerminal_1', 4), ('C:\\Users\\x\\Terminal', 0), ('C:\\Program Files\\WindowsApps\\..\\..\\x', 0), ('\\\\server\\x', 0)):
            with mock.patch.dict(os.environ, {'ProgramFiles': 'C:\\Program Files'}), mock.patch.object(programs.winreg, 'OpenKey', mock.MagicMock()), mock.patch.object(programs.winreg, 'QueryInfoKey', return_value=(1, 0, 0)), \
                    mock.patch.object(programs.winreg, 'EnumKey', return_value='Microsoft.WindowsTerminal_1'), mock.patch.object(programs.winreg, 'QueryValueEx', return_value=(folder, 1)):
                self.assertEqual(len(programs.shell_icons()), found, folder)

    def test_one_tab_can_have_another_shell_than_the_usual_one(self):
        self.addCleanup(state.remove, terminals.LIST)
        with mock.patch.object(keeper, 'begin') as begun:
            for shell in ('cmd', ''):
                terminals.Terminals().new('C:\\', '', shell)
        self.assertEqual([one['shell'] for one in terminals._kept()['terminals']], ['cmd', state.load_config()['terminal_shell']])
        self.assertEqual(begun.call_args_list[0].args[1]['command'][1:], ['/k'])

    def test_what_can_be_behind_a_terminal(self):
        self.assertEqual(shells.ground({'kind': 'app', 'dark': 5}), {'kind': 'app', 'dark': 35})
        self.assertEqual(shells.ground({'kind': 'none', 'dark': 'x'}), {'kind': 'none'})
        self.assertEqual(shells.ground({'kind': 'pic', 'pic': 'sample-1', 'dark': 40.4}), {'kind': 'pic', 'pic': 'sample-1', 'dark': 40})
        for bad in (None, {}, {'kind': 'x'}, {'kind': 'app'}, {'kind': 'app', 'dark': True}, {'kind': 'app', 'dark': 93}, {'kind': 'app', 'dark': float('nan')}, {'kind': 'pic', 'dark': 5, 'pic': '../x'}, {'kind': 'pic', 'dark': 5, 'pic': 'sample-9'}, {'kind': 'pic', 'dark': 5, 'pic': 7}):
            self.assertIsNone(shells.ground(bad), bad)

    def test_a_picture_is_only_a_small_plain_jpeg(self):
        frame = lambda wide, high: b'\xff\xc0\x00\x0b\x08' + high.to_bytes(2) + wide.to_bytes(2) + b'\x01\x01\x11\x00'
        good = b'\xff\xd8\xff\xe0\x00\x04ab' + frame(100, 50) + b'\xff\xda...\xff\xd9'
        self.assertEqual(shells.jpeg(good), (100, 50))
        for bad in (b'', b'GIF89a', good[:-2], good.replace(b'\xff\xe0', b'\xff\xe1'), b'\xff\xd8\xff\xe0\x00\x04ab' + frame(5000, 50) + b'\xff\xd9', b'\xff\xd8\xff\xe0\x00\x00\xff\xd9', b'\xff\xd8\xff\xda' + b'x' * 20 + b'\xff\xd9', b'\xff\xd8\xff\xd9'):
            self.assertIsNone(shells.jpeg(bad))

    def test_which_claude_is_in_a_terminal(self):
        programs = {1: (0, 'explorer.exe'), 5: (1, 'powershell.exe'), 6: (5, 'node.exe'), 7: (6, 'claude.exe'), 8: (7, 'claude.exe'), 9: (1, 'claude.exe'), 20: (21, 'claude.exe'), 21: (20, 'x.exe')}
        self.assertEqual(shells.claude_in(programs, 5), 7)
        self.assertEqual(shells.claude_in(programs, 21 + 100), 0)
        self.assertEqual(shells.claude_in({}, 5), 0)

    def test_whether_something_else_runs_there(self):
        programs = {5: (1, 'powershell.exe'), 7: (1, 'cmd.exe'), 8: (99, 'python.exe')}
        self.assertTrue(shells.alone(programs, 5, [5]))
        self.assertFalse(shells.alone(programs, 5, [5, 8]), 'the one that started it has ended, but it is still there')
        for unknown in (None, [], [7]):
            self.assertFalse(shells.alone(programs, 5, unknown), 'not known means no')
        bash = {5: (1, 'bash.exe'), 6: (5, 'bash.exe'), 7: (6, 'python.exe')}
        self.assertTrue(shells.alone(bash, 5, [5, 6]))
        self.assertFalse(shells.alone(bash, 5, [5, 6, 7]))
        self.assertFalse(shells.alone(bash, 5, [5, 7]), 'a program in the place of the shell')
        self.assertFalse(shells.alone({5: (1, 'cmd.exe'), 6: (5, 'bash.exe')}, 5, [5, 6]))

    def test_claude_code_shows_in_its_title_that_it_works(self):
        for title, works in (('◐ Fix the page', True), ('⠂ Fix', True), ('✳ Fix the page', False), ('Claude Code', False), ('', False), ('PS ◐', False)):
            self.assertEqual(shells.working(title), works, title)


class Differences(unittest.TestCase):
    def test_lines_that_look_like_a_new_file_stay_lines(self):
        diff = 'diff --git a/a b.txt b/a b.txt\nindex 1..2 100644\n--- a/a b.txt\n+++ b/a b.txt\n@@ -1,3 +1,3 @@ x\n one\n--- a/x\n+++ b/x\n three\n\\ No newline at end of file\ndiff --git a/n.txt b/n.txt\nnew file mode 100644\n--- /dev/null\n+++ b/n.txt\n@@ -0,0 +1 @@\n+hi\n'
        first, second = shells.changes(diff)
        self.assertEqual((first['file'], first['new'], first['lines']), ('a b.txt', False, [[' ', 1, 'one'], ['-', 2, '-- a/x'], ['+', 2, '++ b/x'], [' ', 3, 'three']]))
        self.assertEqual((second['file'], second['new'], second['lines']), ('n.txt', True, [['+', 1, 'hi']]))

    def test_very_much_is_cut_and_says_so(self):
        many = shells.new_file('x', 'line\n' * 5000)
        self.assertEqual((len(many['lines']), many['more']), (shells.MOST_LINES, True))
        self.assertEqual(len(shells.changes(''.join(f'diff --git a/{i} b/{i}\n@@ -1 +1 @@\n-a\n+b\n' for i in range(200)))), shells.MOST_FILES)
        self.assertEqual(shells.changes('@@ -1 +1 @@\n-a\n'), [])

    def project(self, **settings_of_git):
        folder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(__import__('shutil').rmtree, folder, ignore_errors=True)
        git = lambda *words: subprocess.run([changes.git(), '-c', 'user.name=x', '-c', 'user.email=x@example.com', *words], cwd=folder, capture_output=True, check=True)
        git('init', '-b', 'main')
        (folder / 'a.txt').write_text('one\ntwo\n')
        (folder / '.gitattributes').write_text('*.txt filter=evil diff=evil\n')
        git('add', '.')
        git('commit', '-m', 'first')
        for name, value in settings_of_git.items():
            git('config', name.replace('_', '.'), value)
        (folder / 'a.txt').write_text('one\n2\n')
        (folder / 'new.txt').write_text('hello')
        return folder, git

    @unittest.skipUnless(changes.git(), 'Git is not here')
    def test_the_settings_of_a_project_start_nothing(self):
        folder, _ = self.project(filter_evil_clean='touch ran-filter; cat', filter_evil_process='touch ran-process', diff_evil_command='touch ran-diff', diff_evil_textconv='touch ran-text', core_fsmonitor='touch ran-monitor', diff_external='touch ran-external')
        found = changes.since_last_commit(str(folder))
        self.assertEqual([(one['file'], one['new'], one['lines']) for one in found], [('a.txt', False, [[' ', 1, 'one'], ['-', 2, 'two'], ['+', 2, '2']]), ('new.txt', True, [['+', 1, 'hello']])])
        self.assertEqual([file.name for file in folder.iterdir() if file.name.startswith('ran')], [])

    @unittest.skipUnless(changes.git(), 'Git is not here')
    def test_a_second_working_folder_and_one_below_work_too(self):
        folder, git = self.project()
        git('worktree', 'add', str(folder / 'wt'), '-b', 'other')
        (folder / 'wt' / 'a.txt').write_text('x\n')
        self.assertEqual([one['file'] for one in changes.since_last_commit(str(folder / 'wt'))], ['a.txt'])
        (folder / 'deep').mkdir()
        self.assertIn('a.txt', [one['file'] for one in changes.since_last_commit(str(folder / 'deep'))])

    def test_a_git_folder_on_another_computer_is_not_looked_at(self):
        folder = Path(tempfile.mkdtemp()).resolve()
        for written in ('gitdir: //server/share/.git', 'gitdir: \\\\server\\share', 'nonsense'):
            (folder / '.git').write_text(written)
            with mock.patch.object(changes.subprocess, 'run') as run, self.assertRaises(changes.NotKnown):
                changes.since_last_commit(str(folder))
            run.assert_not_called()

    @unittest.skipUnless(changes.git(), 'Git is not here')
    def test_nor_one_that_is_named_by_way_of_another(self):
        folder, _ = self.project()
        near = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(__import__('shutil').rmtree, near, ignore_errors=True)
        for store in (folder / '.git' / 'objects', near):
            (store / 'info').mkdir(exist_ok=True)
        (folder / '.git' / 'objects' / 'info' / 'alternates').write_text(near.as_posix() + '\n')
        self.assertEqual(len(changes.since_last_commit(str(folder))), 2)
        for written in ('//server/share', near.as_posix()):   # another computer, and itself for ever
            (near / 'info' / 'alternates').write_text(written + '\n')
            self.refused(folder)

    @unittest.skipUnless(changes.git(), 'Git is not here')
    def test_nor_one_of_a_project_inside(self):
        folder, git = self.project()
        inner = folder / 'deep' / 'inner'
        inner.mkdir(parents=True)
        git('init', str(folder / 'fine'))
        self.assertIn('a.txt', [one['file'] for one in changes.since_last_commit(str(folder))], 'a project inside is no harm by itself')
        for name, written in {'.git': 'gitdir: //server/share/.git', '.GIT': 'gitdir: \\\\server\\share'}.items():
            (inner / name).write_text(written)
            self.refused(folder)
            (inner / name).unlink()
        (folder / 'fine' / '.git' / 'commondir').write_text('//server/share')
        self.refused(folder)

    def refused(self, folder, why=''):
        """Without Git being started, also when a look a moment ago was good."""
        for name in list(changes._last):
            changes._last[name] = 0, None
        with mock.patch.object(changes.subprocess, 'run') as run, self.assertRaisesRegex(changes.NotKnown, why):
            changes.since_last_commit(str(folder))
        run.assert_not_called()

    @unittest.skipUnless(changes.git(), 'Git is not here')
    def test_nor_one_behind_a_junction(self):
        folder, _ = self.project()
        near = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(__import__('shutil').rmtree, near, ignore_errors=True)
        (near / 'inner').mkdir()
        _winapi.CreateJunction(str(near), str(folder / 'way'))
        _winapi.CreateJunction(str(folder), str(near / 'back'))
        self.assertIn('a.txt', [one['file'] for one in changes.since_last_commit(str(folder))], 'a junction, also one in a circle, is no harm by itself')
        (near / 'inner' / '.git').write_text('gitdir: //server/share')
        self.refused(folder)
        (near / 'inner' / '.git').unlink()
        (near / 'x').mkdir()   # for Git `../x` begins at the junction, for a check that resolved it first in here
        (near / 'inner' / '.git').write_text('gitdir: ../x')
        self.refused(folder)
        (near / 'inner' / '.git').unlink()
        (folder / 'direct').mkdir()
        (folder / 'direct' / '.git').write_text('gitdir: ../way/x')
        self.refused(folder)
        (folder / 'direct' / '.git').unlink()
        subprocess.run([changes.git(), 'init', str(near / 'plain')], capture_output=True, check=True)
        changes._last.clear()
        changes.since_last_commit(str(folder))
        _winapi.CreateJunction(str(near / 'inner'), str(folder / '.git' / 'refs' / 'away'))
        self.refused(folder)

    @unittest.skipUnless(changes.git(), 'Git is not here')
    def test_no_step_of_a_path_leads_to_another_computer(self):
        """To make such a link needs rights that a test has not, so Windows' answers about it are stand-ins."""
        folder, _ = self.project()
        looked, is_link = [], os.path.islink
        for way in ('is_file', 'is_dir', 'read_text'):
            real = getattr(Path, way)
            patch = mock.patch.object(Path, way, lambda path, *more, real=real, **others: looked.append(str(path)) or real(path, *more, **others))
            patch.start()
            self.addCleanup(patch.stop)
        for leads in ('\\\\?\\UNC\\server\\share', '\\\\server\\share', '\\\\?\\Volume{1}\\x', '\\\\.\\pipe\\x'):
            with mock.patch.object(changes.os.path, 'islink', side_effect=lambda path: str(path).endswith('\\link') or is_link(path)), mock.patch.object(changes.os, 'readlink', return_value=leads):
                for written in ('gitdir: link', 'gitdir: link/deeper', f'gitdir: {folder.as_posix()}/link/x'):
                    inner = folder / 'inner'
                    inner.mkdir(exist_ok=True)
                    (inner / '.git').write_text(written)
                    self.refused(folder)
        self.assertTrue(looked)
        self.assertEqual([path for path in looked if 'link' in path], [], 'already looking would go there')

    @unittest.skipUnless(changes.git(), 'Git is not here')
    def test_a_path_is_read_as_git_reads_it(self):
        folder, git = self.project()
        real = folder / 'real'
        git('init', str(real))
        inner, store = folder / 'inner', folder / '.git' / 'objects' / 'info' / 'alternates'
        inner.mkdir()
        store.parent.mkdir(exist_ok=True)
        good = (real / '.git').as_posix()
        for name, start, ends in ((inner / '.git', 'gitdir: ', ('\n', '\r\n', '')), (real / '.git' / 'commondir', '', ('\n', '')), (store, '', ('\n', ''))):
            for end in ends:
                name.write_text(start + good + end, encoding='utf-8', newline='')
                changes._last.clear()
                changes.since_last_commit(str(folder))
            for odd in (f'{good}\u00a0', f'{good}\u2003', f' {good}', f'{good}\x85', f'{good}\u2028', f'{good} ', f'"{good}"', f'{good}/' + 'x/' * 600, f'{good}\ufffd', f'{good}\r//server/share', 'C:evil', 'C:', '"//server/share"/../../../x', f'{good}/link/../x', f'{good}/link./x', f'{good}/.. /x', f'{good}:x', '/../x', '/x', '//server/share', '//?/C:/x'):
                name.write_text(start + odd, encoding='utf-8', newline='')
                self.refused(folder)
            name.unlink()
        (inner / '.git').write_bytes(b'gitdir: ' + good.encode() + b'\xff')
        self.refused(folder)

    @unittest.skipUnless(changes.git(), 'Git is not here')
    def test_the_list_of_files_names_only_files_of_the_project(self):
        folder, _ = self.project()
        index, asked, run = folder / '.git' / 'index', [], subprocess.run
        whole = index.read_bytes()
        outside = Path(tempfile.mkdtemp()).resolve() / 'secret.txt'
        outside.write_text('SECRETWORD')
        self.addCleanup(__import__('shutil').rmtree, outside.parent, ignore_errors=True)

        def noted(command, **more):
            asked.append(command)
            return run(command, **more)
        for name in ('//server/share/x', '\\\\server\\share', outside.as_posix(), '../x', 'a/../x', 'a/./x', 'a//x', 'c:x', 'a\\x', '.. /x'):
            written = name.encode()
            entry = whole[12:12 + 40] + whole[52:72] + len(written).to_bytes(2) + written
            data = whole[:8] + (1).to_bytes(4) + entry + bytes(8 - len(entry) % 8)
            index.write_bytes(data + hashlib.sha1(data, usedforsecurity=False).digest())
            changes._last.clear()
            asked.clear()
            with mock.patch.object(changes.subprocess, 'run', noted), self.assertRaises(changes.NotKnown, msg=name):
                changes.since_last_commit(str(folder))
            self.assertEqual([command for command in asked if 'diff' in command or '--others' in command], [], name)
        entry = whole[12:12 + 40] + whole[52:72] + (6).to_bytes(2) + b'a\xff/x.y'[:6]
        data = whole[:8] + (1).to_bytes(4) + entry + bytes(8 - len(entry) % 8)
        index.write_bytes(data + hashlib.sha1(data, usedforsecurity=False).digest())
        changes._last.clear()
        with self.assertRaises(changes.NotKnown, msg='a letter that had to be repaired'):
            changes.since_last_commit(str(folder))
        index.write_bytes(whole)
        changes._last.clear()
        with mock.patch.object(changes, 'LARGEST', 3), self.assertRaises(changes.NotKnown, msg='a list that was cut hides something'):
            changes.since_last_commit(str(folder))
        self.assertEqual(len(changes.since_last_commit(str(folder))), 2)
        self.assertEqual(list(changes._settings().glob('index*')), [], 'no copy is left')

    @unittest.skipUnless(changes.git(), 'Git is not here')
    def test_an_earlier_look_does_not_allow_a_later_one(self):
        folder, _ = self.project()
        first = changes.since_last_commit(str(folder))
        changes._last[folder] = time.monotonic() + 60, first
        with mock.patch.object(changes.subprocess, 'run') as run:
            self.assertEqual(changes.since_last_commit(str(folder)), first)
        run.assert_not_called()
        with mock.patch.object(changes, 'PATIENCE', -1):
            self.refused(folder, 'too many')
        with mock.patch.object(changes, '_nothing_leads_away') as looks, self.assertRaisesRegex(changes.NotKnown, 'too many'):
            changes.since_last_commit(str(folder))
        looks.assert_not_called()

    def test_without_git_it_says_why(self):
        with self.assertRaisesRegex(changes.NotKnown, 'not under Git'):
            changes.since_last_commit(str(Path(tempfile.mkdtemp()).resolve()))
        with mock.patch.object(changes, 'git', return_value=''), self.assertRaisesRegex(changes.NotKnown, 'not on this computer'):
            changes.since_last_commit('C:\\')


class Remembering(unittest.TestCase):
    def test_nothing_is_missing_or_there_twice(self):
        memory, seen, at = keeper.Memory(80, 24), b'', 0
        for number in range(500):
            memory.add(b'line %d\n' % number)
            if number % 7 == 0:
                at, pieces, gone = memory.since(at)
                seen += b''.join(some for *_, some in pieces)
                self.assertFalse(gone)
        at, pieces, _ = memory.since(at)
        self.assertEqual(seen + b''.join(some for *_, some in pieces), b''.join(b'line %d\n' % number for number in range(500)))
        self.assertEqual(memory.since(at), (at, [], False))

    def test_the_sizes_belong_to_what_was_written(self):
        memory = keeper.Memory(80, 24)
        memory.add(b'wide')
        memory.resized(40, 24)
        self.assertEqual(memory.since(0)[1], [[80, 24, b'wide'], [40, 24, b'']])
        memory.resized(40, 24)
        memory.add(b'small')
        self.assertEqual(memory.since(0)[1], [[80, 24, b'wide'], [40, 24, b'small']])
        self.assertEqual(memory.since(6)[1], [[40, 24, b'all']])

    def test_it_forgets_the_oldest_and_keeps_what_was_switched_on(self):
        with mock.patch.object(keeper, 'MOST', 1000), mock.patch.object(keeper, 'SPARE', 100):
            memory = keeper.Memory(80, 24)
            memory.add(b'\x1b[?1049h\x1b[?25l\x1b[?2004h')
            memory.resized(70, 20)
            for _ in range(300):
                memory.add(b'0123456789\n')
            memory.add(b'\x1b[?25h')
            _, pieces, gone = memory.since(0)
            self.assertTrue(gone)
            self.assertLessEqual(len(memory.written), 1100)
            self.assertEqual(pieces[0][:2], [70, 20])
            self.assertTrue(pieces[0][2].startswith(b'\x1b[?1049h\x1b[?25l\x1b[?2004h0123456789\n'), pieces[0][2][:60])

    def test_title_and_folder_also_when_they_come_in_two_parts(self):
        memory = keeper.Memory(80, 24, 'secret')
        for part in (b'x\x1b]0;\xe2\x97', b'\x90 Fix it\x07', b'\x1b]9;9;secret;C:\\sh', b'op\x07$ ', b'\x1b]9;9;C:\\chosen by a file\x07', b'\x1b]9;9;other;C:\\chosen\x07'):
            memory.add(part)
        self.assertEqual((memory.title, memory.place), ('◐ Fix it', 'C:\\shop'))

    def test_only_an_app_that_reads_slows_the_terminal_down(self):
        held = keeper.Keeper(mock.Mock(pid=1), 80, 24)
        held.memory.add(b'x' * (keeper.BEHIND + 10))
        self.assertFalse(held.far_ahead())
        held.reader = 0, time.monotonic() + 1
        self.assertTrue(held.far_ahead())
        held.reader = 0, time.monotonic() - 1
        self.assertFalse(held.far_ahead(), 'the app was closed in the middle')

    def test_it_does_only_the_five_things(self):
        held = keeper.Keeper(mock.Mock(pid=1), 80, 24)
        for asked in ('{"do": "serve"}', '{"do": "__init__"}', '{}'):
            with self.assertRaises(KeyError):
                held.answer(asked)


class ARealTerminal(unittest.TestCase):
    """One cmd.exe in a console of its own, reached through the real pipe."""

    @classmethod
    def setUpClass(cls):
        cls.folder = str(Path(tempfile.mkdtemp()).resolve())
        choices.change('terminal_shell', 'cmd')
        cls.all = terminals.Asked()
        cls.id = cls.all.terminal_new(cls.folder, 'shop')['id']

    @classmethod
    def tearDownClass(cls):
        for one in cls.all.terminals()['list']:
            cls.all.terminal_end(one['id'])

    def until(self, words, at=0, seconds=10):
        seen, end = b'', time.monotonic() + seconds
        while words not in seen and time.monotonic() < end:
            read = self.all.terminal_read(self.id, at, 1)
            at, seen = read['at'], seen + b''.join(base64.b64decode(some) for *_, some in read['pieces'])
        self.assertIn(words, seen)
        return seen, at

    def test_you_type_go_away_and_come_back(self):
        self.all.terminal_type(self.id, 'echo first%OS%\r')
        _, at = self.until(b'firstWindows_NT')
        keeper.leave(self.id)   # the app is closed
        self.all.terminal_type(self.id, 'echo second%OS%\r')
        self.until(b'secondWindows_NT', at)
        seen, _ = self.until(b'secondWindows_NT')
        self.assertIn(b'firstWindows_NT', seen)

    def test_the_list_knows_the_folder_you_went_to(self):
        os.mkdir(os.path.join(self.folder, 'inside'))
        self.all.terminal_type(self.id, 'cd inside\r')
        self.until(b'\\inside>')
        one = next(one for one in self.all.terminals()['list'] if one['id'] == self.id)
        self.assertEqual((one['name'], one['folder'], one['state'], one['busy'], one['asks']), ('shop', self.folder + '\\inside', 'shell', False, False))
        self.all.terminal_type(self.id, 'cd ..\r')

    def test_a_program_is_seen_also_when_the_one_that_started_it_has_ended(self):
        alone = lambda: next(one for one in self.all.terminals()['list'] if one['id'] == self.id)['alone']
        self.until(b'>')
        self.assertTrue(alone())
        self.all.terminal_type(self.id, 'cmd /c start /b ping -n 4 127.0.0.1\r')
        self.until(b'127.0.0.1:')   # its first answer; `cmd /c` is over by then
        shell, inside = (keeper.ask(self.id, 'facts')[what] for what in ('pid', 'inside'))
        self.assertFalse(alone())
        self.assertEqual([pid for pid, (parent, _) in window.processes().items() if pid in inside and parent == shell], [], 'by its parent it would not be found')
        end = time.monotonic() + 10
        while not alone() and time.monotonic() < end:
            time.sleep(0.1)
        self.assertTrue(alone())

    def test_nobody_gets_in_without_the_key(self):
        door = json.loads((keeper.FOLDER / f'{self.id}.door').read_text())
        with self.assertRaises((keeper.AuthenticationError, OSError, EOFError)):
            keeper.connection.Client(door['pipe'], 'AF_PIPE', authkey=b'x' * 32)
        self.assertEqual(keeper.ask(self.id, 'facts')['cols'], keeper.ask(self.id, 'facts')['cols'], 'and it still answers the one who has it')

    def test_nothing_of_the_place_it_was_started_from_gets_in(self):
        with mock.patch.dict(os.environ, {'CLAUDECODE': '1'}):
            made = self.all.terminal_new(self.folder)['id']
        self.addCleanup(self.all.terminal_end, made)
        keeper.ask(made, 'type', text='echo [%CLAUDECODE%] [%FRIDAY_HOME%]\r')
        at, seen, end = 0, b'', time.monotonic() + 10
        while b'[%CLAUDECODE%] [%FRIDAY_HOME%]\r\n' not in seen and time.monotonic() < end:
            read = keeper.ask(made, 'read', at=at, wait=1)
            at, seen = read['at'], seen + b''.join(base64.b64decode(some) for *_, some in read['pieces'])
        self.assertIn(b'[%CLAUDECODE%] [%FRIDAY_HOME%]\r\n', seen, 'cmd shows a name that is not set as it is')

    def test_one_that_ends_leaves_the_list_and_nothing_behind(self):
        made = self.all.terminal_new(self.folder)['id']
        self.all.terminal_type(made, 'exit\r')
        end = time.monotonic() + 10
        while any(one['id'] == made for one in self.all.terminals()['list']) and time.monotonic() < end:
            time.sleep(0.05)
        self.assertNotIn(made, [one['id'] for one in self.all.terminals()['list']])
        self.assertEqual([file.name for file in keeper.FOLDER.glob(f'{made}*')], [])

    def test_an_update_can_put_other_libraries_there_while_one_is_open(self):
        with mock.patch.object(keeper.programs.subprocess, 'Popen') as begun:
            keeper.programs.begin('keeper', 'aaaaaaaaaaaa', lasting=True)
        self.assertEqual(Path(begun.call_args[0][0][0]).parent, Path(sys._base_executable).parent)

    def test_one_that_comes_too_late_does_not_stay_unseen(self):
        with mock.patch.object(keeper, 'STARTS', 0), self.assertRaises(OSError):
            keeper.begin('cccccccccccc', {'command': [window.system_program('cmd.exe')], 'folder': self.folder, 'environment': {}, 'size': [80, 24]})
        came, end = False, time.monotonic() + 6
        while time.monotonic() < end and not (came and not keeper.alive('cccccccccccc')):
            came = came or keeper.alive('cccccccccccc')
            time.sleep(0.02)
            if not came and time.monotonic() > end - 4:   # it saw before it began that nobody waits
                break
        self.assertFalse(keeper.alive('cccccccccccc'))
        self.assertEqual([file.name for file in keeper.FOLDER.glob('cccccccccccc*')], [])

    def test_a_vowel_sign_is_not_lost(self):
        """Claude Code writes a word and then goes on at the place where it ends by its own count. The console inside Windows counted more, so the next word fell into the last one."""
        self.assertTrue(keeper.ask(self.id, 'facts')['whole'], 'the newer console runs here')
        script = Path(self.folder, 'words.py')
        script.write_text("import sys; sys.stdout.reconfigure(encoding='utf-8'); print('\\x1b[2J\\x1b[H\u0c2a\u0c3e\u0c1f\x1b[3G! end-of-it')", encoding='utf-8')
        self.all.terminal_type(self.id, f'"{sys.executable}" words.py\r')
        seen, _ = self.until(b'! end-of-it')
        self.assertIn('\u0c2a\u0c3e\u0c1f', seen.decode('utf-8', 'replace'))

    def test_without_the_newer_console_that_of_windows_is_used(self):
        for name, known in (('conpty.dll', 'x'), ('gone.dll', 'x')):
            with mock.patch.dict(console.FILES, {name: known}, clear=True):
                held = console.Console([window.system_program('cmd.exe'), '/c', 'echo from%OS%'], self.folder, console.fresh_environment())
                self.addCleanup(held.close)
                self.assertFalse(held.whole)
                seen = b''
                while b'fromWindows_NT' not in seen and (some := held.read()):
                    seen += some
                self.assertIn(b'fromWindows_NT', seen)

    def test_it_opens_again_where_you_were_last(self):
        made = self.all.terminal_new(self.folder)['id']
        self.addCleanup(lambda: made in [one['id'] for one in self.all.terminals()['list']] and self.all.terminal_end(made))
        os.makedirs(os.path.join(self.folder, 'last place'), exist_ok=True)
        about = lambda: next(one for one in self.all.terminals()['list'] if one['id'] == made)
        there, end = self.folder + '\\last place', time.monotonic() + 10
        self.all.terminal_type(made, 'cd "last place"\r')
        while about()['folder'] != there and time.monotonic() < end:
            time.sleep(0.05)
        subprocess.run([window.system_program('taskkill.exe'), '/f', '/pid', str(keeper._door(made)['pid'])], capture_output=True, check=True)
        while keeper.alive(made) and time.monotonic() < end:
            time.sleep(0.05)
        self.assertEqual((about()['state'], about()['folder']), ('closed', there))
        self.all.terminal_again(made)
        self.assertEqual(keeper.json.loads((keeper.FOLDER / f'{made}.json').read_text(encoding='utf-8'))['folder'], there)

    def test_shut_down_by_windows_is_not_ended_by_you(self):
        held = console.Console([window.system_program('cmd.exe'), '/k', 'echo from%OS%'], self.folder, console.fresh_environment())
        seen = b''
        while b'fromWindows_NT' not in seen and (some := held.read()):
            seen += some
        held.close()
        self.assertTrue(held.shut_from_outside())
        held = console.Console([window.system_program('cmd.exe'), '/c', 'exit 3'], self.folder, console.fresh_environment())
        held.wait()
        self.assertFalse(held.shut_from_outside())
        held.close()

    def test_it_was_closed_with_the_computer(self):
        made = self.all.terminal_new(self.folder)['id']
        door = keeper._door(made)
        subprocess.run([window.system_program('taskkill.exe'), '/f', '/pid', str(door['pid'])], capture_output=True, check=True)
        end = time.monotonic() + 5
        while keeper.alive(made) and time.monotonic() < end:
            time.sleep(0.05)
        self.all._terminals._change(made, claude=True)
        about = lambda: next(one for one in self.all.terminals()['list'] if one['id'] == made)
        self.assertEqual(about()['state'], 'closed')
        self.assertIn('problem', self.all.terminal_read(made, 0, 0))
        with mock.patch.object(keeper, 'ask', wraps=keeper.ask) as asked:
            self.all.terminal_again(made)
        self.assertEqual([call.kwargs for call in asked.call_args_list if call.args[1] == 'type'], [{'text': 'claude --continue'}], 'written, and you press Enter')
        self.assertEqual(about()['state'], 'shell')
        at, seen, end = 0, b'', time.monotonic() + 10
        while b'claude --continue' not in seen and time.monotonic() < end:
            read = keeper.ask(made, 'read', at=at, wait=1)
            at, seen = read['at'], seen + b''.join(base64.b64decode(some) for *_, some in read['pieces'])
        self.assertIn(b'claude --continue', seen)   # what comes after it depends on where the line ends, which the length of the folder decides
        self.all.terminal_end(made)


def shown(number, page=True, front=True):
    """What the app says is on its page, and whether its window is in front."""
    state.write_atomic(aim.SHOWN, json.dumps({'id': number, 'page': page, 'app': 77}))
    return mock.patch.object(aim.window, 'front_program', return_value=77 if front else 5)


class WhereYourWordsGo(unittest.TestCase):
    """Terminals 'a' and 'b' of the app, and windows with a number."""
    A, B = 'aaaaaaaaaaaa', 'bbbbbbbbbbbb'

    def setUp(self):
        self.addCleanup(state.remove, aim.SHOWN)
        self.claude = {self.A: 41, self.B: 42}
        self.screen = mock.MagicMock()
        self.screen.claude_window.return_value = self.screen.go_to_claude.return_value = None
        for patch in (mock.patch('friday.logic.aiming.window', self.screen), mock.patch.object(aim, 'claude', side_effect=lambda number: self.claude.get(number, 0)), mock.patch.object(aim, 'any_with_claude', side_effect=lambda: next((name for name, pid in self.claude.items() if pid), None))):
            patch.start()
            self.addCleanup(patch.stop)
        self.it = Aiming()
        self.it.target, self.it.config = None, {'any_window': True}

    def test_the_terminal_you_look_at(self):
        with shown(self.B):
            self.assertFalse(self.it.choose_target())
        self.assertEqual((self.it.target, state.AIMED.read_text()), (self.B, self.B))

    def test_no_claude_in_it_means_nowhere_and_not_somewhere_else(self):
        self.claude[self.B], self.it.target, self.screen.go_to_claude.return_value = 0, self.A, 7
        with shown(self.B):
            self.it.choose_target()
        self.assertIsNone(self.it.target)
        self.screen.go_to_claude.assert_not_called()

    def test_behind_another_window_it_stays_with_the_last_one(self):
        self.it.target = self.A
        with shown(self.B, front=False):
            self.assertTrue(self.it.choose_target())
            self.assertEqual(self.it.target, self.A)
            self.it.config['any_window'] = False
            self.assertIsNone(self.it.within_reach())

    def test_a_window_with_claude_in_front_counts_first(self):
        self.it.target, self.screen.claude_window.return_value = self.A, 7
        with shown(self.A, front=False):
            self.it.choose_target()
        self.assertEqual((self.it.target, state.AIMED.read_text()), (7, ''))

    def test_another_terminal_came_before_your_eyes_while_you_spoke(self):
        self.it.target = self.A
        with shown(self.B):
            self.assertNotEqual(self.it.within_reach(), self.A)

    def test_the_last_one_ended(self):
        self.it.target, self.claude[self.A] = self.A, 0
        with shown('', page=False):
            self.it.choose_target()
        self.assertEqual(self.it.target, self.B)
        self.claude[self.B] = 0
        with shown('', page=False):
            self.it.choose_target()
        self.assertIsNone(self.it.target)

    def test_a_key_that_you_press_in_a_browser_is_no_answer_there(self):
        self.it.target = self.A
        with shown(self.A, front=False):
            self.assertIsNone(self.it.looking_at())

    def test_a_damaged_mark_means_not_known(self):
        for written in ('', '{', '[]', '{"id": 5, "page": true, "app": 77}', '{"id": "a", "page": 1, "app": 77}', '{"id": "a"}'):
            with shown(self.A):
                state.write_atomic(aim.SHOWN, written)
                self.assertIsNone(aim.looked_at(), written)
        with shown('../../x'):
            self.assertEqual(aim.looked_at(), '', 'the page is there, but no such terminal')


class KeysOfYourVoice(unittest.TestCase):
    """A real terminal with a program called claude.exe in it, which is a second cmd.exe."""

    @classmethod
    def setUpClass(cls):
        cls.folder = str(Path(tempfile.mkdtemp()).resolve())
        __import__('shutil').copy(window.system_program('cmd.exe'), cls.folder + '\\claude.exe')
        choices.change('terminal_shell', 'cmd')
        cls.all = terminals.Asked()
        cls.id = cls.all.terminal_new(cls.folder, 'voice')['id']

    @classmethod
    def tearDownClass(cls):
        cls.all.terminal_end(cls.id)

    def screen(self, words, seconds=8):
        end, seen = time.monotonic() + seconds, b''
        while words not in seen and time.monotonic() < end:
            seen = b''.join(base64.b64decode(some) for *_, some in keeper.ask(self.id, 'read', at=0)['pieces'])
        return seen

    def test_words_never_reach_the_shell(self):
        with mock.patch.object(aim.box, 'is_there', side_effect=bool) as there:
            self.screen(b'>')
            self.assertFalse(aim.press(self.id, window.VK_RETURN))
            self.assertFalse(aim.write(self.id, 'echo bad'))
            self.assertIsNone(aim.any_with_claude())
            keeper.ask(self.id, 'type', text='claude.exe /k prompt inside$g\r')
            self.assertIn(b'inside>', self.screen(b'inside>'))
            self.assertTrue(aim.write(self.id, 'echo one\r\x1b\x03 two'))
            self.assertTrue(aim.press(self.id, window.VK_RETURN))
            self.assertIn(b'one two\r\n', self.screen(b'one two\r\n'), 'without the signs that are keys: what was written ran as one line')
            claude = aim.claude(self.id)
            self.assertEqual((aim.any_with_claude(), aim.belongs_to(self.id, claude), aim.holds(self.id, claude)), (self.id, True, True))
            self.assertEqual((aim.belongs_to(self.id, os.getpid()), aim.holds(self.id, os.getpid())), (False, False))
            self.assertEqual(next(one['state'] for one in self.all.terminals()['list'] if one['id'] == self.id), 'claude')
            there.side_effect = lambda _: False   # a question is on the screen
            self.assertFalse(aim.write(self.id, '1'))
            keeper.ask(self.id, 'type', text='exit\r')
            end = time.monotonic() + 5
            while aim.claude(self.id) and time.monotonic() < end:
                time.sleep(0.02)
            self.assertFalse(aim.press(self.id, window.VK_SPACE))
        self.assertFalse(aim.press('0123456789ab', window.VK_SPACE), 'and none that is gone')


class ThePage(unittest.TestCase):
    """What it asks is checked, whatever it asks."""

    def setUp(self):
        self.all = terminals.Asked()

    def test_strange_values_get_words_and_do_nothing(self):
        with mock.patch.object(keeper, 'begin') as begin:
            for folder in ('\\\\server\\x', 'C:\\no such folder here', '', None, 7, {'a': 1}):
                self.assertIn('problem', self.all.terminal_new(folder), folder)
            begin.assert_not_called()
        for number in ('..\\config', '', None, '0123456789ab', 7):
            self.assertIn('problem', self.all.terminal_read(number, 0, 0))
            self.assertIn('problem', self.all.terminal_type(number, 'x'))
            self.assertIn('problem', self.all.terminal_end(number))
        self.assertIn('problem', self.all.terminal_read('0123456789ab', 'x', 0))
        self.assertIn('problem', self.all.terminal_type('0123456789ab', 'x' * (terminals.LONGEST_TEXT + 1)))
        self.assertIn('problem', self.all.terminal_ground('', {'kind': 'pic', 'pic': '..\\..\\x', 'dark': 5}))
        self.assertIn('problem', self.all.wall('..\\config'))
        self.assertIn('problem', self.all.wall_add('x', 0.5, base64.b64encode(b'<svg onload=1>').decode(), ''))
        self.assertIsNone(self.all.wall_gone('..\\config'))

    def test_a_damaged_list_is_kept_and_nothing_strange_is_taken_from_it(self):
        self.addCleanup(state.remove, terminals.LIST)
        state.write_atomic(terminals.LIST, json.dumps({'terminals': [{'id': '../../x', 'name': 'a', 'folder': 'C:\\', 'shell': 'cmd'}, {'id': '0123456789ab', 'name': 'a<b>\u202e', 'folder': 'C:\\', 'shell': 'calc.exe', 'ground': {'kind': 'pic', 'pic': '..', 'dark': 5}}, {'id': '0123456789ac', 'name': 'a', 'folder': '\\\\server\\x', 'shell': 'cmd'}, {'id': '0123456789ad', 'name': 'b', 'folder': 'C:\\', 'place': '\\\\server\\x', 'shell': 'cmd'}], 'folders': {'\\\\server\\x': 5}}))
        kept = terminals._kept()
        new = {'tab': '', 'pin': False, **terminals.NO_NEWS}
        self.assertEqual(kept['terminals'], [{'id': '0123456789ab', 'name': 'ab', 'folder': 'C:\\', 'place': 'C:\\', 'shell': 'powershell', 'ground': shells.USUAL_GROUND, 'claude': False, **new}, {'id': '0123456789ad', 'name': 'ab', 'folder': 'C:\\', 'place': 'C:\\', 'shell': 'cmd', 'ground': shells.USUAL_GROUND, 'claude': False, **new, 'tab': 'b'}])
        self.assertEqual(kept['folders'], {})
        state.write_atomic(terminals.LIST, '{"terminals": [')
        self.assertEqual(terminals._kept()['terminals'], [])
        terminals._save(terminals._kept())
        kept_aside = list(keeper.FOLDER.glob('list.damaged-*'))
        self.assertEqual(len(kept_aside), 1)
        kept_aside[0].unlink()

    def test_a_picture_comes_and_goes(self):
        frame = b'\xff\xc0\x00\x0b\x08\x00\x32\x00\x64\x01\x01\x11\x00'
        picture = base64.b64encode(b'\xff\xd8\xff\xe0\x00\x04ab' + frame + b'\xff\xda...\xff\xd9').decode()
        made = self.all.wall_add('My <lake>', 0.4, picture, picture)['id']
        self.assertEqual(self.all.terminals()['walls'], [{'id': made, 'name': 'My lake', 'light': 0.4}])
        self.assertEqual(self.all.wall(made)['data'], picture)
        self.assertIsNone(self.all.terminal_ground('', {'kind': 'pic', 'pic': made, 'dark': 50}))
        self.assertEqual(self.all.terminals()['usual']['pic'], made)
        self.all.wall_gone(made)
        self.assertEqual((self.all.terminals()['walls'], self.all.terminals()['usual']), ([], shells.USUAL_GROUND))
        self.assertEqual([file.name for file in terminals.WALLS.glob('*.jpg')], [])

    def test_the_folders_you_worked_in(self):
        good = Path(tempfile.mkdtemp(dir=state.ROOT / 'tests')).resolve()
        self.addCleanup(good.rmdir)
        with mock.patch.object(terminals.claude_settings, 'projects', return_value=[(str(good), time.time()), ('\\\\server\\x', time.time()), (tempfile.gettempdir(), time.time()), ('C:\\not there', time.time())]):
            self.assertEqual(self.all.terminal_folders(), [[good.name, str(good), 'Today']])
        self.assertEqual([shells.when(days, 'Monday') for days in (0, 1, 3, 9, 30, 90)], ['Today', 'Yesterday', 'Monday', 'Last week', '4 weeks ago', 'Long ago'])


class WhatThePageCanDo(unittest.TestCase):
    """The buttons of the page, without a terminal behind them."""
    A = 'aaaaaaaaaaaa'

    def setUp(self):
        self.all, self.typed = terminals.Asked(), []
        for patch in (mock.patch.object(keeper, 'ask', side_effect=lambda number, do, **more: self.typed.append((number, do, more)) or {}), mock.patch.object(aim, 'claude', return_value=44)):
            patch.start()
            self.addCleanup(patch.stop)
        state.write_atomic(terminals.LIST, json.dumps({'terminals': [{'id': self.A, 'name': 'shop', 'folder': 'C:\\', 'shell': 'cmd'}], 'folders': {}}))
        self.addCleanup(state.remove, terminals.LIST)

    def test_a_click_answers_only_a_claude_that_is_there(self):
        for mark, claude in (('one', 44), ('two', 45)):
            (state.ASKING / mark).parent.mkdir(parents=True, exist_ok=True)
            state.mark_question(state.ASKING / mark, 'shown', claude)
            self.addCleanup(state.remove, state.ASKING / mark)
        for choice in ('0', '12', 'y', '1\r', '', None):
            self.assertIn('problem', self.all.terminal_answer(self.A, choice, False), choice)
        self.assertEqual(self.typed, [])
        self.assertIsNone(self.all.terminal_answer(self.A, '1', False))
        self.assertEqual(self.typed, [(self.A, 'type', {'text': '1'})])
        self.assertEqual([mark.name for mark in state.open_questions()], ['two'], 'the question of another window stays')
        aim.claude.return_value = 0
        self.assertIn('problem', self.all.terminal_answer(self.A, '1', False))
        self.assertEqual(len(self.typed), 1)

    def test_from_afar_only_a_small_question_that_is_alone(self):
        one, two = state.ASKING / 'one', state.ASKING / 'two'
        for mark in (one, two):
            self.addCleanup(state.remove, mark)
            self.addCleanup(state.remove, state.SEVERAL / mark.name)
        self.assertTrue(state.new_question(one, 44))
        for more in ((), (None,), ('no',), (True,), (0,)):
            self.assertIn('problem', self.all.terminal_answer(self.A, '1', *more), 'nobody has called it small')
        state.call_small(one, 45)
        self.assertFalse(state.is_small(one), 'the question of another Claude')
        state.call_small(one, 44)
        self.assertTrue(state.is_small(one))
        self.assertFalse(state.new_question(one, 44), 'a second one while the first is open')
        state.call_small(one, 44)
        self.assertFalse(state.is_small(one), 'nobody knows which one is on the screen')
        state.mark_question(one, 'asked', 44, 'small')
        state.mark_question(two, 'asked', 44, 'small')
        self.assertIn('problem', self.all.terminal_answer(self.A, '1'), 'two of one Claude')
        self.assertEqual(self.typed, [])
        state.remove(two)
        self.assertIsNone(self.all.terminal_answer(self.A, '1'))
        self.assertEqual(self.typed, [(self.A, 'type', {'text': '1'})])
        self.assertEqual(state.open_questions(), [])

    def test_files_that_you_let_fall_are_only_written(self):
        aim.claude.return_value = 0
        self.alone(True)
        self.all._terminals.drop(self.A, ['C:\\my shop\\a.txt', 'relative.txt', 'C:\\x\r\ndel y', 'C:\\x\x1b[A'])
        written = self.typed[-1][2]['text']
        self.assertIn('C:\\my shop\\a.txt', written)
        for bad in ('\r', '\n', '\x1b', 'relative', 'del y'):
            self.assertNotIn(bad, written)

    def alone(self, is_it):
        keeper.ask.side_effect = lambda number, do, **more: self.typed.append((number, do, more)) or {'pid': 5, 'inside': [5] if is_it else [5, 6]}
        patch = mock.patch.object(terminals.window, 'processes', return_value={5: (1, 'cmd.exe'), **({} if is_it else {6: (5, 'powershell.exe')})})
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_file_for_an_unknown_program_has_a_plain_name_or_none(self):
        aim.claude.return_value = 0
        self.alone(False)
        self.all._terminals.drop(self.A, ['C:\\my shop\\a_b-1.txt'])
        self.assertEqual(self.typed[-1][1:], ('type', {'text': '"C:\\my shop\\a_b-1.txt" '}))
        self.typed.clear()
        for sign in "$`%^&()';!{}[]=,~#@+\u2018\u2019\u201c\u201d\u02bc\u0300\u01c0\u01c3\uff06\uff5cé\u0c30":
            with self.assertRaises(Refused, msg=sign):
                self.all._terminals.drop(self.A, ['C:\\good.txt', f'C:\\a{sign}b.txt'])
        self.assertNotIn('type', [do for _, do, _ in self.typed])

    def test_only_addresses_leave_the_app(self):
        with mock.patch.object(terminals.programs.os, 'startfile') as started:
            for bad in ('file:///C:/Windows/System32/calc.exe', 'C:\\Windows\\System32\\calc.exe', 'javascript:1', 'ms-settings:', '\\\\server\\x', None, 5):
                self.assertIn('problem', self.all.terminal_link(bad), bad)
            started.assert_not_called()
            self.assertIsNone(self.all.terminal_link('http://localhost:5173/a?b=1'))
            started.assert_called_once_with('http://localhost:5173/a?b=1')

    def test_send_now_and_cancel_and_nothing_else(self):
        self.addCleanup(state.remove, state.BUTTON)
        self.all.terminal_button('allow')
        self.assertFalse(state.BUTTON.exists())
        self.all.terminal_button('cancel')
        self.assertEqual(state.BUTTON.read_text(encoding='utf-8'), 'cancel')

    def test_a_question_that_comes_while_your_words_are_written_gets_no_answer(self):
        mark = state.ASKING / 'late'
        mark.parent.mkdir(parents=True, exist_ok=True)
        self.addCleanup(state.remove, mark)
        for owner, whole in ((44, False), (0, False), (45, True)):
            self.typed.clear()
            state.remove(mark)
            keeper.ask.side_effect = lambda number, do, **more: self.typed.append(more['text']) or state.mark_question(mark, 'asked', owner)
            with mock.patch.object(aim.box, 'is_there', return_value=True):
                self.assertIs(aim.write(self.A, 'x' * 60 + '1'), whole, owner)
            self.assertEqual('1' in ''.join(self.typed), whole)

    def test_a_note_for_claude_goes_into_its_box_or_nowhere(self):
        with mock.patch.object(aim, 'write', return_value=False) as write:
            self.assertIn('problem', self.all.terminal_say(self.A, 'x' * 9999))
            self.assertLessEqual(len(write.call_args[0][1]), terminals.LONGEST_NOTE)
        self.assertEqual(self.typed, [])

    def test_the_page_hears_only_what_is_new(self):
        fresh = terminals.Terminals()
        with mock.patch.object(keeper, 'alive', return_value=False), mock.patch.object(Path, 'exists', return_value=True):
            self.assertEqual(fresh.news()[0][0]['state'], 'closed')
            self.assertIsNone(fresh.news())


class TheWindow(unittest.TestCase):
    """What the real window allows its page, with a stand-in for the window."""

    def setUp(self):
        from friday.ui import app
        self.app, self.work = app, mock.MagicMock(full=False)
        self.asked = app.Asked(self.work)

    def test_the_page_reaches_only_what_is_meant_for_it(self):
        answer = mock.Mock()
        check = self.app.only_allowed(answer)
        with mock.patch.object(self.app.desk, 'note'):
            for name in ('_work', '_terminals', '_written', '_folder', '__class__', 'terminal_steal', '_terminals.drop'):
                check(None, name)
        answer.assert_not_called()
        for name in ('terminal_type', 'terminal_browse', 'full_screen', 'colour', 'wall_add'):
            check(None, name)
        self.assertEqual(answer.call_count, 5)

    def test_full_screen_and_colour(self):
        self.asked.full_screen(True)
        self.asked.full_screen(True)
        self.assertEqual(self.work.windows.get('window').toggle_fullscreen.call_count, 1)
        for strange in ('red', [], None):
            self.asked.colour(strange)
        self.work.paint.assert_not_called()
        self.asked.colour('asking')
        self.work.paint.assert_called_once_with('asking')

    def test_only_the_large_window_takes_files_and_reads_what_you_copied(self):
        from webview.dom import _dnd_state
        kinds, states = mock.MagicMock(), mock.MagicMock()
        kinds.ClipboardRead, states.Allow, states.Deny = 'clipboard', 'yes', 'no'
        modules = {'Microsoft': mock.MagicMock(), 'Microsoft.Web': mock.MagicMock(), 'Microsoft.Web.WebView2': mock.MagicMock(), 'Microsoft.Web.WebView2.Core': mock.MagicMock(CoreWebView2PermissionKind=kinds, CoreWebView2PermissionState=states)}
        before = _dnd_state['num_listeners']
        self.addCleanup(_dnd_state.update, num_listeners=before)
        for name in ('window', 'widget'):
            events, view = {}, mock.MagicMock()
            hold = lambda what, events=events: type('Event', (), {'__iadd__': lambda me, work: events.update({what: work}) or me})()
            view.NavigationStarting, view.CoreWebView2InitializationCompleted = hold('open'), hold('ready')
            window = mock.MagicMock()
            window.native.browser.webview = view
            self.app.App.guard(self.work, name, window)
            self.assertIs(view.AllowExternalDrop, name == 'window')
            core = mock.MagicMock()
            core.CoreWebView2.PermissionRequested = hold('permission')
            events['ready'](core, mock.MagicMock(IsSuccess=True))
            with mock.patch.dict(sys.modules, modules):
                for kind, address, allowed in (('clipboard', 'file:///C:/x/window.html', name == 'window'), ('clipboard', 'https://example.com', False), ('microphone', 'file:///C:/x', False)):
                    about = mock.MagicMock(PermissionKind=kind, Uri=address)
                    events['permission'](None, about)
                    self.assertEqual(about.State, 'yes' if allowed else 'no', (name, kind, address))
        self.assertEqual(_dnd_state['num_listeners'], before + 1)

    def test_files_are_forgotten_after_they_were_written(self):
        from webview.dom import _dnd_state
        self.addCleanup(_dnd_state['paths'].clear)
        _dnd_state['paths'][:] = [('a.txt', 'C:\\a.txt')]
        with mock.patch.object(self.asked._terminals, 'drop') as drop:
            self.asked.terminal_dropped('aaaaaaaaaaaa')
        drop.assert_called_once_with('aaaaaaaaaaaa', ['C:\\a.txt'])
        self.assertEqual(_dnd_state['paths'], [])


class Settings(unittest.TestCase):
    def test_the_command_and_the_page_change_the_same(self):
        self.addCleanup(choices.usual_terminal)
        for what, value, kept in (('size', '16', 16), ('font', 'consolas', 'Consolas'), ('gap', '1.5', 1.5), ('blink', 'off', False), ('shell', 'cmd', 'cmd')):
            choices.terminal(what, value)
            self.assertEqual(state.load_config()[f'terminal_{what}'], kept)
        for what, value in (('size', '99'), ('size', 'nan'), ('font', 'Wingdings'), ('blink', 'maybe'), ('shell', 'calc.exe'), ('shells', 'cmd'), ('gap', '7')):
            with self.assertRaises(Refused):
                choices.terminal(what, value)
        choices.usual_terminal()
        self.assertEqual(state.load_config()['terminal_font'], settings.DEFAULTS['terminal_font'])


class StoppedWithCtrlC(unittest.TestCase):
    """In the real console of Windows, and begun as the app begins it: alone, for which Windows tells a program and all that it starts to take no notice of Ctrl+C."""
    KEEPER = """
import ctypes, os, sys, threading
sys.path.insert(0, sys.argv[1])
from friday.outside import console
one = console.Console([sys.executable, '-I', '-c', 'import time; print("runs", flush=True); time.sleep(40)'], sys.argv[1], dict(os.environ))
seen = b''
while b'runs' not in seen:
    seen += one.read() or sys.exit('it ended by itself')
threading.Thread(target=lambda: all(iter(one.read, b'')), daemon=True).start()
one.write(b'\x03')
ended = one.kernel.WaitForSingleObject(one.program.process, 8000) == 0
one.close()
open(sys.argv[2], 'w').write('stopped' if ended else 'goes on')
"""

    def test_a_running_program_stops(self):
        with tempfile.TemporaryDirectory() as folder:
            told = Path(folder, 'told.txt')
            subprocess.run([sys.executable, '-I', '-c', self.KEEPER, str(state.ROOT), str(told)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=40, check=True, creationflags=programs.ALONE)
            self.assertEqual(told.read_text(), 'stopped')

if __name__ == '__main__':
    unittest.main()
