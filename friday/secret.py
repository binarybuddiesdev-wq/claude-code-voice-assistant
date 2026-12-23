"""Encrypts a secret with Windows' own data protection: only your Windows user on this computer can read it back."""
import ctypes
from ctypes import wintypes

NO_WINDOWS_SHOWN = 0x1


class _Blob(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('data', ctypes.POINTER(ctypes.c_char))]


def _run(function, data):
    given, result = _Blob(len(data), ctypes.cast(ctypes.create_string_buffer(data, len(data)), ctypes.POINTER(ctypes.c_char))), _Blob()
    if not function(ctypes.byref(given), None, None, None, None, NO_WINDOWS_SHOWN, ctypes.byref(result)):
        raise OSError('Windows could not protect or read the secret')
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        free = ctypes.windll.kernel32.LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(ctypes.cast(result.data, ctypes.c_void_p))


def lock(text):
    return _run(ctypes.windll.crypt32.CryptProtectData, text.encode('utf-8'))


def unlock(data):
    return _run(ctypes.windll.crypt32.CryptUnprotectData, data).decode('utf-8')
