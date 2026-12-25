"""A key that makes the assistant listen, beside its name. It is off until you switch it on and choose the key yourself.

Windows itself tells the assistant when this one key was pressed (RegisterHotKey), so nothing here can see what else you type. The key does what a call does and no more: it says nothing about who
speaks, so the voice check, the open question and the right window count as always. While the assistant is paused or off, the key belongs to the other programs again."""
import ctypes
import re
import time
from ctypes import wintypes

from friday.outside import state, window
from friday.rules import settings

SUGGESTED = 'Ctrl+Alt+T'   # T as in talk; hardly any program uses it
CTRL, ALT, SHIFT = 'Ctrl', 'Alt', 'Shift'
_HELD = {ALT: 0x1, CTRL: 0x2, SHIFT: 0x4}   # as RegisterHotKey counts them
ONCE = 0x4000           # a key that is held down counts once
WM_HOTKEY, NUMBER, REMOVE = 0x0312, 1, 1
ALONE = {**{f'F{number}': 0x6F + number for number in range(1, 25) if number != 12}, 'Insert': 0x2D, 'ScrollLock': 0x91, 'Pause': 0x13}   # Windows keeps F12 for itself
TOGETHER = {**{chr(code): code for code in range(0x41, 0x5B)}, 'Home': 0x24, 'End': 0x23, 'PageUp': 0x21, 'PageDown': 0x22}
CODES = {**ALONE, **TOGETHER}
MODIFIERS = 0x10, 0x11, 0x12, 0x5B, 0x5C   # Shift, Ctrl, Alt and the two Windows keys
LET_GO, FRESH = 5, 4    # seconds: held for longer it was not meant; not used for so long, it is forgotten
AGAIN = 10              # seconds until a key that another program has is asked for once more
LOOK = 0.03

window.user32.RegisterHotKey.argtypes = wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT
window.user32.UnregisterHotKey.argtypes = wintypes.HWND, ctypes.c_int
window.user32.PeekMessageW.argtypes = ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT


def parsed(keys):
    """(what is held, the key) or None: 'Ctrl+Alt+T' is ({'Ctrl', 'Alt'}, 'T')."""
    if not isinstance(keys, str) or not re.fullmatch(settings.TALK_KEY, keys):
        return None
    *held, key = keys.split('+')
    return (frozenset(held), key) if key in CODES and len(set(held)) == len(held) else None


def in_order(keys):
    """The same key is always written in the same way."""
    held, key = parsed(keys)
    return '+'.join([name for name in (CTRL, ALT, SHIFT) if name in held] + [key])


def problem(keys):
    """Why this one cannot be used, or None. Whatever you type with, and whatever answers a question of Claude Code, must stay what it is."""
    found = parsed(keys)
    if not found:
        return 'That key has a task of its own. Take a letter with Ctrl+Alt or Ctrl+Shift, or one of F1 to F11.'
    held, key = found
    if ALT in held and CTRL not in held:   # Alt by itself opens the menu of a window, and the Space that starts the recording would open it
        return 'Alt works only together with Ctrl.'
    if key == 'Pause' and held:   # Windows makes another key of it
        return 'Pause works only by itself.'
    if key in TOGETHER and not (CTRL in held and len(held) > 1):
        return f'{key} is needed for other things. Take it with Ctrl+Alt or Ctrl+Shift.'
    return None


def _take(keys):
    held, key = parsed(keys)
    return bool(window.user32.RegisterHotKey(None, NUMBER, sum(_HELD[name] for name in held) | ONCE, CODES[key]))


def _give_back():
    window.user32.UnregisterHotKey(None, NUMBER)


def is_free(keys):
    """Asks Windows, by taking it for a moment."""
    if not _take(keys):
        return False
    _give_back()
    return True


def choose(keys):
    """Saves it and switches it on. Returns the words to show when that is not possible."""
    if wrong := problem(keys):
        return wrong
    keys, config = in_order(keys), state.load_config()
    held_by_us = config['by_key'] and config['talk_key'] == keys and state.is_running() and not state.KEY_TAKEN.exists()
    if not held_by_us and not is_free(keys):
        return f'{keys} is used by another program. Take another one.'
    state.save_config(by_key=True, talk_key=keys)
    return None


def chosen(config):
    """The key that should work now, or ''."""
    keys = config['talk_key'] if config['by_key'] else ''
    return '' if not keys or problem(keys) or state.PAUSED.exists() else keys


class KeyToTalk:
    def __init__(self):
        self.held, self.pressed_at, self.ask_again, self.missing = '', 0.0, 0.0, None

    @property
    def code(self):
        """The number of the key that is held for you, or None."""
        return CODES[parsed(self.held)[1]] if self.held else None

    def pressed(self):
        """Whether you pressed it a moment ago. It counts until `done`."""
        return bool(self.pressed_at) and time.monotonic() - self.pressed_at < FRESH

    def done(self):
        self.pressed_at = 0.0

    def watch(self, wanted):
        """Runs all the time, in one thread: Windows tells only the one that asked for the key. `wanted` gives the key that should work now."""
        failed = None
        while True:
            try:
                self.look(wanted())
            except Exception as error:
                if failed != repr(error):   # not the same line thirty times a second
                    failed = repr(error)
                    state.log(f'the key to talk failed: {failed}')
            time.sleep(LOOK)

    def look(self, keys):
        if keys != self.held and (keys != self.missing or time.monotonic() > self.ask_again):
            self.change(keys)
        if self.came() and self.was_let_go():
            self.pressed_at = time.monotonic()

    def change(self, keys):
        if self.held:
            _give_back()
        self.held = ''
        self.done()
        window.NOT_TYPING.clear()
        if not keys:
            self.missing = None
        elif _take(keys):
            self.held, self.missing = keys, None
            window.NOT_TYPING.add(self.code)
        else:
            if self.missing != keys:
                state.log('the key to talk is used by another program')
            self.missing, self.ask_again = keys, time.monotonic() + AGAIN
        if self.missing:
            state.write_atomic(state.KEY_TAKEN, '')
        elif state.KEY_TAKEN.exists():
            state.remove(state.KEY_TAKEN)

    def came(self):
        message, found = wintypes.MSG(), False
        while window.user32.PeekMessageW(ctypes.byref(message), None, WM_HOTKEY, WM_HOTKEY, REMOVE):
            found = True
        return found and bool(self.held)

    def was_let_go(self):
        """With Ctrl and Alt still down, the Space that starts the recording would be another key: Ctrl+Alt+Space."""
        until = time.monotonic() + LET_GO
        while any(window.user32.GetAsyncKeyState(key) & 0x8000 for key in (*MODIFIERS, self.code)):
            if time.monotonic() > until:
                state.log('the key to talk was held down; nothing was done')
                return False
            time.sleep(0.02)
        return True
