"""The rules of CLAUDE.md that a program can check, so that nobody has to remember them. They need no library, no microphone and no settings."""
import ast
import graphlib
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = {file.stem: file for file in (ROOT / 'friday').glob('*.py')}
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
            found = [f'friday.{each.name}' for each in node.names] if node.module == 'friday' else [node.module]
        else:
            continue
        for each in found:
            top, _, rest = each.partition('.')
            (ours if top == 'friday' else others).add(rest if top == 'friday' else top)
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
                self.assertNotRegex(FILES[name].read_text(encoding='utf-8'), rf'from friday import .*\b{part}\b|from friday\.{part} import', f'{name}.py')

    def test_no_program_file_grows_too_large(self):
        for name, file in FILES.items():
            self.assertLessEqual(len(file.read_text(encoding='utf-8').splitlines()), MOST_LINES, f'{name}.py')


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
                self.assertTrue(any((ROOT / folder / file).exists() for folder in ('friday', 'tools', 'tests')), f'{name}: {file}')


class NothingPrivate(unittest.TestCase):
    def test_no_name_address_or_key_is_in_the_project(self):
        def git(*words):
            return subprocess.run(['git', *words], cwd=ROOT, capture_output=True, encoding='utf-8').stdout.strip()   # noqa: S607  git has no fixed place

        try:
            files = git('ls-files', '--cached', '--others', '--exclude-standard').splitlines()
        except FileNotFoundError:
            files = []
        if not files:
            self.skipTest('this copy is not under git')
        mine = {word.lower() for word in (git('config', 'user.email'), git('config', 'user.name'), os.environ.get('USERNAME', '')) if len(word) > 3}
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
