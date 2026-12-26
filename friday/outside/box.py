"""Empties the input box of Claude Code after a message that was not passed on: Claude Code puts its text back there, where it would stick to your next message, and Space would no longer start its
voice input. Run as a program of its own: `run.py box <number of the Claude Code program>`, with the text on standard input. It reads the window's own text and presses Ctrl+U only while
the box holds nothing but that text, so it needs no window in front and takes away nothing that you wrote.

`run.py box <number> keep` does the opposite for a message in a voice that was not certain: it ends the recording so that the words stay there, unsent, and says by which mark they can be found again.
`run.py box <number> back <mark>` takes them away when you say it once more. Nothing here ever presses Enter for words that are not certainly yours. `run.py box <number> look` only says whether the box is there."""
import ctypes
import hashlib
import subprocess
import sys
import time
import unicodedata
from ctypes import wintypes

from friday.outside import state

SECONDS, PAUSE = 3, 0.08       # how long to wait for the text, and after each key
MOST_KEYS = 60                 # Ctrl+U takes away one line on the screen
SHORTEST = 4                   # readable letters that are enough to recognise a part of the text
RULE, MARKS = '───', ('❯', '>')   # what Claude Code draws above and below the box, and in front of what is written
UNREADABLE = '\ufffd'          # what some terminals give to others for a Telugu or Hindi letter with a vowel sign
CONTROL, SHARED, BOTH = 8, 3, 0xC0000000   # Ctrl is held; others may use the console, too; read and write
VK_U, VK_BACK, VK_RETURN = 0x55, 0x08, 0x0D
STOP_SIGN = '.'                # Claude Code: "recording also stops when you edit the prompt", and then "your words stay in the prompt unsent"
SETTLED, KEEP_SECONDS, HELPER_SECONDS = 3, 2.5, 6   # so many looks with the same words; how long to wait for that; how long the listener waits for this program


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

    def _press(self, letter, key=0, scan=0, held=0):
        for down in (1, 0):
            event = _Event(1, 0, _Key(down, 1, key, scan, letter, held))
            self.kernel.WriteConsoleInputW(self.keys, ctypes.byref(event), 1, ctypes.byref(self.done))

    def press_control_u(self):
        self._press('\x15', VK_U, 0x16, CONTROL)

    def press_backspace(self):
        self._press('\x08', VK_BACK, 0x0E)

    def press_enter(self):
        self._press('\r', VK_RETURN, 0x1C)

    def write(self, text):
        """Only words, never a sign that is a key of its own, such as Escape or Tab."""
        units = ''.join(letter for letter in text if letter.isprintable()).encode('utf-16-le')
        for place in range(0, len(units), 2):
            self._press(chr(int.from_bytes(units[place:place + 2], 'little')))
            if place % 80 == 78:   # a terminal can lose letters when they all come at once
                time.sleep(0.02)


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


def _reached(shown, whole):
    """How far the message goes that is shown here from its first letter on, or None when it is something else. Many terminals lose an Indian letter now and then, where two scripts meet; no other letter may be missing, and none may be there that is not in the message."""
    place, lost, may_be_lost = 0, 0, max(2, sum(not letter.isascii() for letter, _, _ in whole) // 4)
    for letter, _, _ in shown:
        while place < len(whole) and whole[place][0] != letter:
            if whole[place][0].isascii():
                return None
            place, lost = place + 1, lost + 1
        place += 1
        if place > len(whole) or lost > may_be_lost:
            return None
    return place


def is_all_of(shown, text):
    """Whether these are the words of this text, from its first letter to its last."""
    whole = pieces(text)
    reached = _reached(shown, whole)
    return len(whole) in _places(shown, whole, [0]) or reached is not None and len(shown) >= SHORTEST and len(whole) - reached <= 2 and not any(letter.isascii() for letter, _, _ in whole[reached:])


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
        if is_all_of(shown, text) or begun and _reached(shown, whole):
            return True
    return False


def written(lines):
    """What stands in the input box, as `pieces`; [] when it is empty, None when there is no box, such as beside a permission question. It is the last one on the screen, between two ruled lines."""
    rules = [number for number, line in enumerate(lines) if line.strip().startswith(RULE)]
    if len(rules) < 2:
        return None
    rows = [row.strip() for row in lines[rules[-2] + 1:rules[-1]]]
    if not rows or rows[0][:1] not in MARKS:
        return None
    return pieces(' '.join([rows[0][1:], *rows[1:]]))


def _mark(shown):
    """By which the same words are recognised later, without keeping them."""
    return hashlib.sha256(repr(shown).encode('utf-8', 'replace')).hexdigest()


def keep_here(terminal, sleep=time.sleep):
    """Ends the recording and leaves the words. Returns their mark, or '' when they were not seen to stay."""
    if (first := written(terminal.lines())) is None:   # not what is known of Claude Code's screen: nothing is touched
        return ''
    terminal.write(STOP_SIGN)
    before, times, until = None, 0, time.monotonic() + KEEP_SECONDS
    while time.monotonic() < until:
        sleep(2 * PAUSE)
        now = written(terminal.lines())
        times = times + 1 if now and now == before else 1
        before = now
        if times >= SETTLED and now and now != first and len(now) > len(STOP_SIGN):   # the same as before: a slow window has not shown the sign yet, and these words would not be recognised later
            return _mark(now)
    if times >= SETTLED and before and len(before) > len(STOP_SIGN):   # it never showed the sign
        return _mark(before)
    if before == pieces(STOP_SIGN):   # there were no words, so the sign goes, too
        terminal.press_control_u()
    return ''


def take_back_here(terminal, mark, sleep=time.sleep):
    """Empties the box when it still holds exactly the words with this mark. Returns whether it did."""
    whole = written(terminal.lines())
    if not whole or _mark(whole) != mark:   # you sent them, or wrote something: that is yours
        return False
    until = time.monotonic() + SECONDS   # the listener waits for this, and you are speaking already
    for _ in range(MOST_KEYS):
        terminal.press_control_u()
        sleep(PAUSE)
        left = written(terminal.lines())
        if not left or left != whole[:len(left)]:   # empty; the grey words that Claude Code shows then are not ours
            return True
        if time.monotonic() > until:
            break
    return False


def _asked(program, *what):
    """Has another program do it, because a program can look into only one text window, and waits for its word."""
    try:
        done = subprocess.run(state.python('box', str(program), *what), cwd=state.ROOT, stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8', timeout=HELPER_SECONDS, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
        return done.stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as error:
        state.log(f'could not look into the input box: {type(error).__name__}')
        return ''


def keep(program):
    return _asked(program, 'keep')


def is_there(program):
    """Whether Claude Code shows its input box, empty or not, and no question."""
    return bool(program) and _asked(program, 'look') == 'there'


def take_back(program, mark):
    return _asked(program, 'back', mark) == 'done'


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
    program, *what = sys.argv[1:]
    try:
        if what[:1] == ['keep']:
            print(keep_here(Terminal(int(program))))
            return
        if what[:1] == ['look']:
            print('there' if written(Terminal(int(program)).lines()) is not None else 'not')
            return
        if what[:1] == ['back']:
            print('done' if take_back_here(Terminal(int(program)), what[1]) else 'left')
            return
        text = sys.stdin.buffer.read().decode('utf-8', 'replace')
        if not empty(Terminal(int(program)), text):
            state.log('did not find the message in the input box')
    except OSError as error:
        state.log(f'could not look into the input box: {error!r}')


if __name__ == '__main__':
    main()
