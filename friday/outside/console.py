"""A text window without a window: Windows' own pseudo console (ConPTY), in which PowerShell, Claude Code and every other program run as in a terminal. keeper.py holds one of these."""
import contextlib
import ctypes
import hashlib
import subprocess
from ctypes import wintypes
from pathlib import Path

UNICODE_ENVIRONMENT, MORE_DETAILS = 0x400, 0x80000
PSEUDO_CONSOLE, IN_A_JOB, OWN_HANDLES = 0x20016, 0x2000D, 0x100
LIST_OF_PROGRAMS, MOST_PROGRAMS = 3, 1000   # JobObjectBasicProcessIdList
MAY_ASK, ALL_AT_ONCE = 0x8, 65536   # TOKEN_QUERY; bytes read at once
NEWER = Path(__file__).resolve().parents[1] / 'conpty'   # Microsoft's console of Windows Terminal and VS Code. The one inside Windows gives each vowel sign of Telugu or Hindi a place of its own, Claude Code does not, and so letters were lost
FILES = {'conpty.dll': 'b9983baa4452c2817462646488dd8fb5deb88229e8eae642d8f9017aee127245', 'OpenConsole.exe': '386ba17f58de18bef1f20ca7df0862a7b92599e06b5dd8379cdffd6068e94e4a'}
WHOLE_LETTERS = 0x8   # PSEUDOCONSOLE_GLYPH_WIDTH_GRAPHEMES
ASKS, SAYS = b'\x1b[1t\x1b[c', b'\x1b[?61c'   # it first asks which terminal it is in, and waits for the answer
SHUT_FROM_OUTSIDE = 0xC000013A, 0x40010004   # how a program ends when its window is closed or Windows shuts down
WAIT = 3000   # milliseconds for the programs in it to end by themselves


class _Size(ctypes.Structure):
    _fields_ = (('x', ctypes.c_short), ('y', ctypes.c_short))


class _Start(ctypes.Structure):
    _fields_ = (('size', wintypes.DWORD), ('reserved', wintypes.LPWSTR), ('desktop', wintypes.LPWSTR), ('title', wintypes.LPWSTR), ('place', wintypes.DWORD * 7), ('flags', wintypes.DWORD),
                ('show', wintypes.WORD), ('more', wintypes.WORD), ('pointer', ctypes.c_void_p), ('input', wintypes.HANDLE), ('output', wintypes.HANDLE), ('errors', wintypes.HANDLE), ('attributes', ctypes.c_void_p))


class _Program(ctypes.Structure):
    _fields_ = (('process', wintypes.HANDLE), ('thread', wintypes.HANDLE), ('pid', wintypes.DWORD), ('tid', wintypes.DWORD))


class _Inside(ctypes.Structure):
    _fields_ = (('all', wintypes.DWORD), ('listed', wintypes.DWORD), ('pids', ctypes.c_size_t * MOST_PROGRAMS))


def _windows():
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    pointer, number = ctypes.c_void_p, wintypes.DWORD
    kernel.CreatePipe.argtypes = pointer, pointer, pointer, number
    kernel.CreatePseudoConsole.argtypes, kernel.CreatePseudoConsole.restype = (_Size, wintypes.HANDLE, wintypes.HANDLE, number, pointer), ctypes.HRESULT   # raises OSError itself
    kernel.ResizePseudoConsole.argtypes, kernel.ResizePseudoConsole.restype = (wintypes.HANDLE, _Size), ctypes.HRESULT
    kernel.ClosePseudoConsole.argtypes, kernel.ClosePseudoConsole.restype = (wintypes.HANDLE,), None
    kernel.InitializeProcThreadAttributeList.argtypes = pointer, number, number, pointer
    kernel.UpdateProcThreadAttribute.argtypes = pointer, number, ctypes.c_size_t, pointer, ctypes.c_size_t, pointer, pointer
    kernel.CreateProcessW.argtypes = wintypes.LPCWSTR, wintypes.LPWSTR, pointer, pointer, wintypes.BOOL, number, pointer, wintypes.LPCWSTR, pointer, pointer
    kernel.SetConsoleCtrlHandler.argtypes = pointer, wintypes.BOOL
    kernel.ReadFile.argtypes = kernel.WriteFile.argtypes = wintypes.HANDLE, pointer, number, pointer, pointer
    kernel.WaitForSingleObject.argtypes = wintypes.HANDLE, number
    kernel.GetExitCodeProcess.argtypes = wintypes.HANDLE, pointer
    kernel.TerminateProcess.argtypes = wintypes.HANDLE, wintypes.UINT
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.CreateJobObjectW.argtypes, kernel.CreateJobObjectW.restype = (pointer, wintypes.LPCWSTR), wintypes.HANDLE
    kernel.QueryInformationJobObject.argtypes = wintypes.HANDLE, ctypes.c_int, pointer, number, pointer
    return kernel


def _newer(kernel):
    """The three calls of the newer console, or None when it is not there, not the one we know, or does not run on this computer."""
    try:
        if any(hashlib.sha256((NEWER / name).read_bytes()).hexdigest() != known for name, known in FILES.items()):
            return None
        library = ctypes.WinDLL(str(NEWER / 'conpty.dll'), use_last_error=True)
        calls = library.ConptyCreatePseudoConsole, library.ConptyResizePseudoConsole, library.ConptyClosePseudoConsole
    except (OSError, AttributeError):
        return None
    for call, same in zip(calls, (kernel.CreatePseudoConsole, kernel.ResizePseudoConsole, kernel.ClosePseudoConsole), strict=True):
        call.argtypes, call.restype = same.argtypes, same.restype
    return calls


def _sure(worked):
    if not worked:
        raise ctypes.WinError(ctypes.get_last_error())


def fresh_environment(**more):
    """What Windows gives a program that you start from the Start menu. Not our own: the app may have been started from inside Claude Code, and a second one refuses to run in there."""
    advapi, userenv, kernel = ctypes.WinDLL('advapi32', use_last_error=True), ctypes.WinDLL('userenv', use_last_error=True), _windows()
    advapi.OpenProcessToken.argtypes = wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p
    userenv.CreateEnvironmentBlock.argtypes = ctypes.c_void_p, wintypes.HANDLE, wintypes.BOOL
    userenv.DestroyEnvironmentBlock.argtypes = (ctypes.c_void_p,)
    token, block, found = wintypes.HANDLE(), ctypes.c_void_p(), {}
    _sure(advapi.OpenProcessToken(kernel.GetCurrentProcess(), MAY_ASK, ctypes.byref(token)))
    try:
        _sure(userenv.CreateEnvironmentBlock(ctypes.byref(block), token, False))
        place = block.value
        while line := ctypes.wstring_at(place):
            name, _, value = line[1:].partition('=')   # the first sign may be = itself: "=C:=C:\\"
            found[line[0] + name] = value
            place += 2 * (len(line.encode('utf-16-le')) // 2 + 1)
        userenv.DestroyEnvironmentBlock(block)
    finally:
        kernel.CloseHandle(token)
    return {**found, **more}


class Console:
    """`command` is a list; its first word is the program with its full folder. Raises OSError when it cannot be started."""

    def __init__(self, command, folder, environment, cols=100, rows=30):
        self.kernel, self.console, self.closed = _windows(), wintypes.HANDLE(), False
        newer = _newer(self.kernel)
        self.whole = self.asks = bool(newer)   # `whole`: a letter with its signs is counted as one; the page has to count in the same way
        self.first = b''
        self.create, self.change, self.shut = newer or (self.kernel.CreatePseudoConsole, self.kernel.ResizePseudoConsole, self.kernel.ClosePseudoConsole)
        reads, self.keys, self.screen, writes = (wintypes.HANDLE() for _ in range(4))
        _sure(self.kernel.CreatePipe(ctypes.byref(reads), ctypes.byref(self.keys), None, 0))
        _sure(self.kernel.CreatePipe(ctypes.byref(self.screen), ctypes.byref(writes), None, 0))
        self.create(_Size(cols, rows), reads, writes, WHOLE_LETTERS if newer else 0, ctypes.byref(self.console))
        for handle in (reads, writes):   # the console has its own now; with ours still open the end would never be noticed
            self.kernel.CloseHandle(handle)
        try:
            self.program = self._start(command, folder, environment)
        except OSError:
            self._shut()
            raise
        self.pid = self.program.pid

    def _start(self, command, folder, environment):
        room = ctypes.c_size_t()
        self.kernel.InitializeProcThreadAttributeList(None, 2, 0, ctypes.byref(room))
        self.attributes = ctypes.create_string_buffer(room.value)
        _sure(self.kernel.InitializeProcThreadAttributeList(self.attributes, 2, 0, ctypes.byref(room)))
        _sure(self.kernel.UpdateProcThreadAttribute(self.attributes, 0, PSEUDO_CONSOLE, self.console, ctypes.sizeof(wintypes.HANDLE), None, None))
        self.job = wintypes.HANDLE(self.kernel.CreateJobObjectW(None, None))   # Windows counts in it all that is started in this terminal, see `inside`
        _sure(self.job)
        _sure(self.kernel.UpdateProcThreadAttribute(self.attributes, 0, IN_A_JOB, ctypes.byref(self.job), ctypes.sizeof(wintypes.HANDLE), None, None))
        start, program = _Start(size=ctypes.sizeof(_Start), flags=OWN_HANDLES, attributes=ctypes.addressof(self.attributes)), _Program()
        block = ctypes.create_unicode_buffer('\0'.join(f'{name}={value}' for name, value in sorted(environment.items(), key=lambda pair: pair[0].upper())) + '\0')
        line = ctypes.create_unicode_buffer(subprocess.list2cmdline(command))
        _sure(self.kernel.SetConsoleCtrlHandler(None, False))   # we were begun alone (programs.ALONE), and Windows hands "take no notice of Ctrl+C" on to all that is started from there
        _sure(self.kernel.CreateProcessW(command[0], line, None, None, False, MORE_DETAILS | UNICODE_ENVIRONMENT, block, str(folder), ctypes.byref(start), ctypes.byref(program)))
        self.kernel.CloseHandle(program.thread)
        return program

    def inside(self):
        """The numbers of all programs that were started in here and still run, also when the one that started them has ended. None: not known."""
        found = _Inside()
        if not self.kernel.QueryInformationJobObject(self.job, LIST_OF_PROGRAMS, ctypes.byref(found), ctypes.sizeof(found), None) or found.listed < found.all:
            return None
        return list(found.pids[:found.listed])

    def read(self):
        """The next bytes for the screen; b'' when it is over."""
        some, count = ctypes.create_string_buffer(ALL_AT_ONCE), wintypes.DWORD()
        while self.kernel.ReadFile(self.screen, some, ALL_AT_ONCE, ctypes.byref(count), None):
            found = some.raw[:count.value]
            if self.asks:   # it can come in parts
                self.first += found
                if ASKS.startswith(self.first):
                    continue
                found, self.asks = self.first.removeprefix(ASKS), False
                if found != self.first:
                    self.write(SAYS)
            if found:
                return found
        return b''

    def write(self, keys):
        count = wintypes.DWORD()
        while keys:
            _sure(self.kernel.WriteFile(self.keys, keys, len(keys), ctypes.byref(count), None))
            keys = keys[count.value:]

    def resize(self, cols, rows):
        self.change(self.console, _Size(cols, rows))

    def wait(self):
        """Until the program that was started has ended."""
        self.kernel.WaitForSingleObject(self.program.process, 0xFFFFFFFF)

    def shut_from_outside(self):
        """Whether the program did not end by itself: Windows shuts down, or somebody stopped it."""
        code = wintypes.DWORD()
        return bool(self.kernel.GetExitCodeProcess(self.program.process, ctypes.byref(code))) and code.value in SHUT_FROM_OUTSIDE

    def _shut(self):
        if not self.closed:
            self.closed = True
            self.shut(self.console)   # tells everything in it to end, as when you close a terminal

    def close(self):
        with contextlib.suppress(OSError):
            self._shut()
        if self.kernel.WaitForSingleObject(self.program.process, WAIT):
            self.kernel.TerminateProcess(self.program.process, 1)
