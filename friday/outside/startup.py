"""Start with Windows: one entry in your own user's start list."""
import os
import subprocess
import winreg

from friday.outside import state

# A copy that is only for trying something out must not touch your real start list.
KEY = r'Software\Friday voice assistant, only a trial' if os.environ.get('FRIDAY_HOME') else r'Software\Microsoft\Windows\CurrentVersion\Run'
NAME = 'Friday voice assistant'


def command():
    return subprocess.list2cmdline(state.python('listener', 'signin', window=True))


def enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            return winreg.QueryValueEx(key, NAME)[0] == command()
    except FileNotFoundError:
        return False


def enable():
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as key:
        winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, command())


def refresh():
    """An entry from an older version, or from before this folder was moved, gets today's command."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            old = winreg.QueryValueEx(key, NAME)[0]
    except FileNotFoundError:
        return
    if old != command():
        enable()


def disable():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, NAME)
    except FileNotFoundError:
        pass
