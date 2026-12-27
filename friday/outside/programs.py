"""Starts other programs: the assistant's own parts, which always go through run.py with `python -I`, and the few that Python and Windows bring along.
Always as a list and never through a shell, so that no word in it can become a command."""
import os
import re
import subprocess
import winreg
from pathlib import Path

from friday.outside import state
from friday.outside.window import system_program
from friday.rules import shells

NOTHING = {'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}
ALONE = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP   # it goes on when this program ends
UNSEEN = subprocess.CREATE_NO_WINDOW


def visual_studio():
    """(the name of its folder, such as 2022, and the folder with its tools) of the newest Visual Studio, or ('', ''). Only looked for where its installer puts it: nobody without the rights of an administrator can write there."""
    found = []
    for place in {os.environ.get(part, '') for part in ('ProgramFiles', 'ProgramFiles(x86)')}:
        if shells.folder(place):
            for tools in Path(place, 'Microsoft Visual Studio').glob('*/*/Common7/Tools'):
                year, edition = tools.parts[-4:-2]
                if shells.studio_number(year) and re.fullmatch('[A-Za-z0-9]+', edition) and all((tools / file).is_file() for file in ('VsDevCmd.bat', 'Microsoft.VisualStudio.DevShell.dll')):
                    found.append((shells.studio_number(year), edition != 'BuildTools', year, str(tools)))   # the whole one rather than only its tools
    return max(found)[2:] if found else ('', '')


PACKAGES = r'Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\Repository\Packages'
ICONS = {'powershell': '{61c54bbd-c2c6-5271-96e7-009a87ff44bf}', 'cmd': '{0caa0dad-35be-5f56-a8ff-afceeeaa6101}', 'vs-cmd': 'vs-cmd', 'vs-powershell': 'vs-powershell'}   # as Windows Terminal calls them


def shell_icons():
    """{shell: the file with its icon} from Windows Terminal, or {}. Its folder cannot be listed, so Windows is asked where it is. Only read, and only where Windows keeps its apps: nobody else can write there."""
    apps = os.path.normcase(os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'WindowsApps', ''))
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, PACKAGES) as key:
            for name in (winreg.EnumKey(key, i) for i in range(winreg.QueryInfoKey(key)[0])):
                if name.startswith('Microsoft.WindowsTerminal_'):
                    with winreg.OpenKey(key, name) as package:
                        folder = winreg.QueryValueEx(package, 'PackageRootFolder')[0]
                    if os.path.normcase(os.path.normpath(folder)).startswith(apps):
                        return {shell: Path(folder, 'ProfileIcons', f'{icon}.scale-200.png') for shell, icon in ICONS.items()}
    except OSError:
        pass   # not there: the page draws its own
    return {}


def begin(part, *arguments, given=None, lasting=False):
    """Starts a part in the background and does not wait. Its folder is the assistant's, or it would hold on to your project's. `given`: bytes that it reads; other programs cannot see them, as they could a command line. `lasting`: see state.python."""
    helper = subprocess.Popen(state.python(part, *arguments, window=True, lasting=lasting), cwd=state.ROOT, close_fds=True, stdin=subprocess.DEVNULL if given is None else subprocess.PIPE, creationflags=ALONE, **NOTHING)
    if given is not None:
        with helper.stdin as pipe:
            pipe.write(given)


def begin_window(*arguments):
    """The widget, or with 'open' the large window. Returns the program, to see whether it is still there."""
    return subprocess.Popen(state.python('app', *arguments, window=True), cwd=state.ROOT, close_fds=True)


def begin_in_terminal(*command):
    """A `friday` command in a text window of its own, where you can type something that nobody else sees."""
    subprocess.Popen(state.python('command', *command), cwd=state.ROOT, close_fds=True, creationflags=subprocess.CREATE_NEW_CONSOLE)


def begin_from(command, folder):
    """A program that is not one of the parts, and goes on alone."""
    subprocess.Popen(command, cwd=folder, close_fds=True, stdin=subprocess.DEVNULL, creationflags=UNSEEN | subprocess.CREATE_NEW_PROCESS_GROUP, **NOTHING)


def answer_of(*command, seconds):
    """What a `friday` command prints."""
    try:
        return subprocess.run(state.python('command', *command), stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8', timeout=seconds, check=False, creationflags=UNSEEN).stdout
    except subprocess.TimeoutExpired:
        raise TimeoutError('it did not finish in time') from None


def follow(command, each):
    """Runs a `friday` command and hands on every line at once; with FRIDAY_STEPS it writes them for a program, see ui/cli.py. Returns whether all went well."""
    line = state.python('command', *command)
    with subprocess.Popen([line[0], '-u', *line[1:]], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace', creationflags=UNSEEN, env={**os.environ, 'FRIDAY_STEPS': '1'}) as process:
        for text in process.stdout:
            each(text)
    return process.returncode == 0


def went_well(command, seconds):
    """Runs something to its end, unseen."""
    try:
        return subprocess.run(command, cwd=state.ROOT, stdin=subprocess.DEVNULL, capture_output=True, timeout=seconds, check=False, creationflags=UNSEEN).returncode == 0
    except subprocess.TimeoutExpired:
        raise TimeoutError('it did not finish in time') from None


def only_you_may_change(folder):
    """Folders outside your user folder can be changed by every account on the computer."""
    user = f'{os.environ["USERDOMAIN"]}\\{os.environ["USERNAME"]}'
    return went_well([system_program('icacls.exe'), str(folder), '/inheritance:r', '/grant:r', f'{user}:(OI)(CI)F', '*S-1-5-18:(OI)(CI)F', '*S-1-5-32-544:(OI)(CI)F', '/Q'], 600)


def open_address(address):
    """In your own browser. Returns whether it was an address: Windows would start a file or a program here as well."""
    good = shells.address(address)
    if good:
        os.startfile(good)   # noqa: S606  only http and https come through `address`
    return bool(good)
