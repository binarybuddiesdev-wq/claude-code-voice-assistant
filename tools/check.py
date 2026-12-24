"""Everything that has to be right before a commit: venv\\Scripts\\python tools\\check.py. The code checker and all tests, at the same time.
With --quick only the code checker and the rules of tests/test_rules.py, in a few seconds. GitHub and .githooks/pre-commit run this same file."""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if not importlib.util.find_spec('ruff'):
        sys.exit('The code checker is missing. Get it with: venv\\Scripts\\python -m pip install --require-hashes -r tools\\requirements.txt')
    checks = {'code': ['-m', 'ruff', 'check', '--quiet', '--no-cache', '.'],
              'rules': ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_rules.py']}
    if '--quick' not in sys.argv[1:]:
        checks['tests'] = ['tools/run_tests.py']
        del checks['rules']   # they are among the tests
    running = {name: subprocess.Popen([sys.executable, *command], cwd=ROOT, encoding='utf-8', errors='replace', stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                      env={**os.environ, 'PYTHONUTF8': '1'}) for name, command in checks.items()}
    good = True
    for name, check in running.items():
        said = check.communicate()[0].strip()
        good = good and check.returncode == 0
        print(f'{name}: ' + ('good' if check.returncode == 0 else 'NOT good'))
        if check.returncode or name == 'tests':
            print(said)
    sys.exit(not good)


if __name__ == '__main__':
    main()
