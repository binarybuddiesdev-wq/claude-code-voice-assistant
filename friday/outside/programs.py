"""Starts other programs: the assistant's own parts, which always go through run.py with `python -I`, and the few that Python and Windows bring along.
Always as a list and never through a shell, so that no word in it can become a command."""
import os
import subprocess

from friday.outside import state
from friday.outside.window import system_program
from friday.rules import shells

NOTHING = {'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}
ALONE = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP   # it goes on when this program ends
UNSEEN = subprocess.CREATE_NO_WINDOW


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
