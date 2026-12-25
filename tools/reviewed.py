"""No push of code without a finished security review: .githooks/pre-push runs this file, and git stops the push when it says no.
After the commit: venv\\Scripts\\python tools\\reviewed.py. It looks up what Anthropic's plugin security-guidance found in the commit, and notes that the review is done.
    --answered "what was fixed, or why it is none"    when the plugin found something
    --by-hand "what was looked at"                    when there is no plugin here: after the whole of the skill friday-security"""
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = Path.home() / '.claude' / 'security' / 'log.txt'   # of the plugin; it holds no code
HARMLESS = re.compile(r'(README|CHANGELOG|CONTRIBUTING|SECURITY)\.md|docs/(HISTORY|USAGE|HOW-IT-WORKS|PRIVACY-AND-SECURITY)\.md|docs/images/[\w-]+\.(jpg|png)')   # only these: Claude carries out what stands in the other guides
STARTED = '0484145~1'   # what was public before this lock was there
LONGEST = 15 * 60       # seconds; a review that began earlier and never ended broke off
CLEAN, FOUND, NOT_YET = 'nothing found', 'something found', 'not finished'


def git(*words):
    return subprocess.run(['git', *words], cwd=ROOT, capture_output=True, encoding='utf-8', errors='replace', check=True).stdout.strip()   # noqa: S607  git has no fixed place


def notes():
    return Path(ROOT, git('rev-parse', '--git-path', 'friday-reviewed'))


def known():
    try:
        return {line.split(' ', 1)[0] for line in notes().read_text(encoding='utf-8').splitlines()}
    except FileNotFoundError:
        return set()


BEGINS = re.compile(r'Commit review: .*(fresh unreviewed commit|detected git commit)')


def seconds(line):
    found = re.match(r'\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)', line)
    return datetime.fromisoformat(found[1]).timestamp() if found else 0


def still_open(before, mine):
    """Whether the review of an earlier commit may not have been over yet: its result would look like that of this one."""
    going_on = 0
    for line in before:
        if 'sha(s) resolved' in line and seconds(mine) - seconds(line) < LONGEST:
            going_on += 1
        elif 'Review usage: review=commit' in line:
            going_on = max(0, going_on - 1)
    return going_on > 0


def result(commit, log):
    """What the plugin says about this commit. It names the commit when it begins, and the end of a review is the first one behind that."""
    lines = log.splitlines()
    begun = [at for at, line in enumerate(lines) if 'Commit review' in line and commit[:12] in line]
    if not begun or still_open(lines[:begun[-1]], lines[begun[-1]]):
        return NOT_YET
    for line in lines[begun[-1] + 1:]:
        if BEGINS.search(line):   # another commit: from here on nobody knows whose result it is
            return NOT_YET
        if line.endswith('Commit review: no security issues found'):
            return CLEAN
        if 'Review usage: review=commit' in line:   # with nothing found the line above comes first
            return FOUND
    return NOT_YET


def with_code(commits):
    """Those that change more than guides and pictures."""
    return [commit for commit in commits if not all(HARMLESS.fullmatch(file) for file in git('-c', 'core.quotePath=false', 'show', '-m', '--no-renames', '--name-only', '--format=', commit).splitlines())]


def new_for(place, commit):
    """The commits that this place does not have. That another place has them says nothing: somebody else's may never have been looked at."""
    old = [f'--remotes={place}', *(name for name in (STARTED,) if exists(name))]
    return git('rev-list', commit, '--not', *old).splitlines()


def exists(commit):
    try:
        return bool(git('rev-parse', '--verify', '--quiet', f'{commit}^{{commit}}'))
    except subprocess.CalledProcessError:
        return False


def going_out(told, place):
    """The commits of a push. Git tells for each branch: name here, commit here, name there, commit there."""
    found = []
    for line in told.splitlines():
        commit = line.split()[1]
        if commit.strip('0'):   # only noughts: a branch is deleted
            found += new_for(place, commit)
    return with_code(dict.fromkeys(found))


def before_push(told, place):
    missing = [commit for commit in going_out(told, place) if commit not in known()]
    if missing:
        sys.exit('NOT PUSHED: no finished security review of ' + ', '.join(git('log', '-1', '--format=%h "%s"', commit) for commit in missing) + '.\n'
                 'About two minutes after the commit: venv\\Scripts\\python tools\\reviewed.py. How it goes on is in .claude/skills/friday-security, section 6.')


def note(commit, how):
    with notes().open('a', encoding='utf-8') as file:
        file.write(f'{commit} {" ".join(how.split())}\n')
    print(f'{commit[:7]}: {how}. It may be pushed.')


def main(words):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if words[:1] == ['--before-push']:
        return before_push(sys.stdin.read(), words[1])
    way, why = (words + ['', ''])[:2]
    if len(words) not in (0, 2) or way not in ('', '--answered', '--by-hand') or words and len(why.split()) < 4:
        sys.exit(__doc__)
    log = LOG.read_text(encoding='utf-8', errors='replace') if LOG.exists() else ''
    waiting = []
    for commit in with_code(new_for('origin', 'HEAD')):
        said = result(commit, log)
        if commit in known():
            continue
        if said == CLEAN:
            note(commit, 'the plugin found nothing')
        elif said == FOUND and way == '--answered' or said == NOT_YET and way == '--by-hand':
            note(commit, f'{way[2:]}: {why}')
        else:
            waiting.append(f'{commit[:7]}: {said}')
    if waiting:
        sys.exit('\n'.join(waiting))


if __name__ == '__main__':
    os.environ.pop('GIT_DIR', None)
    main(sys.argv[1:])
