"""The terminals of the app: which there are, what goes on in each, and all that the page can ask about them. A terminal itself lives in a program of its own (outside/keeper.py), so it goes on when the app is closed."""
import base64
import binascii
import json
import os
import re
import secrets
import tempfile
import threading
import time
from contextlib import suppress
from pathlib import Path

from friday.logic import choices, extras
from friday.logic.channel import Refused
from friday.outside import aim, changes, claude_settings, keeper, programs, state, window
from friday.rules import settings, shells
from friday.rules.private import project_name
from friday.rules.words import clean

LIST = keeper.FOLDER / 'list.json'
WALLS = state.HOME / 'wallpapers'   # <number>.jpg, <number>-small.jpg, and list.json with their names
MOST, MOST_WALLS, MOST_FOLDERS = 30, 24, 30
LARGEST_ICON = 300_000
LARGEST_WALL, SMALL_WALL = 6_000_000, 100_000   # bytes
LONGEST_TEXT, LONGEST_WAIT = 1_000_000, 15   # letters of one paste; seconds for one look
LONGEST_NOTE, MOST_DROPPED = 2000, 20   # letters that the page writes for you into Claude's box; files at a time
SOON = 120   # seconds in which the spoken line of finished work must be there
EVERY, SELDOM = 0.7, 3   # seconds between two looks at what goes on: with their page open, and with another one
AWAY = 10   # seconds without a look: what ended meanwhile, ended at a time that nobody saw
LIT = 8     # seconds in which a terminal shows that your message just went to it
NO_NEWS = {'mood': '', 'since': 0, 'begun': 0, 'done': '', 'fresh': False}   # what goes on in one, as the app saw it last
GONE = 'This terminal is not open any more.'


# What is kept

def _kept():
    """{'terminals': [{id, name, folder, place: where you went in it, shell, ground, claude, tab: its own name, or '', pin: always at the top, and NO_NEWS}], 'usual': what is behind a new one, 'folders': {folder: when it was used}}. Whatever cannot be right is left out."""
    try:
        saved = json.loads(state.patiently(LIST.read_text, encoding='utf-8'))
        found = [{'id': str(one['id']), 'name': shells.name(one['name']), 'folder': shells.folder(one['folder']), 'place': shells.folder(one.get('place') or '') or shells.folder(one['folder']), 'shell': one['shell'] if one['shell'] in settings.OPTIONS['terminal_shell'] else 'powershell',
                  'ground': shells.ground(one.get('ground')) or shells.USUAL_GROUND, 'claude': one.get('claude') is True, 'tab': _tab(one), 'pin': one.get('pin') is True, **_news(one)} for one in saved['terminals'] if keeper.NUMBER.fullmatch(str(one['id']))]
        return {'terminals': _named([one for one in found if one['folder']]), 'usual': shells.ground(saved.get('usual')) or shells.USUAL_GROUND,
                'folders': {folder: used for folder, used in saved.get('folders', {}).items() if shells.folder(folder) and type(used) in (int, float)}}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {'terminals': [], 'usual': shells.USUAL_GROUND, 'folders': {}}


def _tab(one):
    return shells.name(one['tab']) if one.get('tab') else '' if 'tab' in one else None   # None: from before there were tabs


def _news(one):
    found = {what: one.get(what, usual) if type(one.get(what, usual)) is type(usual) else usual for what, usual in NO_NEWS.items()}
    return {**found, 'done': clean(found['done'], 40)}


def _home(one):
    return os.path.normcase(one['folder'])


def _named(found):
    """All terminals of one folder are the tabs of one project and have its name. Before there were tabs each had a name of its own: one that you chose is kept as the name of its tab."""
    first = {}
    for one in found:
        project = first.setdefault(_home(one), one['name'])
        if one['tab'] is None:
            one['tab'] = '' if re.fullmatch(re.escape(project) + r'( \d+)?', one['name']) else one['name']
        one['name'] = project
    return found


def _save(kept):
    state.before_change(LIST, dict)
    state.write_atomic(LIST, json.dumps(kept, ensure_ascii=False, indent=1))


def _shells():
    """[[program, its name]] of all that are on this computer."""
    studio, _ = programs.visual_studio()
    here = {'powershell': True, 'cmd': True, 'bash': bool(_bash()), 'vs-cmd': bool(studio), 'vs-powershell': bool(studio)}
    return [[program, shells.called(program, studio)] for program in settings.OPTIONS['terminal_shell'] if here[program]]


def _bash():
    git = changes.git()
    found = Path(git).parents[1] / 'bin' / 'bash.exe' if git else None
    return str(found) if found and found.is_file() else ''


def _icons():
    """{program: its real icon, as an address of a picture}. Windows Terminal and Git bring them along; where they are not, the page draws one."""
    git = changes.git()
    places = {**programs.shell_icons(), 'bash': Path(git).parents[1] / 'mingw64/share/git/git-for-windows.ico' if git else None}
    found = {}
    for program, file in places.items():
        with suppress(OSError):
            if file and file.stat().st_size <= LARGEST_ICON:
                kind, data = ('x-icon', shells.small_icon(file.read_bytes())) if file.suffix == '.ico' else ('png', file.read_bytes())
                if data:
                    found[program] = f'data:image/{kind};base64,{base64.b64encode(data).decode()}'
    return found


def _program(shell):
    """Its full path. Never by its name alone: a project could have a file with that name."""
    if shell == 'bash':
        if not (found := _bash()):
            raise Refused('Git Bash is not on this computer. Choose another program in the terminal settings.')
        return found
    return window.system_program('cmd.exe' if shells.kind(shell) == 'cmd' else r'WindowsPowerShell\v1.0\powershell.exe')


def recent():
    """[[name, folder, when]]: where you worked with Claude Code, and where you opened a terminal, the newest first."""
    now, passing = time.time(), tuple(os.path.normcase(folder) + os.sep for folder in (tempfile.gettempdir(), os.path.realpath(tempfile.gettempdir())))   # Windows may name it in a short form (RUNNER~1), too
    found = {}
    for folder, used in [*claude_settings.projects(), *_kept()['folders'].items()]:
        if (good := shells.folder(folder)) and not (os.path.normcase(good) + os.sep).startswith(passing):
            key = os.path.normcase(good)
            found[key] = max(found.get(key, (0, '')), (used, good))
    lines = []
    for used, folder in sorted(found.values(), reverse=True):
        if len(lines) < MOST_FOLDERS and os.path.isdir(folder):
            days = (time.mktime(time.localtime(now)[:3] + (0,) * 5 + (-1,)) - time.mktime(time.localtime(used)[:3] + (0,) * 5 + (-1,))) / 86400
            lines.append([Path(folder).name or folder, folder, shells.when(round(days), time.strftime('%A', time.localtime(used)))])
    return lines


# What goes on

class Terminals:
    """All of them, for the app. One thing after the other: the page asks from many threads."""

    def __init__(self):
        self.lock, self.now, self.claudes, self.looked = threading.RLock(), [], {}, float('-inf')
        self.seen, self.told = False, None   # whether their page is open; what the page knows

    def _one(self, number):
        return next((one for one in _kept()['terminals'] if one['id'] == number), None) or self._refuse(GONE)

    @staticmethod
    def _refuse(words):
        raise Refused(words)

    def _change(self, number, **what):
        with self.lock:
            kept = _kept()
            for one in kept['terminals']:
                if one['id'] == number:
                    one.update(what)
            _save(kept)

    def look(self):
        """[{id, name: of the project, home: its folder, tab, folder: where it is now, shell, ground, state: shell, claude or closed, alone, busy, asks, small: a click may answer it from afar, task, since, done, fresh: you have not seen that yet, result}]."""
        with self.lock:
            kept = _kept()
            programs = window.processes() if kept['terminals'] else {}
            asking = {}
            for mark in state.open_questions():
                owner = state.question_owner(mark)
                asking[owner] = state.is_small(mark) and owner not in asking
            found, changed, before = [], False, json.dumps(kept)
            away, self.looked = time.monotonic() - self.looked > AWAY, time.monotonic()
            for one in kept['terminals']:
                about = self._about(one, programs, asking)
                if about is None:   # it ended by itself, such as with `exit`
                    changed = True
                    continue
                if about['state'] != 'closed':
                    one['claude'], one['place'] = about['state'] == 'claude', about['folder']
                    self._follow(one, about, away)
                found.append({**about, 'result': '', **{what: one[what] for what in ('since', 'done', 'fresh')}})
            kept['terminals'] = [one for one in kept['terminals'] if any(one['id'] == about['id'] for about in found)]
            self._results(kept['terminals'], found)
            if changed or json.dumps(kept) != before:
                _save(kept)
            self.now = found
            return found

    def news(self):
        """(the list, the terminal your spoken message goes to, the one that just got it because you named its project) for the page, or None when it knows that already."""
        try:
            aimed = state.AIMED.read_text(encoding='utf-8')
        except OSError:
            aimed = ''
        now = self.look(), aimed, self._just_named()
        if now != self.told:
            self.told = now
            return now

    def _just_named(self):
        try:
            claude = int(state.NAMED.read_text(encoding='utf-8')) if time.time() - state.NAMED.stat().st_mtime < LIT else 0
        except (OSError, ValueError):
            return ''
        return next((number for number, inside in self.claudes.items() if claude and inside == claude), '')

    @staticmethod
    def _follow(one, about, away):
        """Notes when something else begins there. What ended while the app was closed, ended at a time that is not known."""
        mood = 'shell' if about['state'] != 'claude' else 'wants' if about['asks'] else 'busy' if about['busy'] else 'idle'
        if mood == one['mood']:
            return
        if mood == 'idle' and one['mood'] in ('busy', 'wants'):
            one.update(done='while you were away' if away else time.strftime('%H:%M'), fresh=True)
        elif mood == 'busy' and one['mood'] == 'wants':   # the same work goes on
            pass
        elif mood != 'wants' or one['mood'] != 'busy':
            one.update(done='', fresh=False, begun=int(time.time()))
        one.update(mood=mood, since=0 if away and one['mood'] else int(time.time()))

    @staticmethod
    def _results(kept, found):
        """What came out, in the words that you heard. Only where one Claude alone can have said them. Read anew each time and never kept here, so that it is gone when you delete it there."""
        if not any(one['done'] for one in kept):
            return
        said = [(f'{day} {line[:5]}', line[6:]) for day, lines in extras.ask('diary', 'finished', 'week', otherwise=[]) for line in lines]
        projects = [project_name(one['folder']) for one in kept if one['claude']]
        minute = lambda seconds: time.strftime('%Y-%m-%d %H:%M', time.localtime(seconds))
        for one, about in zip(kept, found, strict=True):
            name = project_name(one['folder'])
            if one['done'] and projects.count(name) == 1:
                begun, until = minute(one['begun']), minute(one['since'] + SOON if one['since'] else time.time())
                about['result'] = next((clean(words[len(name) + 3:], shells.LONGEST_TASK) for at, words in reversed(said) if begun <= at <= until and words.startswith(f'[{name}] ')), '')

    def _about(self, one, programs, asking):
        about = {'id': one['id'], 'name': one['name'], 'home': one['folder'], 'tab': one['tab'], 'pin': one['pin'], 'small': False, 'task': '', 'folder': one['place'], 'shell': one['shell'], 'ground': one['ground'], 'state': 'closed', 'alone': False, 'busy': False, 'asks': False}
        if not keeper.alive(one['id']):
            return about if (keeper.FOLDER / f'{one["id"]}.json').exists() else None
        try:
            facts = keeper.ask(one['id'], 'facts')
        except OSError:
            return {**about, 'state': 'shell'}
        claude = shells.claude_in(programs, facts['pid'])
        busy = bool(claude) and shells.working(facts['title'])
        self.claudes[one['id']] = claude
        return {**about, 'folder': shells.folder(facts['place']) or one['place'], 'state': 'claude' if claude else 'shell', 'alone': shells.alone(programs, facts['pid'], facts.get('inside')), 'busy': busy,
                'asks': claude in asking, 'small': asking.get(claude, False), 'task': shells.task(facts['title']) if claude else ''}

    # Opening and ending

    def _begin(self, number, shell, folder):
        if not os.path.isdir(folder):
            raise Refused('This folder is not there.')
        sign = secrets.token_hex(8)
        tools = programs.visual_studio()[1] if shell.startswith('vs-') else ''
        if shell.startswith('vs-') and not tools:
            raise Refused('Visual Studio is not on this computer any more. Choose another program in the terminal settings.')
        command, environment = shells.starts(shell, _program(shell), sign, tools)
        try:
            keeper.begin(number, {'command': command, 'folder': folder, 'sign': sign, 'environment': {'TERM': 'xterm-256color', 'COLORTERM': 'truecolor', 'TERM_PROGRAM': 'friday', **environment}, 'size': [100, 30]})
        except OSError as problem:
            state.log(f'a terminal did not start: {type(problem).__name__}')
            raise Refused('The terminal did not start. The reason is in the log.') from None

    def new(self, folder, name='', shell=''):
        """`shell`: only for this one; '' is the usual one of the settings."""
        if shell and shell not in settings.OPTIONS['terminal_shell']:
            raise Refused('That is not possible.')
        good = shells.folder(folder) or self._refuse('Give a folder on this computer, such as C:\\projects\\shop.')
        with self.lock:
            kept = _kept()
            if len(kept['terminals']) >= MOST:
                raise Refused(f'{MOST} terminals are open. End one of them first.')
            number, shell = secrets.token_hex(6), shell or state.load_config()['terminal_shell']
            self._begin(number, shell, good)
            one = {'id': number, 'name': next((other['name'] for other in kept['terminals'] if _home(other) == os.path.normcase(good)), None) or shells.name(name or Path(good).name or good[:2], [other['name'] for other in kept['terminals']]), 'folder': good, 'place': good, 'shell': shell, 'ground': kept['usual'], 'claude': False, 'tab': '', 'pin': False, **NO_NEWS}
            kept['terminals'].append(one)
            kept['folders'] = dict(sorted({**kept['folders'], good: time.time()}.items(), key=lambda used: -used[1])[:MOST_FOLDERS])
            _save(kept)
            return number

    def again(self, number):
        """Windows was shut down, and the terminal with it. It opens in the folder where you were last; the command that goes on with the old conversation is written there, and you press Enter."""
        one = self._one(number)
        if keeper.alive(number):
            return
        self._begin(number, one['shell'], one['place'] if os.path.isdir(one['place']) else one['folder'])
        if one['claude']:
            until = time.monotonic() + 8
            while not keeper.ask(number, 'facts')['place'] and time.monotonic() < until:   # the first prompt is there
                time.sleep(0.05)
            keeper.ask(number, 'type', text='claude --continue')

    def end(self, number):
        self._one(number)
        with self.lock:
            if keeper.alive(number):
                keeper.ask(number, 'end')
            else:
                state.remove(keeper.FOLDER / f'{number}.json')
            kept = _kept()
            at = next((place for place, one in enumerate(kept['terminals']) if one['id'] == number), None)
            if at is not None:
                gone = kept['terminals'][at]
                if not any(_home(one) == _home(gone) for one in kept['terminals'][:at]) and (after := next((one for one in kept['terminals'][at + 1:] if _home(one) == _home(gone)), None)):
                    kept['terminals'].remove(after)   # the next tab takes its place, so that the project stays where it is in the list
                    kept['terminals'].insert(at, after)
                kept['terminals'].remove(gone)
            _save(kept)

    def answer(self, number, choice, from_afar=False):
        """You clicked Yes or No. The question is over then, like after a key of yours, see `watch_questions` in listener.py."""
        claude = aim.claude(number)
        if not claude or not re.fullmatch('[1-9]', choice):
            raise Refused('Claude does not ask here any more.')
        marks = [mark for mark in state.open_questions() if state.question_owner(mark) == claude]
        if from_afar and not (len(marks) == 1 and state.is_small(marks[0])):   # you may not have seen all of it
            raise Refused('Open this terminal and read the question there first.')
        keeper.ask(number, 'type', text=choice)
        for mark in marks:
            state.remove(mark)

    def drop(self, number, paths):
        """Files that you let fall on a terminal: their names are written there, and nothing happens before you press Enter."""
        one = self._one(number)
        inside, facts, good = bool(aim.claude(number)), keeper.ask(number, 'facts'), [path for path in paths[:MOST_DROPPED] if os.path.isabs(path) and path.isprintable()]
        if inside or shells.alone(window.processes(), facts['pid'], facts.get('inside')):
            written = [shells.quoted(path, one['shell'], inside) for path in good]
        else:
            written = [shells.plain(path) for path in good]
        if not all(written):
            raise Refused('Another program runs in this terminal, and this name could mean something else to it. Type it yourself.')
        keeper.ask(number, 'type', text=''.join(written))

    def rename(self, number, name):
        """The project, with all its tabs."""
        with self.lock:
            kept, home = _kept(), _home(self._one(number))
            good = shells.name(name, [one['name'] for one in kept['terminals'] if _home(one) != home])
            for one in kept['terminals']:
                if _home(one) == home:
                    one['name'] = good
            _save(kept)

    def name_tab(self, number, name):
        """Without a name it is called by what runs in it."""
        home = _home(self._one(number))
        self._change(number, tab=shells.name(name, [one['tab'] for one in _kept()['terminals'] if one['id'] != number and _home(one) == home]) if clean(name) else '')

    def move_tab(self, number, beside, after):
        """Next to another tab of the same project. The project keeps its place in the list."""
        with self.lock:
            kept = _kept()
            home = _home(self._one(number))
            places = [place for place, one in enumerate(kept['terminals']) if _home(one) == home]
            tabs = [kept['terminals'][place] for place in places]
            held, other = (next((one for one in tabs if one['id'] == wanted), None) for wanted in (number, beside))
            if not other or other is held:
                return
            tabs.remove(held)
            tabs.insert(tabs.index(other) + after, held)
            for place, one in zip(places, tabs, strict=True):
                kept['terminals'][place] = one
            _save(kept)

    def project(self, name):
        """{'id'} of a terminal of this project, or {'folder'}, for a click on something that was finished there. Two projects can have the same name, so nothing is guessed."""
        homes = {}
        for folder in (*(one['folder'] for one in _kept()['terminals']), *(folder for _, folder, _ in recent())):
            if project_name(folder) == name != '?':
                homes.setdefault(os.path.normcase(folder), folder)
        if len(homes) != 1:
            raise Refused('That project is in several folders. Open it with New terminal.' if homes else 'I do not know where that project is. Open it with New terminal.')
        home, folder = next(iter(homes.items()))
        return next(({'id': one['id']} for one in _kept()['terminals'] if _home(one) == home), {'folder': folder})

    # What is behind them

    def ground(self, number, asked):
        """`number` '' means all of them, and those that come."""
        good = shells.ground(asked) or self._refuse('That is not possible.')
        if number:
            return self._change(number, ground=good)
        with self.lock:
            kept = _kept()
            kept['usual'] = good
            for one in kept['terminals']:
                one['ground'] = good
            _save(kept)

    def forget_wall(self, number):
        with self.lock:
            kept = _kept()
            for one in kept['terminals']:
                if one['ground'].get('pic') == number:
                    one['ground'] = shells.USUAL_GROUND
            if kept['usual'].get('pic') == number:
                kept['usual'] = shells.USUAL_GROUND
            _save(kept)
            known = _walls()
            known.pop(number, None)
            state.write_atomic(WALLS / 'list.json', json.dumps(known, ensure_ascii=False))
            for file in (WALLS / f'{number}.jpg', WALLS / f'{number}-small.jpg'):
                state.remove(file)


def _walls():
    try:
        saved = json.loads((WALLS / 'list.json').read_text(encoding='utf-8'))
        return {number: {'name': clean(about['name'], 40), 'light': min(1.0, max(0.0, float(about['light'])))} for number, about in saved.items() if re.fullmatch('[0-9a-f]{12}', number) and (WALLS / f'{number}.jpg').exists()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def _picture(written, largest):
    """The bytes of a picture that the page made, or Refused. The page draws every picture anew, so nothing of the file you chose is left in it, such as the place where a photo was taken."""
    try:
        data = base64.b64decode(str(written)[:largest * 2], validate=True)
    except (binascii.Error, ValueError):
        data = b''
    if len(data) > largest or not shells.jpeg(data):
        raise Refused('This picture cannot be used.')
    return data


# What the page may ask for

def answers(work):
    """A page gets words in place of an error: {'problem': ...}."""
    def asked(*details):
        try:
            return work(*details)
        except Refused as problem:
            return {'problem': str(problem)}
        except OSError as error:
            state.log(f'a terminal could not be used: {type(error).__name__}')
            return {'problem': 'The terminal does not answer.'}
    asked.__doc__ = work.__doc__
    return asked


class Asked:
    """The part of the page with the terminals. It can type there, so it can do whatever you can: that is why nothing foreign may ever become a part of the page itself."""
    _terminals = Terminals()

    @answers
    def terminals(self):
        kept = _kept()
        return {'list': self._terminals.look(), 'usual': kept['usual'], 'shells': _shells(), 'last': aim.shown().get('id', ''), 'walls': [{'id': number, **about} for number, about in _walls().items()]}

    @answers
    def terminal_icons(self):
        return _icons()

    @answers
    def terminal_folders(self):
        return recent()

    @answers
    def terminal_new(self, folder, name='', shell=''):
        number = self._terminals.new(str(folder)[:shells.LONGEST_PATH + 1], str(name)[:100], str(shell)[:20])
        return {'id': number, 'list': self._terminals.look()}

    @answers
    def terminal_again(self, number):
        self._terminals.again(str(number))
        return {'list': self._terminals.look()}

    @answers
    def terminal_end(self, number):
        self._terminals.end(str(number))
        return {'list': self._terminals.look()}

    @answers
    def terminal_name(self, number, name):
        self._terminals.rename(str(number), str(name)[:100])
        return {'list': self._terminals.look()}

    @answers
    def terminal_tab(self, number, name):
        self._terminals.name_tab(str(number), str(name)[:100])
        return {'list': self._terminals.look()}

    @answers
    def terminal_move(self, number, beside, after):
        self._terminals.move_tab(str(number), str(beside), after is True)
        return {'list': self._terminals.look()}

    @answers
    def terminal_pin(self, number, on):
        self._terminals._change(str(number), pin=on is True)
        return {'list': self._terminals.look()}

    @answers
    def terminal_seen(self, number):
        """You looked at what was finished there."""
        self._terminals._change(str(number), fresh=False)

    @answers
    def terminal_project(self, name):
        return self._terminals.project(str(name)[:100])

    @answers
    def terminal_read(self, number, at, wait):
        """What was written there after `at`; waits for news when there is none."""
        if type(at) is not int or type(wait) not in (int, float):
            raise Refused('That is not possible.')
        return keeper.ask(str(number), 'read', at=max(0, at), wait=max(0, min(wait, LONGEST_WAIT)))

    @answers
    def terminal_type(self, number, text):
        if not isinstance(text, str) or len(text) > LONGEST_TEXT:
            raise Refused('That is too long for one time.')
        keeper.ask(str(number), 'type', text=text)

    @answers
    def terminal_answer(self, number, choice, from_afar=True):
        """`from_afar`: not from the terminal itself, where you see all of it."""
        self._terminals.answer(str(number), str(choice), from_afar is not False)

    @answers
    def terminal_say(self, number, text):
        """The beginning of a message, into Claude's own box and nowhere else."""
        if not aim.write(str(number), str(text)[:LONGEST_NOTE]):
            raise Refused('Claude is not ready for a message here. Try again when its box is empty.')

    @answers
    def terminal_link(self, address):
        if not programs.open_address(address):
            raise Refused('This address cannot be opened from here.')

    @answers
    def terminal_button(self, wish):
        """You clicked "Send now" or "Cancel" while you were speaking."""
        if wish in ('send', 'cancel'):
            state.write_atomic(state.BUTTON, wish)

    @answers
    def terminal_size(self, number, cols, rows):
        if size := shells.size(cols, rows):
            keeper.ask(str(number), 'size', cols=size[0], rows=size[1])

    @answers
    def terminal_changes(self, number):
        """What changed in its project since the last commit."""
        folder = next((one['folder'] for one in self._terminals.now if one['id'] == number), '') or self._terminals._one(str(number))['folder']
        try:
            return {'files': changes.since_last_commit(folder), 'branch': clean(changes.branch(folder), 40)}
        except changes.NotKnown as reason:
            return {'files': [], 'why': str(reason)}

    @answers
    def terminal_shown(self, number, page):
        """Which terminal you see, so that your spoken words go where you look."""
        good = str(number) if keeper.NUMBER.fullmatch(str(number)) else ''
        self._terminals.seen = page is True
        state.write_atomic(aim.SHOWN, json.dumps({'id': good, 'page': page is True, 'app': os.getpid()}))

    @answers
    def terminal_ground(self, number, ground):
        self._terminals.ground(str(number), ground)

    @answers
    def terminal_usual(self):
        choices.usual_terminal()

    @answers
    def wall(self, number, small=False):
        """A picture as text that the page can show."""
        if str(number) not in _walls():
            raise Refused('This picture is not there any more.')
        return {'data': base64.b64encode((WALLS / f'{number}{"-small" if small is True else ""}.jpg').read_bytes()).decode('ascii')}

    @answers
    def wall_add(self, name, light, picture, small):
        known = _walls()
        if len(known) >= MOST_WALLS:
            raise Refused(f'There are {MOST_WALLS} pictures already. Remove one of them first.')
        if type(light) not in (int, float) or not 0 <= light <= 1:
            raise Refused('This picture cannot be used.')
        large, little, number = _picture(picture, LARGEST_WALL), _picture(small, SMALL_WALL), secrets.token_hex(6)
        WALLS.mkdir(parents=True, exist_ok=True)
        (WALLS / f'{number}.jpg').write_bytes(large)
        (WALLS / f'{number}-small.jpg').write_bytes(little)
        state.write_atomic(WALLS / 'list.json', json.dumps({**known, number: {'name': clean(str(name), 40) or 'Your picture', 'light': light}}, ensure_ascii=False))
        return {'id': number}

    @answers
    def wall_gone(self, number):
        if re.fullmatch('[0-9a-f]{12}', str(number)):
            self._terminals.forget_wall(str(number))
