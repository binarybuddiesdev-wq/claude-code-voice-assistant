"""What changed in a project since its last commit, as Git sees it. The app looks by itself, in whatever folder is open, so the project's own Git settings must not count: they can name programs that Git then starts
(filters, fsmonitor, external diffs). Git is therefore given a settings folder of our own, and of the project only its list of files and its store."""
import os
import re
import subprocess
import time
from pathlib import Path

from friday.outside import state
from friday.rules import shells

SECONDS, LARGEST, MOST_NEW = 8, 3_000_000, 200_000   # for one look; bytes of all changes; bytes of a file that is new
EMPTY = '4b825dc642cb6eb9a060e54bf8d69288fbee4904'   # what Git calls a project without any commit
WITHOUT = '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=NUL', '-c', 'core.quotePath=false', '-c', 'core.untrackedCache=false', '-c', 'filter.lfs.process=', '-c', 'filter.lfs.clean=', '-c', 'filter.lfs.required=false'   # Git LFS is in the settings of many computers, and a project can choose it
ELSEWHERE = 'I cannot look into the Git folder of this project.'
TOO_MANY, PATIENCE = 'This project has too many folders to compare them here.', 4   # seconds
_looked_through = {}   # {project: (until when that counts, whether it had too many)}
DEEPEST = 5   # stores that name one another; Git itself follows no more


class NotKnown(Exception):
    """With words for you: why nothing can be compared."""


def git():
    """Git itself with its full folder. Never one that lies in the project."""
    places = [Path(os.environ.get(part, 'C:/'), rest) for part, rest in (('ProgramFiles', 'Git/cmd'), ('LocalAppData', 'Programs/Git/cmd'))] + [Path(part) for part in os.environ.get('PATH', '').split(os.pathsep) if shells.folder(part)]
    return next((str(place / 'git.exe') for place in places if (place / 'git.exe').is_file()), '')


def _local(path):
    """Only on a drive of this computer: see shells.folder."""
    if not (good := shells.folder(os.path.normpath(path))):
        raise NotKnown(ELSEWHERE)
    return Path(good)


def _leads_to(mark):
    """(the Git folder, the one that holds its commits) of what is called .git in a folder, or None when that is nothing for Git."""
    if mark.is_symlink():
        raise NotKnown(ELSEWHERE)
    if mark.is_dir():
        own = _local(mark)
    else:   # a second working folder of the same project, or a project inside of another one
        text = mark.read_text(encoding='utf-8', errors='replace')[:1000]
        if not text.startswith('gitdir:'):
            return None
        own = _local(mark.parent / text[7:].strip())
    shared = own / 'commondir'
    return own, _local(own / shared.read_text(encoding='utf-8', errors='replace')[:1000].strip()) if shared.is_file() else own


def _store(folder):
    """(the top folder of the project, its Git folder, the one that holds its commits)"""
    for top in (folder, *folder.parents):
        if os.path.lexists(top / '.git'):
            if found := _leads_to(top / '.git'):
                return top, *found
            break
    raise NotKnown('This folder is not under Git, so I have nothing to compare it with.')


def _nothing_leads_away(top):
    """Git also opens each project that lies inside of this one, and goes where its .git points. So all of them are looked at before. In a very large folder that takes seconds, so there it is done less often."""
    began = time.monotonic()
    until, too_many = _looked_through.get(top, (0, False))
    if began < until and too_many:
        raise NotKnown(TOO_MANY)
    if began < until:
        return
    waiting = [top]
    while waiting:
        if time.monotonic() - began > PATIENCE:
            _looked_through[top] = time.monotonic() + 60, True
            raise NotKnown(TOO_MANY)
        try:
            inside = list(os.scandir(waiting.pop()))
        except PermissionError:   # Git cannot open it either
            continue
        for one in inside:
            if one.name.lower() == '.git':
                _leads_to(Path(one.path))
            elif one.is_dir(follow_symlinks=False) and not one.is_junction():
                waiting.append(one.path)
    now = time.monotonic()
    _looked_through[top] = now + 10 * (now - began), False


def _last_commit(own, shared):
    head = (own / 'HEAD').read_text(encoding='utf-8', errors='replace')[:1000].strip()
    if re.fullmatch('[0-9a-f]{40}', head):
        return head
    name = head.removeprefix('ref: ')
    if not re.fullmatch(r'refs/heads/[^\x00-\x20\x7f~^:?*\[\\]{1,200}', name) or '..' in name:
        raise NotKnown('I cannot read which commit this project is at.')
    for place in (own, shared):
        if (place / name).is_file():
            found = (place / name).read_text(encoding='utf-8', errors='replace').strip()
            return found if re.fullmatch('[0-9a-f]{40}', found) else EMPTY
    packed = shared / 'packed-refs'
    known = re.search(rf'^([0-9a-f]{{40}}) {re.escape(name)}$', packed.read_text(encoding='utf-8', errors='replace'), re.MULTILINE) if packed.is_file() else None
    return known[1] if known else EMPTY


def _settings():
    """A Git folder of our own in which nothing is set."""
    ours = state.HOME / 'terminals' / 'git'
    if not (ours / 'config').exists():
        for part in ('objects', 'refs'):
            (ours / part).mkdir(parents=True, exist_ok=True)
        state.write_atomic(ours / 'HEAD', 'ref: refs/heads/none\n')
        state.write_atomic(ours / 'config', '[core]\n\trepositoryformatversion = 0\n\tbare = false\n')
    return ours


def _only_here(store, deep=0):
    """A store can name others in which commits lie, and those name others again. Git opens every one of them."""
    more = store / 'info' / 'alternates'
    if not more.exists():
        return
    if deep >= DEEPEST:
        raise NotKnown(ELSEWHERE)
    for line in more.read_text(encoding='utf-8', errors='replace').splitlines():
        _only_here(_local(line if os.path.isabs(line) else store / line), deep + 1)


def _asked(program, top, own, shared, *what):
    _only_here(shared / 'objects')
    environment = {name: value for name, value in os.environ.items() if not name.upper().startswith('GIT_')}
    environment |= {'GIT_DIR': str(_settings()), 'GIT_WORK_TREE': str(top), 'GIT_INDEX_FILE': str(own / 'index'), 'GIT_OBJECT_DIRECTORY': str(shared / 'objects'), 'GIT_OPTIONAL_LOCKS': '0', 'GIT_TERMINAL_PROMPT': '0', 'GIT_NO_LAZY_FETCH': '1'}
    try:
        done = subprocess.run([program, *WITHOUT, *what], cwd=top, env=environment, stdin=subprocess.DEVNULL, capture_output=True, timeout=SECONDS, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise NotKnown('Git took too long here.' if isinstance(error, subprocess.TimeoutExpired) else 'Git could not be started.') from None
    if done.returncode:
        raise NotKnown('Git could not compare this folder.')
    return done.stdout[:LARGEST].decode('utf-8', 'replace')


def _text_of(file):
    """'' for what is no text, a link, or too large."""
    if file.is_symlink() or file.is_junction() or not file.is_file() or file.stat().st_size > MOST_NEW:
        return ''
    data = file.read_bytes()
    return '' if b'\0' in data[:8000] else data.decode('utf-8', 'replace')


def since_last_commit(folder):
    """[{file, new, lines, more}], see shells.changes. Raises NotKnown with the reason."""
    if not (program := git()):
        raise NotKnown('Git is not on this computer, so I have nothing to compare with.')
    try:
        top, own, shared = _store(_local(folder))
        _nothing_leads_away(top)
        found = shells.changes(_asked(program, top, own, shared, 'diff', '--no-ext-diff', '--no-textconv', '--no-color', '--no-renames', '--ignore-submodules=all', '--src-prefix=a/', '--dst-prefix=b/', '-U2', _last_commit(own, shared), '--'))
        new = _asked(program, top, own, shared, 'ls-files', '--others', '--exclude-standard', '-z').split('\0')
        for name in [name for name in new if name and not name.endswith('/')][:shells.MOST_FILES - len(found)]:
            found.append(shells.new_file(name, _text_of(top / name)))
    except OSError:
        raise NotKnown('I cannot read this folder at the moment.') from None
    return found
