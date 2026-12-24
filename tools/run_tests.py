"""All tests in four groups at the same time: venv\\Scripts\\python tools\\run_tests.py. Shows only what went wrong, and the numbers."""
import os
import re
import subprocess
import sys
from pathlib import Path

GROUPS = 4
FOLDER = Path(__file__).resolve().parent.parent / 'tests'


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    names = [f'{file.stem}.{name}' for file in sorted(FOLDER.glob('test_*.py'))
             for name in re.findall(r'^class (\w+)\(unittest\.TestCase\)', file.read_text(encoding='utf-8'), flags=re.MULTILINE)]
    running = [subprocess.Popen([sys.executable, '-m', 'unittest', *names[group::GROUPS]], cwd=FOLDER, encoding='utf-8', errors='replace',
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env={**os.environ, 'PYTHONUTF8': '1'}) for group in range(GROUPS)]
    good, count = True, 0
    for group in running:
        said = group.communicate()[1]
        ran = re.search(r'^Ran (\d+) tests?', said, flags=re.MULTILINE)
        count += int(ran[1]) if ran else 0
        if group.returncode or not ran:
            good = False
            print(said[said.find('=' * 70):] if '=' * 70 in said else said)
    print(f'{count} tests, ' + ('all good' if good else 'NOT all good'))
    sys.exit(not good)


if __name__ == '__main__':
    main()
