"""What changed in a project since its last commit, as Git sees it. The app looks by itself, in whatever folder is open, so the project's own Git settings must not count: they can name programs that Git then starts
(filters, fsmonitor, external diffs). Git is therefore given a settings folder of our own, and of the project only its list of files and its store."""
import contextlib
import os
import re
import secrets
import shutil
import subprocess
import time
from pathlib import Path, PureWindowsPath

from friday.outside import state
from friday.rules import shells

SECONDS, LARGEST, MOST_NEW = 8, 3_000_000, 200_000   # for one look; bytes of all changes; bytes of a file that is new
EMPTY = '4b825dc642cb6eb9a060e54bf8d69288fbee4904'   # what Git calls a project without any commit
WITHOUT = '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=NUL', '-c', 'core.quotePath=false', '-c', 'core.untrackedCache=false', '-c', 'filter.lfs.process=', '-c', 'filter.lfs.clean=', '-c', 'filter.lfs.required=false'   # Git LFS is in the settings of many computers, and a project can choose it
ELSEWHERE = 'I cannot look into the Git folder of this project.'
PATIENCE, REST = 4, 60   # seconds to look through all folders; until it is tried again when that was not enough
MOST_LINKS = 20      # one behind the other
_last = {}           # {project: (until when it is shown again, what was found or None for too many)}
DEEPEST = 5   # stores that name one another; Git itself follows no more


class NotKnown(Exception):
    """With words for you: why nothing can be compared."""


class TooMany(NotKnown):
    """Looking through all folders took too long."""


def git():
    """Git itself with its full folder. Never one that lies in the project."""
    places = [Path(os.environ.get(part, 'C:/'), rest) for part, rest in (('ProgramFiles', 'Git/cmd'), ('LocalAppData', 'Programs/Git/cmd'))] + [Path(part) for part in os.environ.get('PATH', '').split(os.pathsep) if shells.folder(part)]
    return next((str(place / 'git.exe') for place in places if (place / 'git.exe').is_file()), '')


def _linked(path):
    return os.path.islink(path) or os.path.isjunction(path)


def _local(path, steps=0):
    """The real place of it, only on a drive of this computer: see shells.folder. Step by step from the drive on, because only looking at something behind a link already goes where the link leads."""
    path = str(PureWindowsPath(os.path.normpath(path)))
    if shells.folder(path) != path or steps > MOST_LINKS:   # one that has to be tidied first would be another one for Git
        raise NotKnown(ELSEWHERE)
    here, *parts = Path(path).parts
    here = Path(here)
    for at, part in enumerate(parts):
        here /= part
        if _linked(here):
            aim = os.readlink(here)
            if aim.startswith('\\\\'):
                if not re.match(r'\\\\\?\\[A-Za-z]:\\', aim):
                    raise NotKnown(ELSEWHERE)
                aim = aim[4:]
            return _local(Path(here.parent, aim, *parts[at + 1:]), steps + 1)
    return here


def _text(file):
    """What a file of Git says, or '' when it is not there."""
    file = _local(file)
    return file.read_bytes().decode('utf-8', 'replace') if file.is_file() else ''   # as it is: Python would make a new line of a lone \r


def _one_path(text):
    """The one path that a file of Git holds. Only the plain ways in which Git itself writes one are let through, because everything else can mean one place here and another one there:
    `C:/a/b` or `a/b`, with `..` only at the beginning, without quotation marks, signs that cannot be seen, or names that Windows would shorten."""
    path = text.rstrip('\r\n')
    rooted = re.match(r'[A-Za-z]:[\\/]', path)
    names = re.split(r'[\\/]', path[3:] if rooted else path)
    while not rooted and names and names[0] in ('.', '..'):
        names.pop(0)
    if len(path) > shells.LONGEST_PATH or not path.isprintable() or re.search('[":\ufffd]', path[2:] if rooted else path) or any(name.endswith(('.', ' ')) for name in names) or path != path.strip() or path[:1] in ('/', '\\'):
        raise NotKnown(ELSEWHERE)
    return path


def _leads_to(mark):
    """(the Git folder, the one that holds its commits) of what is called .git in a folder, or None when that is nothing for Git."""
    if _linked(mark):
        raise NotKnown(ELSEWHERE)
    own = _local(mark)
    if not own.is_dir():   # a second working folder of the same project, or a project inside of another one
        text = _text(mark)
        if not text.startswith('gitdir: '):
            return None
        own = _local(mark.parent / _one_path(text[8:]))
    shared = _one_path(_text(own / 'commondir'))
    return own, _local(own / shared) if shared else own


def _store(folder):
    """(the top folder of the project, its Git folder, the one that holds its commits)"""
    for top in (folder, *folder.parents):
        if os.path.lexists(top / '.git'):
            if found := _leads_to(top / '.git'):
                return top, *found
            break
    raise NotKnown('This folder is not under Git, so I have nothing to compare it with.')


def _stores(store, deep=0):
    """This store and those that it names: in them lie commits, too, and they name others again. Git opens every one of them."""
    if deep > DEEPEST:
        raise NotKnown(ELSEWHERE)
    found = [store]
    for line in map(_one_path, filter(None, _text(store / 'info' / 'alternates').split('\n'))):
        found += _stores(_local(line if os.path.isabs(line) else store / line), deep + 1)
    return found


def _nothing_leads_away(top, stores):
    """Git walks through the whole project, also through junctions, opens each project that lies inside of it, and goes where its .git points. So all of that is looked at before; in a Git folder itself no link is right."""
    until, waiting, seen = time.monotonic() + PATIENCE, [(top, False, False), *((store, True, False) for store in stores)], set()
    while waiting:
        if time.monotonic() > until:
            raise TooMany('This project has too many folders to compare them here.')
        folder, of_git, behind = waiting.pop()
        if (str(folder).lower(), of_git, behind) in seen:
            continue
        seen.add((str(folder).lower(), of_git, behind))
        try:
            inside = list(os.scandir(folder))
        except (PermissionError, FileNotFoundError):   # Git cannot open it either
            continue
        for one in inside:
            waiting += _further(one, of_git, behind)


def _inner(mark, behind):
    """The same as _leads_to for a project inside of this one. There Git goes on from the path as it is written, and `..` behind a link is another place then: so no link may be on the way, and behind a junction only a plain Git folder is right."""
    found = _leads_to(mark) or ()
    if behind and set(found) - {_local(mark)}:
        raise NotKnown(ELSEWHERE)
    if found and not mark.is_dir():
        written = os.path.normpath(mark.parent / _one_path(_text(mark)[8:]))
        if str(found[0]).lower() != written.lower():
            raise NotKnown(ELSEWHERE)
    return found


def _further(one, of_git, behind):
    """[(folder, whether it belongs to Git, whether it lies behind a junction)] that must be looked through because of this file or folder."""
    if of_git and (one.is_symlink() or one.is_junction()):
        raise NotKnown(ELSEWHERE)
    if one.name.lower() == '.git' and not of_git:
        return [(store, True, behind) for store in _inner(Path(one.path), behind)]
    if one.is_junction():
        return [(_local(one.path), of_git, True)]
    return [(one.path, of_git, behind)] if one.is_dir(follow_symlinks=False) else []   # Git goes through no other link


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


@contextlib.contextmanager
def _list_of_files(own):
    """A copy of the project's list of files (Git's index), so that it stays the one that was looked at."""
    copy = _settings() / f'index-{secrets.token_hex(8)}'
    try:
        if (own / 'index').is_file():
            shutil.copyfile(own / 'index', copy)
        yield copy
    finally:
        state.remove(copy)


def _only_inside(top, names):
    """Git goes to each file of that list without asking whether it lies in the project, and only looking at one on another computer sends your sign-in there."""
    good = {top}
    for name in filter(None, names):
        parts = name.split('/')
        if re.search('[\\\\:\ufffd]', name) or any(not part or part.endswith(('.', ' ')) for part in parts):
            raise NotKnown(ELSEWHERE)
        here = top
        for part in parts[:-1]:
            here /= part
            if here not in good and os.path.islink(here):
                raise NotKnown(ELSEWHERE)
            good.add(here)


def _asked(program, top, index, shared, *what):
    environment = {name: value for name, value in os.environ.items() if not name.upper().startswith('GIT_')}
    environment |= {'GIT_DIR': str(_settings()), 'GIT_WORK_TREE': str(top), 'GIT_INDEX_FILE': str(index), 'GIT_OBJECT_DIRECTORY': str(shared / 'objects'), 'GIT_OPTIONAL_LOCKS': '0', 'GIT_TERMINAL_PROMPT': '0', 'GIT_NO_LAZY_FETCH': '1'}
    try:
        done = subprocess.run([program, *WITHOUT, *what], cwd=top, env=environment, stdin=subprocess.DEVNULL, capture_output=True, timeout=SECONDS, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise NotKnown('Git took too long here.' if isinstance(error, subprocess.TimeoutExpired) else 'Git could not be started.') from None
    if done.returncode:
        raise NotKnown('Git could not compare this folder.')
    if what[0] == 'ls-files' and len(done.stdout) > LARGEST:   # a part of the list could hide something
        raise NotKnown('This project has too many files to compare them here.')
    return done.stdout[:LARGEST].decode('utf-8', 'replace')


def _text_of(file):
    """'' for what is no text, a link, or too large."""
    if file.is_symlink() or file.is_junction() or not file.is_file() or file.stat().st_size > MOST_NEW:
        return ''
    data = file.read_bytes()
    return '' if b'\0' in data[:8000] else data.decode('utf-8', 'replace')


def branch(folder):
    """The name of the branch, or '' when there is none or it is not known."""
    try:
        head = re.fullmatch(r'ref: refs/heads/([^\x00-\x1f\x7f]{1,200})', _text(_store(_local(folder))[1] / 'HEAD').rstrip('\n'))
    except (OSError, NotKnown, ValueError):
        return ''
    return head[1] if head else ''


def since_last_commit(folder):
    """[{file, new, lines, more}], see shells.changes. Raises NotKnown with the reason. Where looking takes long, the last answer is shown again for a while; Git itself never runs on the strength of an earlier look."""
    if not (program := git()):
        raise NotKnown('Git is not on this computer, so I have nothing to compare with.')
    try:
        top, own, shared = _store(_local(folder))
        began = time.monotonic()
        until, found = _last.get(top, (0, None))
        if began < until:
            if found is None:
                raise TooMany('This project has too many folders to compare them here.')
            return found
        _nothing_leads_away(top, {own, shared, *_stores(_local(shared / 'objects'))})
        took = time.monotonic() - began
        with _list_of_files(own) as index:
            _only_inside(top, _asked(program, top, index, shared, 'ls-files', '--cached', '-z').split('\0'))
            compared = _asked(program, top, index, shared, 'diff', '--no-ext-diff', '--no-textconv', '--no-color', '--no-renames', '--ignore-submodules=all', '--src-prefix=a/', '--dst-prefix=b/', '-U2', _last_commit(own, shared), '--')
            new = _asked(program, top, index, shared, 'ls-files', '--others', '--exclude-standard', '-z').split('\0')
        found = shells.changes(compared)
        for name in [name for name in new if name and not name.endswith('/')][:shells.MOST_FILES - len(found)]:
            found.append(shells.new_file(name, _text_of(top / name)))
    except TooMany:
        _last[top] = time.monotonic() + REST, None
        raise
    except OSError:
        raise NotKnown('I cannot read this folder at the moment.') from None
    _last[top] = time.monotonic() + 10 * took, found
    return found
