"""Claude Code in a terminal of the app: which one you look at, and how keys get there. They go to that terminal by its number and not to whatever is in front, so it works behind other windows, too.
Every key asks first whether Claude Code is still running there: without it your words would be commands for PowerShell."""
import json
import time

from friday.outside import box, keeper, state, window
from friday.rules import shells

SHOWN = keeper.FOLDER / 'shown.json'   # written by the app: which terminal is on its page
KEYS = {window.VK_SPACE: ' ', window.VK_ESCAPE: '\x1b', window.VK_RETURN: '\r'}
SEND_NOW = '\x18\x13'   # Ctrl+X Ctrl+S
AT_ONCE, PAUSE = 25, 0.02   # letters; a program can lose some when they all come at once


def shown():
    """What the app wrote last about its page, or {}."""
    try:
        said = json.loads(state.patiently(SHOWN.read_text, encoding='utf-8'))
        return said if isinstance(said, dict) and keeper.NUMBER.fullmatch(str(said['id'])) else {}
    except (OSError, ValueError, KeyError):
        return {}


def looked_at():
    """The number of the terminal in front of you, '' when that page has none, or None when you look at something else."""
    try:
        shown = json.loads(state.patiently(SHOWN.read_text, encoding='utf-8'))
        if shown['page'] is not True or window.front_program() != int(shown['app']):
            return None
        return shown['id'] if keeper.NUMBER.fullmatch(shown['id']) else ''
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _shell(number):
    """The number of the program that was started in this terminal, or 0."""
    try:
        return keeper.ask(number, 'facts')['pid'] if keeper.alive(number) else 0
    except (OSError, KeyError):
        return 0


def claude(number):
    """The Claude Code that runs there, or 0."""
    shell = _shell(number)
    return shells.claude_in(window.processes(), shell) if shell else 0


def any_with_claude():
    """One of the terminals in which Claude Code runs, or None."""
    return next((file.stem for file in sorted(keeper.FOLDER.glob('*.door'), key=lambda file: file.name) if keeper.NUMBER.fullmatch(file.stem) and claude(file.stem)), None)


def belongs_to(number, program):
    """Whether this program was started, by whatever steps, in this terminal."""
    shell = _shell(number)
    return bool(shell) and shells.below(window.processes(), program, shell)


def holds(number, asking):
    """Whether this Claude Code runs there. When that cannot be told, it may."""
    programs, shell = window.processes(), _shell(number)
    return not asking or asking not in programs or not shell or shells.below(programs, asking, shell)


def _type(number, keys):
    try:
        if not claude(number):
            return False
        keeper.ask(number, 'type', text=keys)
        return True
    except OSError as error:
        state.log(f'a terminal of the app did not take a key: {type(error).__name__}')
        return False


def press(number, key):
    return _type(number, KEYS[key])


def send_now(number):
    return _type(number, SEND_NOW)


def write(number, text):
    """Your words, only into the input box of Claude Code. It must be seen on the screen: beside a question every letter would be an answer."""
    if not box.is_there(claude(number)):
        return False
    text = ''.join(letter for letter in text if letter.isprintable())
    for place in range(0, len(text), AT_ONCE):
        if place and any(state.question_owner(mark) in (0, claude(number)) for mark in state.open_questions()):   # it came meanwhile, and a 1 in your words would be a yes
            return False
        if not _type(number, text[place:place + AT_ONCE]):
            return False
        time.sleep(PAUSE)
    return True
