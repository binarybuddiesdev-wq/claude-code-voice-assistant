"""Takes the pictures in docs/images again, with sample data in a folder of its own: venv\\Scripts\\python tools\\pictures.py [pages] [folder for the pictures]
The window comes to the front for about half a minute. Do not touch the mouse or the keyboard meanwhile."""
import base64
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = tempfile.mkdtemp(prefix='friday-pictures-')
os.environ['FRIDAY_HOME'] = HOME   # before anything of the assistant is loaded
sys.path.insert(0, str(ROOT))
import ctypes  # noqa: E402
from ctypes import wintypes  # noqa: E402

import numpy as np  # noqa: E402

from friday.logic import diary, memory, reminders, updating  # noqa: E402
from friday.outside import live, state  # noqa: E402
from friday.ui import app  # noqa: E402
from friday.outside.window import system_program  # noqa: E402

PAGES = 'home', 'listening', 'speaking', 'today', 'names', 'voice', 'permissions', 'privacy', 'help', 'ultramarine', 'paper'
CHOSEN = [word for word in sys.argv[1:] if word in PAGES]
OUT = next((Path(word).resolve() for word in sys.argv[1:] if word not in PAGES), ROOT / 'docs' / 'images')
CAMERA = '''Add-Type 'using System.Runtime.InteropServices; public class D { [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); }'
[void][D]::SetProcessDPIAware()
Add-Type -AssemblyName System.Drawing
$box = New-Object Drawing.Bitmap ([int]$env:W), ([int]$env:H)
[Drawing.Graphics]::FromImage($box).CopyFromScreen([int]$env:X, [int]$env:Y, 0, 0, $box.Size)
$jpg = [Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$how = New-Object Drawing.Imaging.EncoderParameters 1
$how.Param[0] = New-Object Drawing.Imaging.EncoderParameter ([Drawing.Imaging.Encoder]::Quality), ([long]88)
$box.Save($env:OUT, $jpg, $how)'''
user32 = ctypes.windll.user32


def sample_data():
    updating.known = lambda: {'possible': True, 'git': False}   # as somebody sees it who did not get it with Git
    names = Path(HOME) / 'names'
    names.mkdir()
    known = {'nova.npz': 'Nova', 'jarvis.npz': 'Jarvis', 'nakshatra.npz': 'నక్షత్ర'}
    (names / 'list.json').write_text(json.dumps(known), encoding='utf-8')
    for file in known:
        np.savez(names / file, np.zeros((9, 96), dtype='f4'))
    np.save(Path(HOME) / 'voiceprint.npy', np.ones(384, dtype='f4'))
    (Path(HOME) / 'answers').mkdir()
    for kind in ('yes', 'no'):
        np.savez(Path(HOME) / 'answers' / f'{kind}.npz', np.zeros(3))
    state.save_config(wake_phrase='Nova', material='carbon', language='english', voice='en-IN-NeerjaExpressiveNeural')
    today = time.localtime()
    for project, words in (('shop', 'The login page is ready, and all tests pass.'), ('shop', 'I fixed the total in the basket.'), ('notes', 'The search now finds Telugu words, too.')):
        diary.note(words, project, today)
    memory.note('has a dog called Bruno')
    reminders.add('45', 'check the tests')
    reminders.add('09:00', 'plan the day', 'weekday')


def take(window, name):
    handle, box = wintypes.HWND(app._handle(window)), wintypes.RECT()
    user32.SetWindowPos(handle, wintypes.HWND(-1), 0, 0, 0, 0, 3)
    ctypes.windll.dwmapi.DwmGetWindowAttribute(handle, 9, ctypes.byref(box), 16)   # without the invisible border
    place = {'X': box.left + 2, 'Y': box.top + 2, 'W': box.right - box.left - 4, 'H': box.bottom - box.top - 4, 'OUT': OUT / f'{name}.jpg'}
    script = base64.b64encode(CAMERA.encode('utf-16-le')).decode()   # so that no quotation mark gets lost on the way
    done = subprocess.run([system_program(r'WindowsPowerShell\v1.0\powershell.exe'), '-NoProfile', '-NonInteractive', '-EncodedCommand', script], capture_output=True, check=False,
                          env={**os.environ, **{key: str(value) for key, value in place.items()}}, creationflags=subprocess.CREATE_NO_WINDOW)
    print(name, 'taken' if place['OUT'].exists() and not done.returncode else 'FAILED')


def wanted(name):
    """Only the pages that look different now: `pictures.py help today`. Without a name all of them."""
    return name in CHOSEN or not CHOSEN


def main():
    sample_data()
    import webview
    webview.settings['ALLOW_FILE_URLS'] = False
    one, mood, running, writer = app.App(), ['waiting'], [True], live.Writer()

    def breathe():
        step = 0
        while running[0]:
            step += 1
            writer.show(mood[0], .55 + .4 * math.sin(step / 2), [min(1, abs(math.sin(step / 3 + i * .9)) * .8 + .15) for i in range(live.BANDS)])
            time.sleep(0.05)

    def session():
        window = one.windows['window']
        threading.Thread(target=breathe, daemon=True).start()
        threading.Thread(target=one.watch, daemon=True).start()
        try:
            window.events.loaded.wait(20)
            time.sleep(3)
            for name in filter(wanted, ('home', 'listening', 'speaking')):
                mood[0] = 'waiting' if name == 'home' else name
                time.sleep(2)
                take(window, name)
            mood[0] = 'waiting'
            for tab in filter(wanted, ('today', 'names', 'voice', 'permissions', 'privacy', 'help')):
                window.run_js(f'go("{tab}")')
                time.sleep(2.2)
                take(window, tab)
            window.run_js('go("home")')
            for material in filter(wanted, ('ultramarine', 'paper')):
                state.save_config(material=material)
                time.sleep(3)
                take(window, material)
        finally:
            running[0] = False
            window.destroy()

    os.environ['WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS'] = app.BROWSER
    one.create('window')
    try:
        webview.start(session, gui='edgechromium', private_mode=True, http_server=False)
    finally:
        shutil.rmtree(HOME, ignore_errors=True)


if __name__ == '__main__':
    main()
