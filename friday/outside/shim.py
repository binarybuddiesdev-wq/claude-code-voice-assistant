"""The `friday` command: a small program, made by the same tool that pip uses for its commands.

It is not a .cmd file, because Windows reads the words given to one as a command line of its own: in `friday heard "R&calc" "x"` it would start calc."""
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

from friday.outside import state
from friday.rules.refusal import Refused

# A copy that is only for trying something out must not touch your real command.
FOLDER = (state.HOME if os.environ.get('FRIDAY_HOME') else Path.home() / '.local') / 'bin'
SHIM = FOLDER / 'friday.exe'
BEFORE = FOLDER / 'friday.cmd', FOLDER / 'friday'   # what it was until December 2026
MARK = 'friday-voice'
START = f'# {MARK}\nimport runpy\nimport sys\nRUN = {{run!r}}\nsys.argv = [RUN, "command", *sys.argv[1:]]\nrunpy.run_path(RUN, run_name="__main__")\n'


def _content(file):
    """(the starter with the place of its Python, the lines it runs), or None when it is not such a program."""
    try:
        with zipfile.ZipFile(file) as inside:
            return file.read_bytes()[:inside.infolist()[0].header_offset], inside.read('__main__.py').decode('utf-8')
    except (OSError, ValueError, KeyError, IndexError, zipfile.BadZipFile):
        return None


def _ours(file):
    if file.suffix == '.exe':
        content = _content(file)
        return bool(content) and MARK in content[1]
    return MARK in file.read_text(encoding='utf-8', errors='replace')


def _make(folder):
    from distlib.scripts import ScriptMaker
    maker = ScriptMaker(None, str(folder), add_launchers=True)
    maker.executable = str(Path(sys.executable).with_name('python.exe'))
    maker.variants = {''}
    maker.script_template = START.format(run=str(state.ROOT / 'friday' / 'run.py')).replace('%', '%%')
    [made] = [Path(file) for file in maker.make('friday = friday.cli:main', {'interpreter_args': ['-I', '-X', 'utf8']}) if file.endswith('.exe')]
    return made


def _take_away(file):
    """Windows does not delete a program that runs, such as the one that started this, but lets it move: to the folder that Windows cleans up."""
    try:
        file.unlink(missing_ok=True)
    except PermissionError:
        os.replace(file, Path(tempfile.mkdtemp(prefix='friday-old-')) / file.name)


def add():
    """Returns whether terminals that are open now do not know the command yet."""
    for file in (SHIM, *BEFORE):
        if file.exists() and not _ours(file):
            raise Refused(f'{file} belongs to another program; I left it alone.')
    FOLDER.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=FOLDER) as place:
        made = _make(Path(place))
        if _content(made) != _content(SHIM):
            _take_away(SHIM)
            os.replace(made, SHIM)
    for file in BEFORE:
        file.unlink(missing_ok=True)
    return not os.environ.get('FRIDAY_HOME') and _path(with_us=True)


def remove():
    for file in (SHIM, *BEFORE):
        if file.exists() and _ours(file):
            _take_away(file)
    if FOLDER.is_dir() and not any(FOLDER.iterdir()):   # Claude Code and others keep their commands here, too
        FOLDER.rmdir()
        if not os.environ.get('FRIDAY_HOME'):
            _path(with_us=False)


def _path(with_us):
    """Puts the folder into the PATH of your Windows account, or takes it out. True when something had to be changed."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment', 0, winreg.KEY_ALL_ACCESS) as key:
        try:
            current, kind = winreg.QueryValueEx(key, 'Path')
        except FileNotFoundError:
            current, kind = '', winreg.REG_EXPAND_SZ
        new = changed_path(current, str(FOLDER), with_us)
        if new == current:
            return False
        winreg.SetValueEx(key, 'Path', 0, kind, new)
    return True


def changed_path(current, folder, with_us):
    parts = [part for part in current.split(os.pathsep) if part]
    here = [part for part in parts if re.sub(r'[\\/]+$', '', os.path.expandvars(part)).lower() == folder.lower()]
    if bool(here) == with_us:
        return current
    return os.pathsep.join([*parts, folder] if with_us else [part for part in parts if part not in here])


if __name__ == '__main__':   # install.cmd --files-only: a command from before is renewed, but none is added
    if any(file.exists() for file in (SHIM, *BEFORE)):
        add()
