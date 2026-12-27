"""What is right for a terminal in the app: which folder, which name, which picture, how a path is written there, and whether Claude Code is in it. The page, a program in the terminal and a project choose most of these words."""
import re
from pathlib import PureWindowsPath

from friday.rules.words import clean

_YEARS = {'2017': 15, '2019': 16, '2022': 17}   # Visual Studio was named after years; its folders since then have the number itself
LONGEST_NAME, LONGEST_PATH, LONGEST_TASK = 24, 240, 120
KINDS = 'app', 'none', 'pic'   # what is behind a terminal: the ring, nothing, a picture
USUAL_GROUND = {'kind': 'app', 'dark': 66}
DARKEST, RING_DARK = 92, 35    # per cent; the text must stay readable before the ring, which cannot be measured like a picture
PICTURE = re.compile(r'[0-9a-f]{12}|sample-[1-3]')
WIDEST, HIGHEST = 2560, 1600
_NO_FOLDER = re.compile(r'[\x00-\x1f"<>|?*]|[\u2028\u2029\u202a-\u202e\u2066-\u2069]')
_DEVICE = re.compile(r'(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?')
_WORKING = re.compile('[\u25d0-\u25d3\u2800-\u28ff]')   # Claude Code begins the title with a turning circle while it works, and with a star when it is ready


CLAUDE_SIGN = re.compile('[\u25d0-\u25d3\u2800-\u28ff\u2720-\u274b\u00b7*]\\s')   # and only a title that begins like this is one of Claude Code


def folder(text):
    """The path of a folder on a drive of this computer, or ''. No network: only looking at such a path would send your Windows sign-in to whoever chose it."""
    text = str(text).strip().strip('"').replace('/', '\\')
    if not re.match(r'[A-Za-z]:\\', text) or len(text) > LONGEST_PATH or _NO_FOLDER.search(text) or ':' in text[2:]:
        return ''
    parts = PureWindowsPath(text).parts
    return '' if any(_DEVICE.fullmatch(part) for part in parts[1:]) or '..' in parts else str(PureWindowsPath(text))


def name(wanted, others=()):
    """How a terminal is called: short and clean, and never like another one, because the name says where your words go."""
    short = clean(str(wanted), LONGEST_NAME) or 'terminal'
    found, count = short, 1
    while found in others:
        count += 1
        found = f'{short[:LONGEST_NAME - 3]} {count}'
    return found


def size(cols, rows):
    """Whole numbers that a terminal can have, or None."""
    return (max(20, min(500, cols)), max(5, min(300, rows))) if type(cols) is int and type(rows) is int else None


def ground(asked):
    """What is behind a terminal, or None when it is nothing that can be there."""
    if not isinstance(asked, dict) or asked.get('kind') not in KINDS:
        return None
    if asked['kind'] == 'none':
        return {'kind': 'none'}
    dark = asked.get('dark')
    if type(dark) not in (int, float) or not 0 <= dark <= DARKEST:
        return None
    if asked['kind'] == 'app':
        return {'kind': 'app', 'dark': round(max(RING_DARK, dark))}
    picture = asked.get('pic')
    return {'kind': 'pic', 'pic': picture, 'dark': round(dark)} if isinstance(picture, str) and PICTURE.fullmatch(picture) else None


def address(text):
    """An address on the internet that may be handed to your browser, or ''. Never a file or a program."""
    text = str(text)
    return text if re.fullmatch(r"https?://[A-Za-z0-9\[][!#-;=?-\[\]_a-z~%]{0,1999}", text) else ''


def kind(program):
    """Which of the three it is underneath: those of Visual Studio are the usual ones with the tools of Visual Studio in them."""
    return program.removeprefix('vs-')


def studio_number(folder):
    """How new a Visual Studio is, from the name of its folder (2022, 18), or 0 for a folder that is something else."""
    return _YEARS.get(folder) or (int(folder) if re.fullmatch('[1-9][0-9]', folder) else 0)


def called(program, studio=''):
    """Its name in the menu. `studio`: the name of the folder of Visual Studio."""
    return {'powershell': 'Windows PowerShell', 'cmd': 'Command Prompt', 'bash': 'Git Bash', 'vs-cmd': f'Developer Command Prompt for VS {studio}', 'vs-powershell': f'Developer PowerShell for VS {studio}'}[program]


def quoted(path, program, claude=False):
    """A dropped file as one word for whoever reads the line. A name such as `$(calc)` must stay a name when you press Enter."""
    program = kind(program)
    if claude or program == 'cmd':
        return f'"{path}" '
    if program == 'bash':
        return "'" + path.replace("'", "'\\''") + "' "
    return "'" + re.sub("(['\u2018\u2019\u201a\u201b])", r'\1\1', path) + "' "   # PowerShell takes the curly ones for the same sign


def plain(path):
    """The same for a program that is not known: only a name that means nothing else to any of them, or ''. English letters only: others can become a quotation mark or a `|` in a program that is not made for them."""
    return f'"{path}" ' if re.fullmatch(r'[A-Za-z0-9 _:\\.-]*[A-Za-z0-9 _.-]', path) else ''


def working(title):
    return bool(_WORKING.match(title))


def task(title):
    """What Claude Code works on, as it says itself in the title of its terminal, or ''."""
    said = clean(re.sub('^[^\\w\\s]+\\s', '', title.strip()), LONGEST_TASK) if CLAUDE_SIGN.match(title) else ''
    return '' if said.lower() in ('claude code', 'claude') else said


def below(programs, pid, above):
    """Whether `pid` was started, by whatever steps, by `above`. `programs`: window.processes."""
    seen = set()
    while pid in programs and pid not in seen:
        if pid == above:
            return True
        seen.add(pid)
        pid = programs[pid][0]
    return False


def claude_in(programs, shell):
    """The number of the Claude Code that runs in this terminal, or 0. `programs`: window.processes. Of several the one that stands above the others: it has the screen."""
    best, nearest = 0, 99
    for pid, (_, called) in programs.items():
        steps, at = 0, pid
        while called == 'claude.exe' and at in programs and at != shell and steps < 40:
            at, steps = programs[at][0], steps + 1
        if called == 'claude.exe' and at == shell and steps < nearest:
            best, nearest = pid, steps
    return best


def alone(programs, shell, inside):
    """Whether nothing else runs in this terminal: another program there takes pasted lines and quotation marks in its own way. `inside`: the numbers of all that was started in it, or None when that is not known, which means no."""
    others = set(inside or ()) - {shell}
    if shell not in (inside or ()):
        return False
    return not others or len(others) == 1 and programs.get(shell, (0, ''))[1] == 'bash.exe' and programs.get(*others) == (shell, 'bash.exe')   # Git Bash is a small program that starts the real one


def jpeg(data):
    """(width, height) of a picture as the page makes it, or None. Nothing else may be in it, such as the place where a photo was taken."""
    if not data.startswith(b'\xff\xd8\xff') or not data.endswith(b'\xff\xd9'):
        return None
    at = 2
    while at + 9 < len(data) and data[at] == 0xff:
        kind, long = data[at + 1], int.from_bytes(data[at + 2:at + 4])
        if kind == 0xda or 0xe1 <= kind <= 0xef and kind != 0xe2 or kind == 0xfe or long < 2:   # the picture began without a size; notes of a camera; a comment
            return None
        if kind in (0xc0, 0xc1, 0xc2):
            high, wide = int.from_bytes(data[at + 5:at + 7]), int.from_bytes(data[at + 7:at + 9])
            return (wide, high) if 0 < wide <= WIDEST and 0 < high <= HIGHEST else None
        at += 2 + long
    return None


_ONLY_WINDOWS = 'NoDefaultCurrentDirectoryInExePath'   # with it Windows does not look for a program in the folder you are in


def small_icon(data):
    """An .ico file with only one of its pictures, the smallest that has 32 points or more; b'' when there is none."""
    entries = [data[at:at + 16] for at in range(6, 6 + 16 * int.from_bytes(data[4:6], 'little'), 16)] if data[:4] == b'\0\0\1\0' else []
    for one in sorted((one for one in entries if len(one) == 16 and (one[0] or 256) >= 32), key=lambda one: one[0] or 256):
        size, begin = int.from_bytes(one[8:12], 'little'), int.from_bytes(one[12:], 'little')
        if 0 < size and begin + size <= len(data):
            return data[:4] + b'\1\0' + one[:12] + (22).to_bytes(4, 'little') + data[begin:begin + size]
    return b''


def starts(program, where, sign, tools=''):
    """(the command line, what must stand in its environment). Each of them says after every command which folder it is in; the app reads that, and you do not see it. `where`: its full path. `sign`: a secret word before the folder. Any text on the screen could name a folder, only the shell knows the word. `tools`: the folder Common7\\Tools of Visual Studio, for the two that need it. Its script calls `reg` and others by their name alone, and a project could have a `reg.bat`: so until it is done nothing is taken from the project's folder. After that it is as in every other one."""
    safe = {_ONLY_WINDOWS: '1'} if tools else {}
    if kind(program) == 'cmd':
        return [where, '/k', *(['call', f'{tools}\\VsDevCmd.bat', '-no_logo', '&', 'set', f'{_ONLY_WINDOWS}='] if tools else [])], {'PROMPT': f'$e]9;9;{sign};$P$e\\$P$G', **safe}
    if program == 'bash':
        return [where, '--login', '-i'], {'CHERE_INVOKING': '1', 'PROMPT_COMMAND': rf'printf "\033]9;9;{sign};%s\007" "$(pwd -W)"'}
    # As the entry in the Start menu does it: a module, because Windows does not run script files before you allow them
    studio = f"Import-Module '{tools}\\Microsoft.VisualStudio.DevShell.dll'; Enter-VsDevShell -VsInstallPath '{PureWindowsPath(tools).parents[1]}' -SkipAutomaticLocation -DevCmdArguments '-no_logo' | Out-Null; Remove-Item Env:{_ONLY_WINDOWS} -ErrorAction Ignore; " if tools else ''
    return [where, '-NoLogo', '-NoExit', '-Command', studio + '$global:promptBefore = $function:prompt; function global:prompt { "$([char]27)]9;9;' + sign + ';$($PWD.ProviderPath)$([char]7)" + (& $global:promptBefore) }'], safe


def when(days, weekday):
    """How long ago a project was used, in words."""
    return 'Today' if days <= 0 else 'Yesterday' if days == 1 else weekday if days < 7 else 'Last week' if days < 14 else f'{days // 7} weeks ago' if days < 60 else 'Long ago'


# What changed

MOST_FILES, MOST_LINES, LONGEST_LINE = 60, 400, 400


def _file(called, new=False):
    return {'file': called, 'new': new, 'lines': [], 'more': False}


def _line(into, sign, number, text):
    if len(into['lines']) >= MOST_LINES:
        into['more'] = True
    else:
        into['lines'].append([sign, number, text[:LONGEST_LINE]])


def changes(diff):
    """[{file, new, lines: [[' ', '-' or '+', its number, the line]], more}] of what Git writes. The numbers in each @@ say how many lines follow: a line of the file itself can look like a new head."""
    found, old, new, left_old, left_new = [], 0, 0, 0, 0
    for line in diff.split('\n'):
        if left_old > 0 or left_new > 0:
            sign, text = line[:1] or ' ', line[1:].rstrip('\r')
            if sign == '\\':
                continue
            _line(found[-1], sign, old if sign == '-' else new, text)
            old, left_old = old + (sign != '+'), left_old - (sign != '+')
            new, left_new = new + (sign != '-'), left_new - (sign != '-')
        elif head := re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', line):
            if found:
                old, new = int(head[1]), int(head[3])
                left_old, left_new = int(head[2] or 1), int(head[4] or 1)
        elif begins := re.match(r'diff --git a/(.*) b/\1$', line):
            if len(found) >= MOST_FILES:
                break
            found.append(_file(begins[1]))
        elif found and line.startswith('new file mode'):
            found[-1]['new'] = True
    return found


def new_file(called, text):
    """A file that Git does not know yet: every line is new."""
    found = _file(called, True)
    for number, line in enumerate(text.split('\n')[:MOST_LINES + 1], 1):
        _line(found, '+', number, line.rstrip('\r'))
    if found['lines'] and not found['lines'][-1][2] and not found['more']:
        found['lines'].pop()   # the end of the last line is no line
    return found
