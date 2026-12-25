"""The assistant goes by the name you gave it: in the title, the icon and the Start menu. Only the `friday` command keeps its name,
because Claude Code and the guides use it."""
import ctypes
import hashlib
import os
import re
import struct
import subprocess
import tempfile
import unicodedata
from ctypes import wintypes
from pathlib import Path

from friday.outside import state
from friday.outside.window import system_program

GREETINGS = {'hey', 'hi', 'hello', 'ok', 'okay'}
ICONS, MADE = state.HOME / 'icons', state.HOME / 'start-menu.txt'   # MADE: the name of the entry that is there now
# A copy that is only for trying something out must not touch your real Start menu.
START_MENU = state.HOME / 'start-menu' if os.environ.get('FRIDAY_HOME') else Path(os.environ['APPDATA']) / 'Microsoft/Windows/Start Menu/Programs'
SIZES = (16, 24, 32, 48, 64, 256)
PINS = {   # letters built from pins, like the wall; every other script is drawn with a font
    'A': '.##. #..# #### #..# #..#', 'B': '###. #..# ###. #..# ###.', 'C': '.### #... #... #... .###', 'D': '###. #..# #..# #..# ###.',
    'E': '#### #... ###. #... ####', 'F': '#### #... ###. #... #...', 'G': '.### #... #.## #..# .###', 'H': '#..# #..# #### #..# #..#',
    'I': '### .#. .#. .#. ###', 'J': '..## ...# ...# #..# .##.', 'K': '#..# #.#. ##.. #.#. #..#', 'L': '#... #... #... #... ####',
    'M': '#...# ##.## #.#.# #...# #...#', 'N': '#...# ##..# #.#.# #..## #...#', 'O': '.##. #..# #..# #..# .##.', 'P': '###. #..# ###. #... #...',
    'Q': '.##. #..# #..# #.#. .#.#', 'R': '###. #..# ###. #.#. #..#', 'S': '.### #... .##. ...# ###.', 'T': '##### ..#.. ..#.. ..#.. ..#..',
    'U': '#..# #..# #..# #..# .##.', 'V': '#...# #...# #...# .#.#. ..#..', 'W': '#...# #...# #.#.# ##.## #...#', 'X': '#...# .#.#. ..#.. .#.#. #...#',
    'Y': '#...# .#.#. ..#.. ..#.. ..#..', 'Z': '#### ...# .##. #... ####',
}
DRAW = r'''
Add-Type -AssemblyName System.Drawing
function Get-Round($x, $y, $w, $h, $r) {
  $p = New-Object Drawing.Drawing2D.GraphicsPath; $d = 2 * $r
  $p.AddArc($x, $y, $d, $d, 180, 90); $p.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
  $p.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90); $p.AddArc($x, $y + $h - $d, $d, $d, 90, 90); $p.CloseFigure(); $p
}
$blue = New-Object Drawing.SolidBrush ([Drawing.ColorTranslator]::FromHtml('#1526e6'))
$deep = New-Object Drawing.SolidBrush ([Drawing.ColorTranslator]::FromHtml('#0a128c'))
$white = [Drawing.Brushes]::White
foreach ($n in $env:SIZES.Split(' ')) {
  $image = New-Object Drawing.Bitmap ([int]$n), ([int]$n)
  $g = [Drawing.Graphics]::FromImage($image); $g.SmoothingMode = 'AntiAlias'; $g.ScaleTransform([int]$n / 64, [int]$n / 64)
  $g.FillPath($blue, (Get-Round 1 1 62 62 15))
  if ($env:PINS) {
    $rows = $env:PINS.Split(' '); $left = (64 - ($rows[0].Length * 9.4 - 1)) / 2
    foreach ($look in @(@($deep, 1.8), @($white, 0))) {
      for ($j = 0; $j -lt 5; $j++) { for ($i = 0; $i -lt $rows[$j].Length; $i++) { if ($rows[$j][$i] -eq '#') {
        $g.FillPath($look[0], (Get-Round ($left + $i * 9.4 + $look[1]) (9 + $j * 9.4 + $look[1]) 8.4 8.4 1.6)) } } }
    }
  } else {
    $path = New-Object Drawing.Drawing2D.GraphicsPath
    $path.AddString($env:LETTER, (New-Object Drawing.FontFamily 'Nirmala UI'), 1, 100, (New-Object Drawing.PointF 0, 0), [Drawing.StringFormat]::GenericTypographic)
    $box = $path.GetBounds(); $size = 42 / [Math]::Max($box.Width, $box.Height)
    foreach ($look in @(@($deep, 1.8), @($white, 0))) {
      $copy = $path.Clone(); $m = New-Object Drawing.Drawing2D.Matrix
      $m.Translate(32 + $look[1], 32 + $look[1]); $m.Scale($size, $size); $m.Translate(-$box.X - $box.Width / 2, -$box.Y - $box.Height / 2)
      $copy.Transform($m); $g.FillPath($look[0], $copy)
    }
  }
  $g.Dispose(); $image.Save((Join-Path $env:FOLDER "$n.png")); $image.Dispose()
}
'''
LINK = ('$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:LINK); $s.TargetPath = $env:PROGRAM; $s.Arguments = $env:ARGUMENTS; '
        '$s.IconLocation = $env:ICON; $s.WorkingDirectory = $env:FOLDER; $s.Description = "Voice assistant for Claude Code"; $s.Save()')


def app_name(config=None):
    """What it is called: "Hey Nova" is how you call it, its name is Nova."""
    words = (config or state.load_config())['wake_phrase'].split()
    return ' '.join(words[1:] if len(words) > 1 and words[0].lower().strip(',') in GREETINGS else words)


def first_letter(name):
    """The first letter as you see it: in Indian scripts together with its vowel sign."""
    letters = [letter for letter in name if not letter.isspace()]
    found = ''
    for letter in letters:
        joins = found and (unicodedata.category(letter)[0] == 'M' or unicodedata.name(found[-1], '').endswith('SIGN VIRAMA'))
        if found and not joins:
            break
        found += letter
    return found.upper() or '?'


def _powershell(script, **details):
    subprocess.run([system_program(r'WindowsPowerShell\v1.0\powershell.exe'), '-NoProfile', '-NonInteractive', '-Command', script], env={**os.environ, **details}, check=True, timeout=60,
                   stdin=subprocess.DEVNULL, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)


def icon(name):
    """The icon file for this name. It is drawn once. Each letter has its own file, because Windows remembers icons by their file name."""
    letter = first_letter(name)
    if letter == 'F':
        return state.ROOT / 'friday' / 'ui' / 'friday.ico'
    file = ICONS / f'{hashlib.sha256(letter.encode()).hexdigest()[:16]}.ico'
    if file.exists():
        return file
    try:
        with tempfile.TemporaryDirectory() as folder:
            _powershell(DRAW, SIZES=' '.join(map(str, SIZES)), PINS=PINS.get(letter, ''), LETTER=letter, FOLDER=folder)
            pictures = [(Path(folder) / f'{size}.png').read_bytes() for size in SIZES]
    except Exception as error:   # a name must work without its own icon, too
        state.log(f'no icon for this name: {error!r}')
        return state.ROOT / 'friday' / 'ui' / 'friday.ico'
    head, place = struct.pack('<3H', 0, 1, len(SIZES)), 6 + 16 * len(SIZES)
    for size, data in zip(SIZES, pictures, strict=False):
        head += struct.pack('<4B2H2I', size % 256, size % 256, 0, 0, 1, 32, len(data), place)
        place += len(data)
    ICONS.mkdir(parents=True, exist_ok=True)
    part = file.with_suffix('.part')
    part.write_bytes(head + b''.join(pictures))
    part.replace(file)
    return file


def _ours(link):
    """Only an entry that opens this program may be replaced or removed."""
    try:
        return 'run.py app open'.encode('utf-16-le') in link.read_bytes() or 'run.py" app open'.encode('utf-16-le') in link.read_bytes()
    except OSError:
        return False


def _made():
    try:
        return MADE.read_text(encoding='utf-8').splitlines()
    except OSError:
        return []


def forget_start_menu():
    for name in {*_made()[:1], 'Friday'}:   # Friday: made before the entry followed the name
        if _ours(link := START_MENU / f'{name}.lnk'):
            link.unlink(missing_ok=True)
    MADE.unlink(missing_ok=True)


def follow_name(again=False):
    """You find it in the Start menu under its present name."""
    name = app_name()
    title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ', name).strip(' .') or 'Friday'
    if (START_MENU / f'{title}.lnk').exists() and not _ours(START_MENU / f'{title}.lnk'):   # you called it Chrome, for example
        title += ' voice assistant'
    if not again and _made() == [title, str(state.ROOT)] and (START_MENU / f'{title}.lnk').exists():
        return title
    program, *arguments = state.python('app', 'open', window=True)
    START_MENU.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        link = Path(folder) / 'new.lnk'   # Windows' own tool cannot save under a name in every script
        _powershell(LINK, LINK=str(link), PROGRAM=program, ARGUMENTS=subprocess.list2cmdline(arguments), ICON=str(icon(name)), FOLDER=str(state.ROOT))
        data = link.read_bytes()
    forget_start_menu()
    (START_MENU / f'{title}.lnk').write_bytes(data)
    state.write_atomic(MADE, f'{title}\n{state.ROOT}')
    return title


# The task bar

class _Guid(ctypes.Structure):
    _fields_ = [('bytes', ctypes.c_ubyte * 16)]


class _Key(ctypes.Structure):
    _fields_ = [('group', _Guid), ('number', wintypes.DWORD)]


class _Value(ctypes.Structure):
    _fields_ = [('kind', ctypes.c_ushort), ('rest', ctypes.c_ushort * 3), ('text', ctypes.c_wchar_p), ('more', ctypes.c_void_p)]


def _guid(text):
    made = _Guid()
    ctypes.windll.ole32.CLSIDFromString(text, ctypes.byref(made))
    return made


def taskbar_id(name):
    """Never shown. Windows keeps one icon for each of these, so every name has its own."""
    return f'Friday.VoiceAssistant.{hashlib.sha256(name.encode()).hexdigest()[:12]}'


def tell_taskbar(handle, name):
    """What the task bar shows for this window, and what it starts when you pin it."""
    store = ctypes.c_void_p()
    if ctypes.windll.shell32.SHGetPropertyStoreForWindow(wintypes.HWND(handle), ctypes.byref(_guid('{886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99}')), ctypes.byref(store)):
        return
    methods = ctypes.cast(ctypes.cast(store, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    put = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(_Key), ctypes.POINTER(_Value))(methods[6])
    release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(methods[2])
    group = _guid('{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}')
    command = subprocess.list2cmdline(state.python('app', 'open', window=True))
    for number, text in ((5, taskbar_id(name)), (2, command), (4, name), (3, f'{icon(name)},0')):   # ID, command, name, icon
        put(store, ctypes.byref(_Key(group, number)), ctypes.byref(_Value(31, text=text)))
    release(store)
