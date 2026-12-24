"""Which programs have a microphone open at this moment, as Windows' own sound system knows it (Core Audio sessions). Nothing is recorded here.

Without this the assistant could only hope that its key press started a recording: with words already in Claude Code's box, Space types a space."""
import ctypes
import uuid
from ctypes import wintypes

CAPTURE, PLUGGED_IN, ALL_KINDS, ACTIVE = 1, 1, 23, 1   # eCapture, DEVICE_STATE_ACTIVE, CLSCTX_ALL, AudioSessionStateActive
# The places of the methods in each interface, counted from its first one; see mmdeviceapi.h and audiopolicy.h.
RELEASE, QUERY = 2, 0
LIST_DEVICES, HOW_MANY_DEVICES, DEVICE, ACTIVATE = 3, 3, 4, 3
SESSIONS, HOW_MANY_SESSIONS, SESSION, STATE, PROCESS = 5, 3, 4, 3, 14


def _id(text):
    return (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(text).bytes_le)


DEVICES_CLASS, DEVICES = _id('BCDE0395-E52F-467C-8E3D-C4579291692E'), _id('A95664D2-9614-4F35-A746-DE8DB63617E6')
MANAGER, CONTROL = _id('77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F'), _id('BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D')


class _Object:
    """One COM object. It is given back to Windows at the end of `with`."""

    def __init__(self):
        self.pointer = ctypes.c_void_p()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.pointer:
            ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(self._address(RELEASE))(self.pointer)

    def _address(self, place):
        table = ctypes.cast(self.pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        return table[place]

    def call(self, place, kinds, *details):
        """Raises OSError when Windows says no."""
        return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *kinds)(self._address(place))(self.pointer, *details)

    def get(self, place, kinds, *details):
        """The object that a method hands out as its last value."""
        found = _Object()
        self.call(place, (*kinds, ctypes.c_void_p), *details, ctypes.byref(found.pointer))
        return found

    def number(self, place, kind=wintypes.DWORD):
        value = kind()
        self.call(place, (ctypes.c_void_p,), ctypes.byref(value))
        return value.value


def _of_device(device):
    with device.get(ACTIVATE, (ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p), MANAGER, ALL_KINDS, None) as manager, manager.get(SESSIONS, ()) as sessions:
        for i in range(sessions.number(HOW_MANY_SESSIONS, ctypes.c_int)):
            with sessions.get(SESSION, (ctypes.c_int,), i) as session:
                if session.number(STATE, ctypes.c_int) == ACTIVE:
                    with session.get(QUERY, (ctypes.c_void_p,), CONTROL) as control:
                        yield control.number(PROCESS)


def programs():
    """The numbers of the programs that are recording now, or None when Windows does not tell."""
    ole = ctypes.OleDLL('ole32')
    ours = ctypes.WinDLL('ole32').CoInitializeEx(None, 0) in (0, 1)   # otherwise this thread was prepared already, in its own way
    try:
        with _Object() as devices:
            ole.CoCreateInstance(DEVICES_CLASS, None, ALL_KINDS, DEVICES, ctypes.byref(devices.pointer))
            with devices.get(LIST_DEVICES, (ctypes.c_int, wintypes.DWORD), CAPTURE, PLUGGED_IN) as plugged_in:
                found = set()
                for i in range(plugged_in.number(HOW_MANY_DEVICES)):
                    with plugged_in.get(DEVICE, (wintypes.UINT,), i) as device:
                        found.update(_of_device(device))
                return found
    except OSError:
        return None
    finally:
        if ours:
            ole.CoUninitialize()
