"""Adds the assistant to your Claude Code user settings, which apply to every project, and takes it out again."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from friday.outside.state import HOME, python, ROOT, write_atomic


def _place():
    """Where Claude Code itself looks: you may have moved its folder. A copy that is only for trying something out must not touch your real settings."""
    if os.environ.get('FRIDAY_HOME'):
        return HOME / 'claude-settings.json'
    return Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude') / 'settings.json'


SETTINGS = _place()
PREVIOUS = HOME / 'previous-voice.json'
SCRIPT = ROOT / 'friday' / 'hook.py'
BROWSER = 'friday-browser'   # the name of the tools for the browser of the app, see web_tools.py
COPIES = 20   # of the settings, beside the very first
EVENTS = {   # event: (what hook.py is told, which kinds of the event)
    'UserPromptSubmit': ('prompt', None), 'Stop': ('stop', None), 'StopFailure': ('failed', None),
    'Interrupt': ('interrupted', None), 'SessionEnd': ('interrupted', None), 'PermissionRequest': ('ask', None),
    'Notification': ('shown', 'permission_prompt|elicitation_dialog|elicitation_url_dialog'),
}


def projects():
    """[(folder, when it was used last)] of the projects that Claude Code knows on this computer; only the names of the folders are read."""
    folder = SETTINGS.parent
    listed = folder / '.claude.json' if os.environ.get('FRIDAY_HOME') or os.environ.get('CLAUDE_CONFIG_DIR') else Path.home() / '.claude.json'
    try:
        known = list(json.loads(listed.read_text(encoding='utf-8'))['projects'])
    except (OSError, ValueError, KeyError, TypeError):
        return []
    found = []
    for project in known:
        try:
            found.append((project, (folder / 'projects' / re.sub('[^A-Za-z0-9]', '-', project)).stat().st_mtime))
        except OSError:
            found.append((project, 0.0))
    return found


def _is_ours(hook):
    return any(str(part).replace('\\', '/').endswith('friday/hook.py') for part in hook.get('args') or [])


def without_friday(settings):
    hooks = {}
    for event, groups in settings.get('hooks', {}).items():
        kept = []
        for group in groups:
            others = [hook for hook in group.get('hooks', []) if not _is_ours(hook)]
            if others or not group.get('hooks'):
                kept.append({**group, 'hooks': others})
        if kept:
            hooks[event] = kept
    result = {key: value for key, value in settings.items() if key != 'hooks'}
    return {**result, 'hooks': hooks} if hooks else result


def with_friday(settings, python):
    result = without_friday(settings)
    hooks = dict(result.get('hooks', {}))
    for event, (argument, matcher) in EVENTS.items():
        ours = {'type': 'command', 'command': str(python), 'args': ['-I', str(SCRIPT), argument], 'timeout': 40 if argument == 'ask' else 10}
        hooks[event] = [*hooks.get(event, []), {**({'matcher': matcher} if matcher else {}), 'hooks': [ours]}]
    return {**result, 'hooks': hooks}


def _read(path):
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}


def _write(path, settings, keep_old=True):
    if keep_old and path.exists():
        backup = HOME / 'backup' / f'settings-{time.strftime("%Y%m%d-%H%M%S")}.json'
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)
        for old in sorted(backup.parent.glob('settings-*.json'))[1:-COPIES]:   # they can hold keys, so not more than needed. The first one is from before the assistant came
            old.unlink(missing_ok=True)
    write_atomic(path, json.dumps(settings, indent=2, ensure_ascii=False) + '\n', lasting=True)


def read(path=SETTINGS):
    return _read(path)


def connected(settings):
    """Whether every event leads to this very folder, with a Python that is there."""
    def ours(event):
        return [hook for group in settings.get('hooks', {}).get(event, []) for hook in group.get('hooks', []) if _is_ours(hook)]
    return all(any(str(SCRIPT) in hook['args'] and Path(hook['command']).exists() for hook in ours(event)) for event in EVENTS)


def other_copy(settings):
    """The folder of another copy of the assistant that Claude Code uses in place of this one, when that is still there, or None."""
    scripts = [Path(part) for groups in settings.get('hooks', {}).values() for group in groups for hook in group.get('hooks', []) if _is_ours(hook) for part in hook['args'] if str(part).replace('\\', '/').endswith('friday/hook.py')]
    others = [script for script in scripts if script != SCRIPT and script.is_file()]
    return others[0].parent.parent if others and SCRIPT not in scripts else None


def program():
    """Claude Code itself, or None. Only from where its installers put it: in the PATH a project can have a program of that name, too."""
    places = (Path.home() / '.local' / 'bin' / 'claude.exe', Path(os.environ.get('APPDATA', '')) / 'npm' / 'claude.cmd', Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft' / 'WinGet' / 'Links' / 'claude.exe')
    return next((place for place in places if place.is_absolute() and place.is_file()), None)


def browser_tools(on):
    """Tells Claude Code of the tools for the browser of the app, for all projects, or takes them out. Claude Code writes that down itself: its file changes all the time while it runs. Returns whether it did."""
    claude = program()
    if not claude:
        return False
    where = {**os.environ, 'CLAUDE_CONFIG_DIR': str(HOME)} if os.environ.get('FRIDAY_HOME') else None   # a copy for trying something out
    ask = lambda *words: subprocess.run([claude, 'mcp', *words], capture_output=True, timeout=30, check=False, cwd=ROOT, env=where, stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW).returncode == 0
    try:
        gone = ask('remove', '--scope', 'user', BROWSER)   # also before adding: the assistant may have been moved
        return ask('add', '--scope', 'user', BROWSER, '--', *python('web_tools')) if on else gone
    except (OSError, subprocess.TimeoutExpired):
        return False


def sign_in():
    """(good, words): whether Claude Code is there and signed in with the account that its voice input needs. It is only asked; the assistant has no sign-in of its own. `None`: not known."""
    unclear = None, 'I could not see whether Claude Code is signed in. When it answers you as usual, all is good.'
    claude = program()
    if not claude and shutil.which('claude'):   # somewhere else, so it is not started
        return unclear
    if not claude:
        return False, 'I do not find Claude Code on this computer. Install it from https://claude.ai/install.ps1 and sign in once; I am connected to it already.'
    try:
        asked = subprocess.run([claude, 'auth', 'status'], capture_output=True, encoding='utf-8', errors='replace', timeout=20, check=False, cwd=ROOT, stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        found = json.loads(asked.stdout)   # it has your mail address in it, too, so nothing of it is shown or written down
        signed_in, how = found['loggedIn'], found.get('authMethod')
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
        return unclear
    if signed_in and how == 'claude.ai':
        return True, 'Claude Code is there and signed in. You need not sign in again.'
    return False, 'Claude Code is ' + ('signed in without a claude.ai account' if signed_in else 'not signed in') + ', and its voice input needs one. Type claude in a terminal, then /login.'


def _yours(settings, previous):
    """Your own voice setting. It is in the file `previous` as long as the assistant's is in its place."""
    return json.loads(previous.read_text(encoding='utf-8'))['voice'] if previous.exists() else settings.get('voice')


def _with_voice(settings, voice):
    rest = {key: value for key, value in settings.items() if key != 'voice'}
    return rest if voice is None else {**rest, 'voice': voice}


def install(path=SETTINGS, python=sys.executable):
    before = _read(path)
    if (new := with_friday(before, python)) != before:
        _write(path, new)


def follow_voice(on, private, path=SETTINGS, previous=PREVIOUS):
    """The Space key of Claude Code is the assistant's while the assistant is on, and works your own way again while it is off.
    In private mode Claude Code's voice input, which sends the sound to Anthropic, is closed in both cases."""
    settings = _read(path)
    if without_friday(settings) == settings:   # not installed
        return
    yours = _yours(settings, previous)
    ours = on or private
    if ours and not previous.exists():   # first of all, so that it cannot get lost
        write_atomic(previous, json.dumps({'voice': yours}), lasting=True)
    voice = {**(yours or {}), 'enabled': not private, 'mode': 'tap'} if on else {**(yours or {}), 'enabled': False} if private else yours
    new = _with_voice(settings, voice)
    if new != settings:
        _write(path, new, keep_old=False)
    if not ours:
        previous.unlink(missing_ok=True)


def uninstall(path=SETTINGS, previous=PREVIOUS):
    settings = _read(path)
    _write(path, _with_voice(without_friday(settings), _yours(settings, previous)))
    previous.unlink(missing_ok=True)
