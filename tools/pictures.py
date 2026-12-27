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
TERMINALS = {'terminal': '', 'changes': 'terms.acts.diff(null, terms.panes[0])', 'background': 'terms.acts.bg()', 'browser': 'web.put(); document.querySelector(".hold_").innerHTML = SHOP'}   # and what is clicked there
TABS = {'names': 'listening', 'voice': 'speaking', **{page: page for page in ('today', 'people', 'memory', 'safety', 'help')}}   # the first two are called differently, because `listening` is a mood, too
PAGES = *MOODS, *TERMINALS, *TABS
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
const SHOP = `<div style="position:absolute;inset:0;background:#fdf6ea;color:#1c2230;text-shadow:none;font:17px Segoe UI"><div style="padding:18px 28px;background:#fffaf2;border-bottom:1px solid #e6dfd3;color:#8a4a1c;font-weight:600;font-size:21px">My shop</div><div style="width:320px;margin:56px auto;padding:30px;background:#fff;border-radius:18px;box-shadow:0 16px 50px -20px #5a3a1a55;display:grid;gap:16px"><b style="font-size:32px">Sign in</b><span>Email<i style="display:block;margin-top:4px;padding:9px 12px;border:1.5px solid #c9bfb0;border-radius:10px;font-style:normal">nova@shop.example</i></span><i style="padding:12px;border-radius:10px;background:#a4531b;color:#fff;text-align:center;font-style:normal">Sign in</i></div></div>`;   // stands where the program draws the website
const live = () => [DATA.mood, DATA.mood == 'listening' ? 110 : 0, DATA.mood == 'speaking' ? Array(48).fill(60) : []];
window.pywebview = {api: new Proxy({}, {get: (_, what) => async (...asked) => what == 'terminal_read' ? asked[1] && asked[2] ? new Promise(() => {}) : {...DATA.answers[what], pieces: asked[1] ? [] : DATA.answers[what].pieces[asked[0][0]] ?? []} : what == 'start' ? {picture: DATA.picture, live: live(), busy: null} : DATA.answers[what] ?? null})};
Element.prototype.animate = () => ({});   // a picture without a window is taken after a few frames only: nothing on the way, and the seven seconds of the engine at once
addEventListener('DOMContentLoaded', () => setTimeout(() => {
  document.head.insertAdjacentHTML('beforeend', '<style>*,::before,::after{animation:none!important;transition:none!important}</style>');
  friday.live(...live()); if (DATA.tab) go(DATA.tab);
  engine.show(DATA.tab == 'terminal' ? 'thinking' : DATA.mood); if (DATA.tab) engine.go(placeOf(DATA.tab)); engine.size(innerWidth, innerHeight);
  for (let i = 0; i < 420; i++) { engine.level = DATA.mood == 'listening' || DATA.mood == 'speaking' ? .35 + .3 * Math.sin(i / 9) * Math.sin(i / 31) + .1 * Math.sin(i / 2.3) : 0; engine.step(1 / 60); }
  engine.draw(); setTimeout(() => { DATA.click && eval(DATA.click); }, 1500);
}, 1500));
'''


def terminals():
    """What the Terminal page gets: four projects, one of them with three tabs, and in the first one Claude Code at work."""
    grey, green, blue, bold, off = '\x1b[38;5;246m', '\x1b[38;5;114m', '\x1b[38;5;111m', '\x1b[1m', '\x1b[0m'
    screen = [f'PS C:\\projects\\shop> \x1b[93mclaude{off}', '', f' {bold}Claude Code{off}', f' {grey}C:\\projects\\shop{off}', '', f'{grey}> The total in the basket is wrong when a coupon is used. Please fix it.{off}', '',
              f'{blue}●{off} I will look at how the total is counted.', '', f'{green}●{off} {bold}Read{off}(src/basket.js)', f'  {grey}⎿  Read 84 lines{off}', '', f'{green}●{off} {bold}Update{off}(src/basket.js)', f'  {grey}⎿  Added 3 lines, removed 1 line{off}', '',
              f'{green}●{off} {bold}Bash{off}(npm test)', f'  {grey}⎿  24 tests passed{off}', '', f'{blue}●{off} The coupon was taken off before the tax was added. Now it comes last,', '  and a new test watches over it.', '', f'{blue}✻{off} {grey}Working… (42s){off}', '', f'{grey}{"─" * 96}{off}', '> ', f'{grey}{"─" * 96}{off}']
    one = lambda number, name, **more: {'id': str(number) * 12, 'name': name, 'home': f'C:\\projects\\{name}', 'tab': '', 'pin': False, 'small': False, 'task': '', 'since': int(time.time()) - number * 240, 'fresh': False, 'result': '', 'folder': f'C:\\projects\\{name}', 'shell': 'powershell', 'ground': {'kind': 'app', 'dark': 66}, 'state': 'claude', 'alone': True, 'busy': False, 'asks': False, 'done': '', **more}
    asks = ['> Put the new timetable on the page', '', f'{grey}{"─" * 100}{off}', ' Bash command', '', '   npm test', '   Run the tests of the project', '', ' Do you want to proceed?', f' {blue}❯ 1. Yes{off}', '   2. No, and tell Claude what to do differently (esc)', '']
    drawn = lambda lines: [[100, 34, base64.b64encode('\r\n'.join(lines).encode()).decode()]]
    changed = [{'file': 'src/basket.js', 'new': False, 'more': False, 'lines': [[' ', 41, 'export function total(items, coupon) {'], [' ', 42, '  const sum = items.reduce((all, item) => all + item.price, 0)'], ['-', 43, '  return (sum - coupon) * TAX'], ['+', 43, '  const taxed = sum * TAX'],
                ['+', 44, '  // the coupon comes off last'], ['+', 45, '  return Math.max(0, taxed - coupon)'], [' ', 46, '}']]},
               {'file': 'test/basket.test.js', 'new': True, 'more': False, 'lines': [['+', 1, "import {total} from '../src/basket.js'"], ['+', 2, ''], ['+', 3, "test('a coupon comes off after the tax', () => {"], ['+', 4, '  expect(total([{price: 100}], 10)).toBe(109)'], ['+', 5, '})']]}]
    tab = {'id': 'a', 'title': 'My shop', 'words': 'localhost:5173', 'sign': 'home', 'site': 'localhost', 'address': 'http://localhost:5173/', 'busy': False, 'back': True, 'on': False, 'dead': False, 'by': '1' * 12, 'name': 'shop'}
    return {'browser': {'tabs': [tab, {**tab, 'id': 'b', 'title': 'Forms in HTML', 'by': '', 'name': '', 'site': 'example.com'}], 'here': 'a', 'whole': False, 'using': [{'id': '1' * 12, 'name': 'shop'}], 'asks': None},
            'terminals': {'list': [one(1, 'shop', busy=True, task='Fix the total in the basket'), {**one(4, 'shop', state='shell'), 'tab': 'Website'}, {**one(5, 'shop', state='shell'), 'tab': 'Tests'}, one(2, 'notes', done='14:02', fresh=True, task='Search Telugu words', result='The search now finds Telugu words, too'),
            one(3, 'website', asks=True, small=True, task='Put the new timetable on the page'), one(6, 'recipes', task='Add a photo to every recipe')], 'usual': {'kind': 'app', 'dark': 66}, 'shells': [['powershell', 'Windows PowerShell'], ['cmd', 'Command Prompt'], ['bash', 'Git Bash']], 'walls': [], 'last': '1' * 12}, 'terminal_changes': {'files': changed, 'branch': 'main'}, 'terminal_folders': [['shop', 'C:\\projects\\shop', 'Today'], ['notes', 'C:\\projects\\notes', 'Yesterday'], ['blog', 'C:\\projects\\blog', 'Last week']],
            'terminal_read': {'at': 1, 'pieces': {'1': drawn(screen), '3': drawn(asks)}, 'gone': False, 'over': False}}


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
    data = {'mood': MOODS.get(name, 'waiting'), 'tab': TABS.get(name) or ('terminal' if name in TERMINALS else ''), 'click': TERMINALS.get(name, ''), 'picture': {**desk.picture(), 'by_key': True, 'talk_key': 'Ctrl+Alt+T', 'friends': ['Meera']},
            'answers': {**terminals(), 'reminders': asked.reminders(), 'finished': asked.finished('week'), 'history': [], 'counts': [7, 1, 2], 'just_missed': [[5, '14:02:11']], 'just_refused': [], 'said': 'All tests pass. And the login page is ready.'}}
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
