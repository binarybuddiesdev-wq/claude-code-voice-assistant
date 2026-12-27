"""Press the voice key, but only in the window that is running Claude Code."""
import ctypes
import time
from ctypes import wintypes
from pathlib import Path

user32, kernel32 = ctypes.WinDLL('user32', use_last_error=True), ctypes.WinDLL('kernel32', use_last_error=True)
VK_SPACE = 0x20
VK_CONTROL = 0x11
VK_ESCAPE = 0x1B    # while recording, Claude Code throws the recording away
KEY_UP, UNICODE = 0x0002, 0x0004
VK_RETURN = 0x0D
SW_RESTORE = 9
STILL_RUNNING = 259
ANSWER_KEYS = (VK_RETURN, VK_ESCAPE, *range(0x31, 0x3A), *range(0x61, 0x6A))   # Enter, Esc, 1 to 9
SENDING_KEYS = (VK_RETURN, VK_SPACE)
WRITING_KEYS = (0x08, *range(0x30, 0x5B), *range(0x60, 0x70), *range(0xBA, 0xE0))
TYPING_KEYS = (*SENDING_KEYS, *WRITING_KEYS)
NOT_TYPING = set()   # the key that makes the assistant listen, see talk_key.py: who presses it writes nothing


class _Memory(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('load', wintypes.DWORD), *((name, ctypes.c_uint64) for name in ('all', 'free', 'all_pages', 'free_pages', 'all_virtual', 'free_virtual', 'more'))]


def memory():
    """(how much memory the computer has, how much of it is free) in gigabytes, or None when Windows does not say."""
    found = _Memory(size=ctypes.sizeof(_Memory))
    return (found.all / 2 ** 30, found.free / 2 ** 30) if kernel32.GlobalMemoryStatusEx(ctypes.byref(found)) else None


class _Process(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('usage', wintypes.DWORD), ('pid', wintypes.DWORD),
                ('heap', ctypes.c_size_t), ('module', wintypes.DWORD), ('threads', wintypes.DWORD),
                ('parent', wintypes.DWORD), ('priority', wintypes.LONG), ('flags', wintypes.DWORD),
                ('name', wintypes.WCHAR * 260)]


class _Key(ctypes.Structure):
    _fields_ = [('vk', wintypes.WORD), ('scan', wintypes.WORD), ('flags', wintypes.DWORD),
                ('time', wintypes.DWORD), ('extra', ctypes.c_size_t)]


class _Payload(ctypes.Union):
    _fields_ = [('key', _Key), ('size_of_mouse_input', ctypes.c_byte * 32)]


class _Input(ctypes.Structure):
    _fields_ = [('type', wintypes.DWORD), ('payload', _Payload)]


_Each = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.GetForegroundWindow.restype = wintypes.HWND
user32.EnumWindows.argtypes = [_Each, wintypes.LPARAM]
for _name in ('IsWindowVisible', 'IsIconic', 'SetForegroundWindow', 'BringWindowToTop', 'GetWindowTextLengthW'):
    getattr(user32, _name).argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(_Input), ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_ushort
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.Process32FirstW.argtypes = kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Process)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
kernel32.GetProcessTimes.argtypes = [wintypes.HANDLE, *[ctypes.POINTER(ctypes.c_uint64)] * 4]


def system_program(name):
    """One of Windows' own programs with its full folder. By its name alone Windows would first look in the folder you happen to be in,
    so a project with its own powershell.exe could run it inside the assistant."""
    folder = ctypes.create_unicode_buffer(260)
    kernel32.GetSystemDirectoryW(folder, len(folder))
    return str(Path(folder.value, name))


def processes():
    snapshot, entry, found = kernel32.CreateToolhelp32Snapshot(2, 0), _Process(), {}
    entry.size = ctypes.sizeof(entry)
    more = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
    while more:
        found[entry.pid] = (entry.parent, entry.name.lower())
        more = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    kernel32.CloseHandle(snapshot)
    return found


def born(pid):
    """When this program was started, as Windows counts, or 0 when that is not known or it has ended. Windows gives the number of a closed program to another one, so only both together name one."""
    handle, times = kernel32.OpenProcess(0x1000, False, pid), [ctypes.c_uint64() for _ in range(4)]   # it may only ask, not touch
    result = wintypes.DWORD()
    if not handle:
        return 0
    known = kernel32.GetProcessTimes(handle, *map(ctypes.byref, times)) and kernel32.GetExitCodeProcess(handle, ctypes.byref(result)) and result.value == STILL_RUNNING   # it can be asked for a while after its end
    kernel32.CloseHandle(handle)
    return times[0].value if known else 0


def hosts_claude(window_pid, found):
    """True when claude runs somewhere below this window. The Claude desktop app itself does not count."""
    if found.get(window_pid, (0, ''))[1] in ('', 'claude.exe', 'explorer.exe'):
        return False
    for pid, (_, name) in found.items():
        seen = set()
        while name == 'claude.exe' and pid in found and pid not in seen:
            if pid == window_pid:
                return True
            seen.add(pid)
            pid = found[pid][0]
    return False


def _process_of(window):
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
    return pid.value


def front_program():
    """The program whose window is in front."""
    return _process_of(user32.GetForegroundWindow())


def claude_window():
    window = user32.GetForegroundWindow()
    return window if window and hosts_claude(_process_of(window), processes()) else None


def holds(window, claude):
    """Whether this Claude Code program runs in this window. When that cannot be told, it may."""
    found, seen, program = processes(), set(), _process_of(window)
    if not claude or claude not in found:   # 0 = unknown, but Windows has a process with that number, too
        return True
    while claude in found and claude not in seen:
        if claude == program:
            return True
        seen.add(claude)
        claude = found[claude][0]
    return False


def belongs_to(window, program):
    """Whether this program was started, by whatever steps, from this window."""
    if not window:
        return False
    found, seen, host = processes(), set(), _process_of(window)
    while program in found and program not in seen:
        if program == host:
            return True
        seen.add(program)
        program = found[program][0]
    return False


def claude_windows():
    """Every window with Claude Code in it, the one used last first."""
    found, windows = processes(), []

    def look(window, _):
        if user32.IsWindowVisible(window) and user32.GetWindowTextLengthW(window) and hosts_claude(_process_of(window), found):
            windows.append(window)
        return True

    user32.EnumWindows(_Each(look), 0)
    return windows


def go_to_claude(preferred=None):
    """Brings Claude Code to the front: the window you talked to last, or else the one used last."""
    windows = claude_windows()
    if not windows:
        return None
    window = preferred if preferred in windows else windows[0]
    ours, theirs = kernel32.GetCurrentThreadId(), user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None)
    # Windows lets only the active program change the active window, so the assistant joins it for a moment.
    joined = theirs and theirs != ours and user32.AttachThreadInput(ours, theirs, True)
    try:
        if user32.IsIconic(window):
            user32.ShowWindow(window, SW_RESTORE)
        user32.BringWindowToTop(window)
        user32.SetForegroundWindow(window)
    finally:
        if joined:
            user32.AttachThreadInput(ours, theirs, False)
    for _ in range(20):
        if user32.GetForegroundWindow() == window:
            time.sleep(0.15)  # until it takes key presses
            return window
        time.sleep(0.025)
    return None


def default_microphone():
    """The name of the microphone that Windows uses now; it changes when you connect a headset."""
    details = ctypes.create_string_buffer(80)
    return details.raw[8:72] if ctypes.windll.winmm.waveInGetDevCapsW(0, details, 80) == 0 else b''


def claude_above(pid):
    """The Claude Code program that started this one, or 0."""
    found, seen = processes(), set()
    while pid in found and pid not in seen:
        if found[pid][1] == 'claude.exe':
            return pid
        seen.add(pid)
        pid = found[pid][0]
    return 0


def touched(keys):
    """Whether one of these keys was pressed since the last time this was asked."""
    return any([user32.GetAsyncKeyState(key) & 0x8001 for key in keys if key not in NOT_TYPING])


def type_text(text):
    """Types into the active window, in any script."""
    units = text.encode('utf-16-le')
    codes = [int.from_bytes(units[i:i + 2], 'little') for i in range(0, len(units), 2)]
    for start in range(0, len(codes), 50):  # a terminal can lose characters when they all come at once
        part = [_Input(1, _Payload(key=_Key(0, code, UNICODE | up, 0, 0))) for code in codes[start:start + 50] for up in (0, KEY_UP)]
        if user32.SendInput(len(part), (_Input * len(part))(*part), ctypes.sizeof(_Input)) != len(part):
            return False
        time.sleep(0.02)
    return True


def press_with_control(*letters):
    """Ctrl and one letter after the other, such as Ctrl+X Ctrl+S."""
    for letter in letters:
        keys = ((VK_CONTROL, 0), (ord(letter), 0), (ord(letter), KEY_UP), (VK_CONTROL, KEY_UP))
        events = (_Input * 4)(*[_Input(1, _Payload(key=_Key(key, user32.MapVirtualKeyW(key, 0), flags, 0, 0))) for key, flags in keys])
        if user32.SendInput(4, events, ctypes.sizeof(_Input)) != 4:
            return False
        time.sleep(0.05)
    return True


def press(key=VK_SPACE):
    scan = user32.MapVirtualKeyW(key, 0)
    events = (_Input * 2)(*[_Input(1, _Payload(key=_Key(key, scan, flags, 0, 0))) for flags in (0, KEY_UP)])
    return user32.SendInput(2, events, ctypes.sizeof(_Input)) == 2


def language_number():
    """Windows' number for the language of its own menus; the first ten bits are the language, the others the country."""
    return ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
