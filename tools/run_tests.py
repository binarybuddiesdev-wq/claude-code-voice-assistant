"""All tests in groups at the same time: venv\\Scripts\\python tools\\run_tests.py. Shows only what went wrong, the numbers, and which part of the program the tests run.
Python itself counts the lines. The usual library for it would also start inside the assistant, because it adds itself to every start of Python in venv."""
import ctypes
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GROUPS = int(sys.argv[2]) if sys.argv[1:2] == ['--groups'] else max(4, min(8, (os.cpu_count() or 4) // 2))   # GitHub's computers have 4: `--groups 4` puts the same tests together here
ROOT = Path(__file__).resolve().parent.parent
FOLDER, PROGRAM = ROOT / 'tests', ROOT / 'friday'
# The least per cent of its lines that the tests must run: for the whole program, and for the parts that decide who may do what, or keep what is yours.
# They only say that a line ran, not that it is right. Raise a number when it has become better, never lower one to get through.
# They stand one or two below what was measured on 24 December 2026, because GitHub's computers have no microphone.
LEAST = {'all': 77, 'permission': 98, 'group': 96, 'backup': 96, 'recording': 93, 'state': 89, 'answers': 87, 'sending': 86, 'hook': 88, 'prompts': 95, 'voices': 90, 'whose': 98, 'together': 97, 'conversation': 94, 'matching': 94, 'disk': 95, 'spoken': 97, 'when': 95, 'settings': 95, 'versions': 97, 'choices': 80, 'small_claude': 95, 'memory': 96, 'notes': 93, 'private': 98, 'small_talk': 96, 'sorting': 98, 'telling': 94, 'words': 98, 'extras': 95, 'box': 69, 'speaker': 83, 'listener': 81, 'learning': 85, 'teaching': 68, 'upkeep': 70, 'checkup': 85, 'window': 75, 'cli': 65, 'updating': 84, 'swap': 82, 'talk_key': 90, 'own_commands': 95, 'how_far': 95, 'morning': 95, 'projects': 85, 'report': 90, 'aim': 85, 'aiming': 95, 'terminals': 85, 'changes': 86, 'shells': 93, 'browsing': 95, 'browser': 80, 'web_hand': 85, 'web_door': 85, 'web_tools': 75}


def one_group(names, result):
    """Runs these tests, and leaves in the file `result` which lines of the program they came through."""
    seen, monitoring, ours = set(), sys.monitoring, str(PROGRAM) + os.sep

    def line(code, number):
        if code.co_filename.startswith(ours):
            seen.add((Path(code.co_filename).stem, number))
        return monitoring.DISABLE   # once is enough, and so it costs no time

    monitoring.use_tool_id(monitoring.COVERAGE_ID, 'friday')
    monitoring.register_callback(monitoring.COVERAGE_ID, monitoring.events.LINE, line)
    monitoring.set_events(monitoring.COVERAGE_ID, monitoring.events.LINE)
    sys.path.insert(0, '')
    done = unittest.main(module=None, argv=['tests', *names], exit=False, testRunner=unittest.TextTestRunner(resultclass=Result)).result
    monitoring.set_events(monitoring.COVERAGE_ID, 0)
    Path(result).write_text(json.dumps(sorted(seen)), encoding='utf-8')
    sys.exit(not done.wasSuccessful())


class Result(unittest.TextTestResult):
    """Each test begins without the marks of a message that another one left. Which tests share a program changes with every new one, so a leftover failed only now and then, and only on GitHub."""

    def startTest(self, test):
        if state := sys.modules.get('friday.outside.state'):
            for mark in (state.VOICE_LOST, state.VOICE_TURN, state.WHO_SAID, state.SEND_NOW):
                state.remove(mark)
        super().startTest(test)

    def stopTest(self, test):
        """The made-up name that every listener in the tests wakes up to. One that a test took away failed others, and only where the tests were grouped in another way."""
        shared = sys.modules.get('test_friday')
        if shared and not shared.wake.TEMPLATES.exists():
            self.addError(test, (AssertionError, AssertionError('this test took away the name that all tests share'), None))
            shared.wake.save_templates([shared.wake.make_template(shared.word(200, 900, 400))])
        super().stopTest(test)


def short(folder):
    """The same folder as GitHub's computers give it: with a short name, RUNNER~1. The assistant refuses such names, so a test that forgets it fails here, too. Without short names on this drive it stays."""
    name = ctypes.create_unicode_buffer(300)
    return name.value if 0 < ctypes.windll.kernel32.GetShortPathNameW(folder, name, len(name)) < len(name) else folder


def lines_of(file):
    """Every line of a program file that can run."""
    waiting, found = [compile(file.read_bytes(), str(file), 'exec')], set()
    while waiting:
        code = waiting.pop()
        found |= {number for _, _, number in code.co_lines() if number}   # 0: before the first line
        waiting += [part for part in code.co_consts if hasattr(part, 'co_lines')]
    return found


def shares(seen):
    """Per cent of the lines that ran, for each program file and for 'all'."""
    lines = {file.stem: lines_of(file) for file in PROGRAM.rglob('*.py') if file.stem != '__init__'}
    ran = {name: {number for part, number in seen if part == name} & every for name, every in lines.items()}
    share = {name: 100 * len(ran[name]) / len(every) for name, every in lines.items() if every}
    return {**share, 'all': 100 * sum(map(len, ran.values())) / sum(map(len, lines.values()))}


def too_little(share):
    return [f'{name}: the tests run {share.get(name, 0):.1f} % of its lines, at least {least} % is needed' for name, least in LEAST.items() if share.get(name, 0) < least]


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    names = [f'{file.stem}.{name}' for file in sorted(FOLDER.glob('test_*.py'))
             for name in re.findall(r'^class (\w+)\(unittest\.TestCase\)', file.read_text(encoding='utf-8'), flags=re.MULTILINE)]
    good, count, seen = True, 0, set()
    with tempfile.TemporaryDirectory(prefix='friday tests ', ignore_cleanup_errors=True) as folder:
        results = [Path(folder, f'{group}.json') for group in range(GROUPS)]
        running = [subprocess.Popen([sys.executable, __file__, '--group', str(result), *names[group::GROUPS]], cwd=FOLDER, encoding='utf-8', errors='replace',
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env={**os.environ, 'PYTHONUTF8': '1', 'TEMP': short(folder), 'TMP': short(folder)}) for group, result in enumerate(results)]
        for one, result in zip(running, results, strict=True):
            said = one.communicate()[1]
            ran = re.search(r'^Ran (\d+) tests?', said, flags=re.MULTILINE)
            count += int(ran[1]) if ran else 0
            if one.returncode or not ran or not result.exists():
                good = False
                print(said[said.find('=' * 70):] if '=' * 70 in said else said)
            else:
                seen |= {tuple(line) for line in json.loads(result.read_text(encoding='utf-8'))}
    print(f'{count} tests, ' + ('all good' if good else 'NOT all good'))
    share = shares(seen)
    if '--lines' in sys.argv:
        print('\n'.join(f'{part:16}{per_cent:6.1f} %' for part, per_cent in sorted(share.items(), key=lambda one: one[1])))
    elif good:
        print(f'they run {share["all"]:.1f} % of the program')
    if good and (missing := too_little(share)):   # after a failed test the numbers say nothing
        good = False
        print('\n'.join(missing))
    sys.exit(not good)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--group']:
        one_group(sys.argv[3:], sys.argv[2])
    main()
