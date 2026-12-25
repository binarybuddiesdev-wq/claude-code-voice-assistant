"""Empties the input box of Claude Code after a message that was not passed on: Claude Code puts its text back there, where it would stick to your next message, and Space would no longer start its
voice input. Run as a program of its own: `run.py box <number of the Claude Code program>`, with the text on standard input. It reads the window's own text and presses Ctrl+U only while
the box holds nothing but that text, so it needs no window in front and takes away nothing that you wrote."""
import ctypes
import subprocess
import sys
import time
import unicodedata
from ctypes import wintypes

from friday import state

SECONDS, PAUSE = 3, 0.08       # how long to wait for the text, and after each key
MOST_KEYS = 60                 # Ctrl+U takes away one line on the screen
SHORTEST = 4                   # readable letters that are enough to recognise a part of the text
RULE, MARKS = '───', ('❯', '>')   # what Claude Code draws above and below the box, and in front of what is written
UNREADABLE = '\ufffd'          # what some terminals give to others for a Telugu or Hindi letter with a vowel sign
CONTROL, SHARED, BOTH = 8, 3, 0xC0000000   # Ctrl is held; others may use the console, too; read and write
VK_U = 0x55


class _Key(ctypes.Structure):
    _fields_ = (('down', wintypes.BOOL), ('times', wintypes.WORD), ('key', wintypes.WORD), ('scan', wintypes.WORD), ('letter', wintypes.WCHAR), ('held', wintypes.DWORD))


class _Event(ctypes.Structure):
    _fields_ = (('kind', wintypes.WORD), ('gap', wintypes.WORD), ('key', _Key))


class _Place(ctypes.Structure):
    _fields_ = (('x', ctypes.c_short), ('y', ctypes.c_short))


class _Screen(ctypes.Structure):
    _fields_ = (('size', _Place), ('cursor', _Place), ('looks', wintypes.WORD), ('left', ctypes.c_short), ('top', ctypes.c_short), ('right', ctypes.c_short), ('bottom', ctypes.c_short), ('largest', _Place))


def _windows():
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CreateFileW.argtypes = wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE
    kernel.WriteConsoleInputW.argtypes = wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p
    kernel.ReadConsoleOutputCharacterW.argtypes = wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, _Place, ctypes.c_void_p
    kernel.GetConsoleScreenBufferInfo.argtypes = wintypes.HANDLE, ctypes.c_void_p
    return kernel


class Terminal:
    """The text window in which a program runs, also behind others."""

    def __init__(self, program):
        self.kernel, self.done = _windows(), wintypes.DWORD()
        self.kernel.FreeConsole()
        if not self.kernel.AttachConsole(program):   # it has none: the panel of an editor, for example
            raise OSError(ctypes.get_last_error(), 'no console')
        self.keys, self.screen = (self.kernel.CreateFileW(name, BOTH, SHARED, None, 3, 0, None) for name in ('CONIN$', 'CONOUT$'))

    def lines(self):
        """What can be seen, from top to bottom."""
        about = _Screen()
        if not self.kernel.GetConsoleScreenBufferInfo(self.screen, ctypes.byref(about)):
            return []
        found = []
        for row in range(about.top, about.bottom + 1):
            line = ctypes.create_unicode_buffer(about.size.x + 1)
            self.kernel.ReadConsoleOutputCharacterW(self.screen, line, about.size.x, _Place(0, row), ctypes.byref(self.done))
            found.append(line.value)
        return found

    def press_control_u(self):
        for down in (1, 0):
            event = _Event(1, 0, _Key(down, 1, VK_U, 0x16, '\x15', CONTROL))
            self.kernel.WriteConsoleInputW(self.keys, ctypes.byref(event), 1, ctypes.byref(self.done))


def pieces(text):
    """[(letter, has it signs above or below, does it join the next one)]: "క్ని" has two. Spaces do not count, because each terminal sets them differently beside Indian letters."""
    found = []
    for letter in unicodedata.normalize('NFC', text).lower():
        kind = unicodedata.category(letter)[0]
        if kind == 'M' and found:
            found[-1] = (found[-1][0], True, unicodedata.combining(letter) == 9)   # 9: the sign that takes the vowel away
        elif kind in 'LNPS':
            found.append((letter, False, False))
    return found


def _places(shown, whole, starts):
    """Where in the message one can be after reading what is shown, when it began at one of these places. Empty: it is something else."""
    places = set(starts)
    for letter, _, _ in shown:
        after = set()
        for place in places:
            if place < len(whole) and letter == whole[place][0]:
                after.add(place + 1)
            elif place < len(whole) and letter == UNREADABLE and whole[place][1]:   # one sign for a letter with all that hangs on it, and for those joined to it
                after.add(place + 1)
                while place + 1 < len(whole) and whole[place][2]:
                    place += 1
                    after.add(place + 1)
        places = after
    return places


def in_box(lines, text, begun=False):
    """Whether the input box holds nothing but (a part of) this text. The box is what stands under a ruled line; earlier messages have the same mark but no such line above them.
    `begun`: a line of it was taken away just now, so what is left is its beginning."""
    whole = pieces(text)
    for above, line in enumerate(lines):
        if not line.strip().startswith(RULE):
            continue
        shown = []
        for number, row in enumerate(lines[above + 1:]):
            row = row.strip()
            if row.startswith(RULE) or number and row[:1] in MARKS:
                break
            shown += pieces(row[1:] if not number and row[:1] in MARKS else row)
        if not shown:
            continue
        readable = sum(letter != UNREADABLE for letter, _, _ in shown)
        from_its_start = _places(shown, whole, [0])
        if from_its_start and begun or len(whole) in from_its_start or readable >= SHORTEST and _places(shown, whole, range(len(whole))):
            return True
    return False


def empty(terminal, text, sleep=time.sleep):
    """Returns how many keys it took, 0 when the text did not come."""
    pressed, until = 0, time.monotonic() + SECONDS
    while time.monotonic() < until and pressed < MOST_KEYS:
        if in_box(terminal.lines(), text, begun=pressed > 0):
            terminal.press_control_u()
            pressed += 1
        elif pressed:
            return pressed
        sleep(PAUSE)
    return pressed


def clean_up(program, text):
    """Starts it and does not wait."""
    if not program or not text.strip():
        return
    helper = subprocess.Popen(state.python('box', str(program), window=True), cwd=state.ROOT, close_fds=True, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    helper.stdin.write(text.encode())
    helper.stdin.close()


def main():
    text = sys.stdin.buffer.read().decode('utf-8', 'replace')
    try:
        if not empty(Terminal(int(sys.argv[1])), text):
            state.log('did not find the message in the input box')
    except OSError as error:
        state.log(f'could not look into the input box: {error!r}')


if __name__ == '__main__':
    main()
