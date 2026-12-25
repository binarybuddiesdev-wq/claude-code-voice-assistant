"""Takes the pictures in docs/images again, with sample data in a folder of its own: venv\\Scripts\\python tools\\pictures.py [pages] [folder for the pictures]
It uses Microsoft Edge without a window, so nothing appears on your screen. The page is the real one; only what it asks the program for is answered by `sample.js`."""
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = tempfile.mkdtemp(prefix='friday-pictures-')
os.environ['FRIDAY_HOME'] = HOME   # before anything of the assistant is loaded
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402

from friday.logic import desk, diary, memory, reminders, updating  # noqa: E402
from friday.outside import state  # noqa: E402
from friday.outside.window import system_program  # noqa: E402
from friday.ui import app  # noqa: E402

MOODS = {'home': 'waiting', **{mood: mood for mood in ('listening', 'thinking', 'speaking', 'asking', 'off')}}   # the pictures of the first page
TABS = 'today', 'people', 'names', 'permissions', 'voice', 'privacy', 'help'
PAGES = *MOODS, *TABS
CHOSEN = [word for word in sys.argv[1:] if word in PAGES]
OUT = next((Path(word).resolve() for word in sys.argv[1:] if word not in PAGES), ROOT / 'docs' / 'images')
SIZE = 1280, 800
EDGE = next((place for place in (Path(os.environ.get(part, 'C:/'), 'Microsoft/Edge/Application/msedge.exe') for part in ('ProgramFiles(x86)', 'ProgramFiles')) if place.exists()), None)
SMALLER = '''Add-Type -AssemblyName System.Drawing
$picture = [Drawing.Image]::FromFile($env:IN)
$jpg = [Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$how = New-Object Drawing.Imaging.EncoderParameters 1
$how.Param[0] = New-Object Drawing.Imaging.EncoderParameter ([Drawing.Imaging.Encoder]::Quality), ([long]88)
$picture.Save($env:OUT, $jpg, $how)
$picture.Dispose()'''
SAMPLE = '''const DATA = %s;
const live = () => [DATA.mood, DATA.mood == 'listening' ? 110 : 0, DATA.mood == 'speaking' ? Array(48).fill(60) : []];
window.pywebview = {api: new Proxy({}, {get: (_, what) => async () => what == 'start' ? {picture: DATA.picture, live: live(), busy: null} : DATA.answers[what] ?? null})};
Element.prototype.animate = () => ({});   // a picture without a window is taken after a few frames only: nothing on the way, and the seven seconds of the engine at once
addEventListener('DOMContentLoaded', () => setTimeout(() => {
  document.head.insertAdjacentHTML('beforeend', '<style>*,::before,::after{animation:none!important;transition:none!important}</style>');
  friday.live(...live()); if (DATA.tab) go(DATA.tab);
  engine.show(DATA.mood); if (DATA.tab) engine.go(placeOf(DATA.tab)); engine.size(innerWidth, innerHeight);
  for (let i = 0; i < 420; i++) { engine.level = DATA.mood == 'listening' || DATA.mood == 'speaking' ? .35 + .3 * Math.sin(i / 9) * Math.sin(i / 31) + .1 * Math.sin(i / 2.3) : 0; engine.step(1 / 60); }
  engine.draw();
}, 1500));
'''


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
    state.save_config(wake_phrase='Nova', language='english', voice='en-IN-NeerjaExpressiveNeural')
    today = time.localtime()
    for project, words in (('shop', 'The login page is ready, and all tests pass.'), ('shop', 'I fixed the total in the basket.'), ('notes', 'The search now finds Telugu words, too.')):
        diary.note(words, project, today)
    memory.note('has a dog called Bruno')
    reminders.add('45', 'check the tests')
    reminders.add('09:00', 'plan the day', 'weekday')


def sample_page(folder, name):
    """The real page, with a script before its own that answers in place of the program."""
    asked = app.App().asked
    data = {'mood': MOODS.get(name, 'waiting'), 'tab': name if name in TABS else '', 'picture': {**desk.picture(), 'by_key': True, 'talk_key': 'Ctrl+Alt+T', 'friends': ['Meera']},
            'answers': {'reminders': asked.reminders(), 'finished': asked.finished('week'), 'history': [], 'counts': [7, 1, 2], 'just_missed': [[5, '14:02:11']], 'just_refused': [], 'said': 'All tests pass. And the login page is ready.'}}
    shutil.copytree(ROOT / 'friday' / 'ui', folder, ignore=shutil.ignore_patterns('*.py', '__pycache__', 'src'))
    (folder / 'sample.js').write_text(SAMPLE % json.dumps(data), encoding='utf-8')
    page = folder / 'window.html'
    page.write_text(page.read_text(encoding='utf-8').replace('<script src="icons.js">', '<script src="sample.js"></script><script src="icons.js">'), encoding='utf-8')
    return page


def take(name):
    folder = Path(HOME, 'pages', name)
    page, raw, picture = sample_page(folder, name), folder / 'raw.png', OUT / f'{name}.jpg'
    subprocess.run([str(EDGE), '--headless=new', f'--user-data-dir={folder / "browser"}', '--no-first-run', '--host-resolver-rules=MAP * ~NOTFOUND', '--disable-background-networking', '--disable-sync', '--ignore-gpu-blocklist', '--use-angle=d3d11',
                    '--allow-file-access-from-files', f'--window-size={SIZE[0]},{SIZE[1]}', '--force-device-scale-factor=1', '--hide-scrollbars', '--virtual-time-budget=9000', f'--screenshot={raw}', page.as_uri()], capture_output=True, check=False, timeout=120)
    script = base64.b64encode(SMALLER.encode('utf-16-le')).decode()   # so that no quotation mark gets lost on the way
    done = subprocess.run([system_program(r'WindowsPowerShell\v1.0\powershell.exe'), '-NoProfile', '-NonInteractive', '-EncodedCommand', script], capture_output=True, check=False,
                          env={**os.environ, 'IN': str(raw), 'OUT': str(picture)}, creationflags=subprocess.CREATE_NO_WINDOW)
    return name, raw.exists() and not done.returncode


def main():
    if not EDGE:
        sys.exit('Microsoft Edge was not found.')
    OUT.mkdir(parents=True, exist_ok=True)
    sample_data()
    try:
        with ThreadPoolExecutor(2) as side_by_side:   # more at once would only be slower: they share the graphics chip
            for name, good in side_by_side.map(take, CHOSEN or PAGES):
                print(name, 'taken' if good else 'FAILED')
    finally:
        shutil.rmtree(HOME, ignore_errors=True)


if __name__ == '__main__':
    main()
