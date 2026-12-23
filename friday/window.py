"""Press the voice key, but only in the window that is running Claude Code."""
import ctypes
import time
from ctypes import wintypes

user32, kernel32 = ctypes.WinDLL('user32', use_last_error=True), ctypes.WinDLL('kernel32', use_last_error=True)
VK_SPACE = 0x20
VK_ESCAPE = 0x1B    # while recording, Claude Code throws the recording away
KEY_UP, UNICODE = 0x0002, 0x0004
VK_RETURN = 0x0D
ANSWER_KEYS = (VK_RETURN, VK_ESCAPE, *range(0x31, 0x3A), *range(0x61, 0x6A))   # Enter, Esc, 1 to 9
TYPING_KEYS = (0x08, VK_RETURN, VK_SPACE, *range(0x30, 0x5B), *range(0x60, 0x70), *range(0xBA, 0xE0))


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


user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(_Input), ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_ushort
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.Process32FirstW.argtypes = kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Process)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


def processes():
    snapshot, entry, found = kernel32.CreateToolhelp32Snapshot(2, 0), _Process(), {}
    entry.size = ctypes.sizeof(entry)
    more = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
    while more:
        found[entry.pid] = (entry.parent, entry.name.lower())
        more = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    kernel32.CloseHandle(snapshot)
    return found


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


def claude_window():
    window, pid = user32.GetForegroundWindow(), wintypes.DWORD()
    user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
    return window if window and hosts_claude(pid.value, processes()) else None


def touched(keys):
    """Whether one of these keys was pressed since the last time this was asked."""
    return any([user32.GetAsyncKeyState(key) & 0x8001 for key in keys])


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


def press(key=VK_SPACE):
    scan = user32.MapVirtualKeyW(key, 0)
    events = (_Input * 2)(*[_Input(1, _Payload(key=_Key(key, scan, flags, 0, 0))) for flags in (0, KEY_UP)])
    return user32.SendInput(2, events, ctypes.sizeof(_Input)) == 2
