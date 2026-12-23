"""Start with Windows: one entry in your own user's start list."""
import sys
import winreg
from pathlib import Path

from friday.state import ROOT

KEY, NAME = r'Software\Microsoft\Windows\CurrentVersion\Run', 'Friday voice assistant'


def command():
    return f'"{Path(sys.executable).with_name("pythonw.exe")}" "{ROOT / "friday" / "background.pyw"}"'


def enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            return winreg.QueryValueEx(key, NAME)[0] == command()
    except FileNotFoundError:
        return False


def enable():
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as key:
        winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, command())


def disable():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, NAME)
    except FileNotFoundError:
        pass
