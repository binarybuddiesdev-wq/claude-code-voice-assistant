"""The rules of CLAUDE.md that a program can check, so that nobody has to remember them. They need no library, no microphone and no settings."""
import ast
import graphlib
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import run_tests

ROOT = Path(__file__).resolve().parent.parent
FILES = {file.stem: file for file in (ROOT / 'friday').rglob('*.py') if file.stem != '__init__'}
PACKAGES = {'friday', 'friday.ui', 'friday.logic', 'friday.rules', 'friday.outside'}
HEAVY = {'wake', 'speaker', 'voice', 'stt', 'turn', 'listener', 'speaking'}   # sound and models: seconds to load
MOST_LINES = 600   # of one program file. Split a file rather than raise this
# x.com, example.com and ravi are made up for the tests
SECRETS = {'a private key': r'-----BEGIN [A-Z ]*PRIVATE KEY', 'a key of a service': r'\b(?:sk|pk|rk)[-_][A-Za-z0-9_-]{20,}', 'a GitHub token': r'\b(?:gh[pousr]_|github_pat_)\w{20,}',
           'a mail address': r'\b[\w.+-]+@(?!example\.|x\.)[\w-]+\.(?:com|in|org|net|io|dev)\b', 'a user folder': r'(?i)\b[A-Z]:[\\/]+Users[\\/]+(?!you\b|name\b|ravi\b|x\b)\w+'}


def loaded_at_once(name):
    """What a program file loads as soon as it is loaded itself: Friday's own files, and everything else."""
    ours, others = set(), set()
    for node in ast.parse(FILES[name].read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Import):
            found = [each.name for each in node.names]
        elif isinstance(node, ast.ImportFrom):
            found = [f'{node.module}.{each.name}' for each in node.names] if node.module in PACKAGES else [node.module]
        else:
            continue
        for each in found:
            top, _, rest = each.partition('.')
            (ours if top == 'friday' else others).add(rest.rpartition('.')[2] if top == 'friday' else top)
    return ours, others


def everything_behind(name):
    """The same, with all that those files load in turn."""
    seen, others, waiting = set(), set(), [name]
    while waiting:
        now = waiting.pop()
        if now not in seen:
            seen.add(now)
            ours, more = loaded_at_once(now)
            waiting += ours
            others |= more
    return seen, others


# The layers. Each folder may load only from those beside it, and nobody from above: a new screen changes `ui` alone, a new rule `rules` alone. docs/HOW-IT-WORKS.md says what belongs where.
LAYERS = {'ui': {'ui', 'logic'}, 'logic': {'logic', 'rules', 'outside'}, 'outside': {'outside', 'rules'}, 'rules': {'rules'}}
DOORS_IN = {'run': set(), 'hook': {'logic'}, '__main__': {'ui'}}   # what Windows and Claude Code start, in the folder itself
# A rule only decides. It gets everything it has to know, so it can be tried without a file, a window or a microphone.
ONLY_THINKING = {'collections', 'datetime', 'functools', 'itertools', 'json', 'math', 'numpy', 're', 'time', 'unicodedata'}
TOUCHES = r'\bopen\(|\.(read|write)_(text|bytes)\(|\.(unlink|mkdir|exists|stat|glob|rglob|resolve)\(|time\.sleep\(|np\.(load|save)'
# Windows, sound, models and the internet belong to `outside`; only a window of its own is a matter of `ui`.
MACHINERY = {'ctypes', 'winreg', 'msvcrt', 'mmap', 'subprocess', 'urllib', 'http', 'socket', 'sounddevice', 'onnxruntime', 'sherpa_onnx', 'edge_tts', 'piper', 'webview'}


def layer(name):
    return FILES[name].parent.name


def everything_loaded(name):
    """[(module, line)] of all that a file loads anywhere, also inside its functions."""
    found = []
    for node in ast.walk(ast.parse(FILES[name].read_text(encoding='utf-8'))):
        if isinstance(node, ast.Import):
            found += [(each.name, node.lineno) for each in node.names]
        elif isinstance(node, ast.ImportFrom):
            found += [(f"{'friday.' if node.level else ''}{node.module}.{each.name}", node.lineno) for each in node.names]   # a dot in front would hide the layer: it counts as unknown
    return found


class Layers(unittest.TestCase):
    def test_every_file_has_its_layer(self):
        self.assertEqual({name for name in FILES if layer(name) == 'friday'}, set(DOORS_IN))
        self.assertEqual({layer(name) for name in FILES} - {'friday'}, set(LAYERS))
        self.assertEqual(len(FILES), sum(file.stem != '__init__' for file in (ROOT / 'friday').rglob('*.py')), 'two files have the same name')

    def test_nobody_loads_from_a_layer_above(self):
        wrong = []
        for name in FILES:
            allowed = DOORS_IN[name] if layer(name) == 'friday' else LAYERS[layer(name)]
            wrong += [f'{layer(name)}/{name}.py:{line} loads {module}' for module, line in everything_loaded(name) if module.partition('.')[0] == 'friday' and module.split('.')[1] not in allowed]
        self.assertEqual(wrong, [])

    def test_no_way_round_by_a_name_in_a_text(self):
        """Only the starter and the plug board load something by its name; Python's own way for that would not be seen above."""
        for name, file in FILES.items():
            if name not in ('run', 'extras', 'updating', 'versions'):
                self.assertNotRegex(file.read_text(encoding='utf-8'), r"""['"]friday[./](ui|logic|rules|outside)\b|sys\.modules""", name)

    def test_a_rule_only_decides(self):
        wrong = []
        for name in FILES:
            if layer(name) == 'rules':
                wrong += [f'{name}.py:{line} loads {module}' for module, line in everything_loaded(name) if module.partition('.')[0] not in ONLY_THINKING | {'friday'} and module != 'pathlib.PureWindowsPath']
                wrong += [f'{name}.py:{number} touches the computer' for number, line in enumerate(FILES[name].read_text(encoding='utf-8').splitlines(), 1) if re.search(TOUCHES, line)]
        self.assertEqual(wrong, [])

    def test_only_the_outside_knows_the_machinery(self):
        self.assertEqual([f'{name}.py:{line} loads {module}' for name in FILES if layer(name) in ('logic', 'rules') for module, line in everything_loaded(name) if module.partition('.')[0] in MACHINERY], [])

    def test_only_a_screen_speaks_to_the_screen(self):
        """The steps say what happened through `channel`; how that looks is a matter of `ui`."""
        wrong = []
        for name, file in FILES.items():
            if layer(name) in ('logic', 'rules', 'outside') and name not in ('box', 'swap', 'updating'):   # programs of their own: what they print is their answer
                wrong += [f'{name}.py:{number}' for number, line in enumerate(file.read_text(encoding='utf-8').splitlines(), 1) if re.search(r'(?<![\w.])(print|input)\(|sys\.exit\(|SystemExit', line)]
        self.assertEqual(wrong, [])


class Parts(unittest.TestCase):
    def test_the_hook_starts_fast(self):
        """Claude Code runs it on every prompt."""
        ours, others = everything_behind('hook')
        self.assertLessEqual(others, sys.stdlib_module_names, 'the hook may load only the standard library')
        self.assertFalse(ours & HEAVY)

    def test_the_window_and_the_command_start_fast(self):
        for name in ('app', 'cli'):
            ours, others = everything_behind(name)
            self.assertFalse(ours & HEAVY, f'{name}.py: load these only inside the function that needs them')

    def test_nobody_goes_round_in_circles(self):
        graphlib.TopologicalSorter({name: loaded_at_once(name)[0] for name in FILES}).prepare()   # raises CycleError and names the files

    def test_the_ways_in_are_not_used_as_a_library(self):
        for name in set(FILES) - {'run', '__main__'}:
            for part in ('app', 'cli', 'run'):
                self.assertNotRegex(FILES[name].read_text(encoding='utf-8'), rf'from friday(\.ui)? import .*\b{part}\b|from friday\.(ui\.)?{part} import', f'{name}.py')

    def test_no_program_file_grows_too_large(self):
        for name, file in FILES.items():
            self.assertLessEqual(len(file.read_text(encoding='utf-8').splitlines()), MOST_LINES, f'{name}.py')


class Errors(unittest.TestCase):
    def test_no_error_disappears_without_a_trace(self):
        """Whoever catches every kind of error writes it down, passes it on, or says beside it why not."""
        for name, file in FILES.items():
            text = file.read_text(encoding='utf-8')
            lines = text.splitlines()
            for node in ast.walk(ast.parse(text)):
                if isinstance(node, ast.With):
                    self.assertFalse(any(re.match(r'(contextlib\.)?suppress\((Base)?Exception\b', ast.unparse(item.context_expr)) for item in node.items), f'{name}.py:{node.lineno} hides every error')
                if isinstance(node, ast.ExceptHandler) and (node.type is None or re.search(r'\b(Base)?Exception\b', ast.unparse(node.type))):
                    used = any(isinstance(part, ast.Raise) or isinstance(part, ast.Name) and part.id == node.name for each in node.body for part in ast.walk(each))
                    self.assertTrue(used or '#' in lines[node.lineno - 1], f'{name}.py:{node.lineno} forgets the error')


# Every place where a mistake can do harm. A new file here needs the review of friday-security first; that skill lists them, too.
DOORS = {
    'starts a program': (r'subprocess\.(Popen|run|call|check_\w+|get\w+)\(|os\.(startfile|system|popen|exec\w*|spawn\w*)\(|ShellExecute|CreateProcess', 'box changes claude_settings console identity programs run small_claude swap'),
    'loads code by a name': (r'\b(import_module|run_module|run_path|exec|eval|__import__)\(|WinDLL\((?![\'"]\w+[\'"])', 'console extras run shim updating'),
    'goes online': (r'urllib\.request|http\.client|\bsocket\.|edge_tts\.|\brequests\.|websocket', 'fetch sarvam voice'),
    'shows websites': (r'\bWebView2\(|CallDevToolsProtocolMethod|create_window\(', 'app web'),
    'presses keys': (r'\b(SendInput|keybd_event|WriteConsoleInput\w*|PostMessage\w*)\(', 'box window'),
    'asks for a key': (r'\b(RegisterHotKey|SetWindowsHook\w*|RegisterRawInputDevices)\(', 'talk_key'),
    'opens the microphone': (r'\w*InputStream\(|sounddevice\.rec\(', 'microphone'),
    'reads arrays': (r'np\.load\b', 'backup speaker voice wake'),
    "changes Windows' settings": (r'winreg\.(Set|Create|Delete)\w+\(', 'shim startup'),
}


class Doors(unittest.TestCase):
    def test_no_new_place_can_do_harm_unnoticed(self):
        for what, (pattern, known) in DOORS.items():
            found = {name for name, file in FILES.items() if re.search(pattern, file.read_text(encoding='utf-8'))}
            self.assertEqual(found, set(known.split()), f'{what}: look at it with the skill friday-security, then put it into DOORS and into that skill')

    def test_the_skill_knows_each_of_them(self):
        lines = (ROOT / '.claude' / 'skills' / 'friday-security' / 'SKILL.md').read_text(encoding='utf-8').splitlines()
        for what, (_, known) in DOORS.items():
            line = next(line for line in lines if line.lower().startswith(f'| {what.lower()} |'))
            self.assertEqual(set(re.findall(r'`(\w+)\.py`', line.split('|')[2])), set(known.split()), what)

    def test_the_other_reviewer_can_read_all_of_our_guidance(self):
        """Anthropic's plugin cuts it off after 8 KB."""
        self.assertLess(len((ROOT / '.claude' / 'claude-security-guidance.md').read_bytes()), 8000)

    def test_what_allows_something_is_looked_for_in_one_place(self):
        """`private.permits` knows the disguises. A search of its own would forget some, as it happened three times."""
        self.assertEqual([name for name, file in FILES.items() if 'PERMITS' in file.read_text(encoding='utf-8')], ['private'])

    def test_nothing_is_ever_unpacked_as_a_program(self):
        for name, file in FILES.items():
            self.assertNotRegex(file.read_text(encoding='utf-8'), r'allow_pickle\s*=\s*True|^\s*(import|from) (pickle|marshal|shelve)\b|shell\s*=\s*True', name)


class LinesThatTestsRun(unittest.TestCase):
    def test_too_little_is_noticed_and_a_part_that_is_gone_as_well(self):
        with mock.patch.object(run_tests, 'LEAST', {'all': 50, 'permission': 90, 'gone': 10}):
            self.assertEqual([line.split(':')[0] for line in run_tests.too_little({'all': 50, 'permission': 89.9})], ['permission', 'gone'])

    def test_lines_are_counted(self):
        """Also those of a function in a function; a comment is none."""
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, 'x.py')
            file.write_text('a = 1\n# no\n\ndef f():\n    def g():\n        return 2\n    return g\n', encoding='utf-8')
            self.assertEqual(run_tests.lines_of(file), {1, 4, 5, 6, 7})
            with mock.patch.object(run_tests, 'PROGRAM', Path(folder)):
                self.assertEqual(run_tests.shares({('x', 1), ('x', 2), ('other', 4)}), {'x': 20, 'all': 20})

    def test_the_version_is_the_same_everywhere(self):
        version = re.search(r"^VERSION = '([^']+)'", (ROOT / 'friday' / 'outside' / 'state.py').read_text(encoding='utf-8'), re.MULTILINE)[1]
        newest = re.search(r'^## (\d\S*(?: beta)?),', (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8'), re.MULTILINE)[1]
        self.assertEqual(newest, version)
        self.assertIn(f'**Version {version}.**', (ROOT / 'README.md').read_text(encoding='utf-8'))

    def test_no_test_is_left_out(self):
        """tools/run_tests.py finds the classes by this line, so another way of writing it would be skipped without a word."""
        for file in (ROOT / 'tests').glob('test_*.py'):
            for node in ast.parse(file.read_text(encoding='utf-8')).body:
                if isinstance(node, ast.ClassDef) and any(isinstance(part, ast.FunctionDef) and part.name.startswith('test_') for part in node.body):
                    self.assertEqual([ast.unparse(base) for base in node.bases], ['unittest.TestCase'], f'{file.name}: {node.name}')

    def test_no_test_waits_a_fixed_second_for_a_window(self):
        """GitHub's computers need longer. `text_window` in test_friday.py waits until the window says that it is ready."""
        for file in (ROOT / 'tests').glob('test_*.py'):
            text = file.read_text(encoding='utf-8')
            self.assertNotRegex(text, r'time\.sleep\([1-9]' + r'[\d.]*\)(?!\\?[\'"])', file.name)
            if file.name != 'test_friday.py':
                self.assertNotIn('CREATE_NEW_' + 'CONSOLE', text, file.name)

    def test_every_part_with_a_limit_exists(self):
        self.assertLessEqual(set(run_tests.LEAST), {'all', *FILES})
        self.assertIn('permission', run_tests.LEAST)


class Skills(unittest.TestCase):
    TEXTS = {file.parent.name: file.read_text(encoding='utf-8') for file in (ROOT / '.claude' / 'skills').glob('*/SKILL.md')}

    def test_claude_can_find_every_skill(self):
        self.assertTrue(self.TEXTS)
        for name, text in self.TEXTS.items():
            head = re.match(r'---\nname: (.+)\ndescription: (.+)\n---\n', text)
            self.assertTrue(head, f'{name}: starts with name and description')
            self.assertEqual(head[1], name)
            self.assertLessEqual(len(head[2]), 1024, name)
            self.assertNotIn(': ', head[2], f'{name}: Claude Code cannot read a description with a colon in it')

    def test_the_guides_name_every_skill_and_no_other(self):
        for guide in ('CLAUDE.md', 'docs/HOW-IT-WORKS.md'):
            named = set(re.findall(r'`(friday-[a-z]+)`', (ROOT / guide).read_text(encoding='utf-8')))
            self.assertEqual(named, set(self.TEXTS), guide)

    def test_every_file_they_send_the_reader_to_exists(self):
        texts = {**self.TEXTS, 'CLAUDE.md': (ROOT / 'CLAUDE.md').read_text(encoding='utf-8')}
        for name, text in texts.items():
            for path in re.findall(r'(?<![\w%/\\.-])((?:docs|tools|tests|friday|ui|\.githooks)[/\\][\w./\\-]+\.\w+)', text):
                path = path.replace('\\', '/')
                self.assertTrue((ROOT / path).exists() or (ROOT / 'friday' / path).exists(), f'{name}: {path}')
            for file in re.findall(r'`(\w+\.py)`', text):
                self.assertTrue(file[:-3] in FILES or any((ROOT / folder / file).exists() for folder in ('tools', 'tests')), f'{name}: {file}')

    def test_every_test_that_the_guides_name_exists(self):
        for file in [*(ROOT / 'docs').glob('*.md'), *(ROOT / '.claude' / 'skills').glob('*/SKILL.md')]:
            for part, name in re.findall(r'`(test_[a-z_]+)\.([A-Z]\w+)`', file.read_text(encoding='utf-8')):
                self.assertIn(f'\nclass {name}(unittest.TestCase)', (ROOT / 'tests' / f'{part}.py').read_text(encoding='utf-8'), f'{file.name}: {part}.{name}')


class NothingPrivate(unittest.TestCase):
    def test_no_sound_is_in_the_project(self):
        """Somebody's voice, or one that belongs to its maker. The models and the made-up data of tests/old are no sound."""
        self.assertEqual([file.name for folder in ('friday', 'docs', 'tests', 'models', 'tools') for file in (ROOT / folder).rglob('*') if file.suffix.lower() in ('.mp3', '.wav', '.ogg', '.flac', '.m4a', '.opus')], [])

    def test_no_name_address_or_key_is_in_the_project(self):
        def git(*words):
            return subprocess.run(['git', *words], cwd=ROOT, capture_output=True, encoding='utf-8').stdout.strip()   # noqa: S607  git has no fixed place

        try:
            files = git('ls-files', '--cached', '--others', '--exclude-standard').splitlines()
        except FileNotFoundError:
            files = []
        if not files:
            self.skipTest('this copy is not under git')
        mine = {word.lower() for word in (git('config', 'user.email'), git('config', '--global', 'user.email'), git('config', 'user.name'), os.environ.get('USERNAME', '')) if len(word) > 3}
        for name in files:
            try:
                text = (ROOT / name).read_text(encoding='utf-8')
            except (UnicodeDecodeError, FileNotFoundError):   # sounds and pictures; deleted, not committed yet
                continue
            for what, pattern in SECRETS.items():
                self.assertIsNone(re.search(pattern, text), f'{name} has {what} in it')
            for word in mine:
                self.assertFalse(re.search(rf'(?<!\w){re.escape(word)}(?!\w)', text.lower()), f'{name} has your name or address in it')


if __name__ == '__main__':
    unittest.main()
