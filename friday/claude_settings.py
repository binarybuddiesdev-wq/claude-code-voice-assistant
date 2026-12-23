"""Adds Friday to your Claude Code user settings, which apply to every project, and takes it out again."""
import json
import shutil
import sys
import time
from pathlib import Path

from friday.state import HOME, ROOT, write_atomic

SETTINGS = Path.home() / '.claude' / 'settings.json'
PREVIOUS = HOME / 'previous-voice.json'
SCRIPT = ROOT / 'friday' / 'hook.py'
EVENTS = {   # event: (what hook.py is told, which kinds of the event)
    'UserPromptSubmit': ('prompt', None), 'Stop': ('stop', None), 'StopFailure': ('failed', None),
    'Interrupt': ('interrupted', None), 'SessionEnd': ('interrupted', None), 'PermissionRequest': ('ask', None),
    'Notification': ('shown', 'permission_prompt|elicitation_dialog|elicitation_url_dialog'),
}


def _is_ours(hook):
    args = hook.get('args') or ['']
    return str(args[0]).replace('\\', '/').endswith('friday/hook.py')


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
        ours = {'type': 'command', 'command': str(python), 'args': [str(SCRIPT), argument], 'timeout': 40 if argument == 'ask' else 10}
        hooks[event] = [*hooks.get(event, []), {**({'matcher': matcher} if matcher else {}), 'hooks': [ours]}]
    return {**result, 'voice': {**result.get('voice', {}), 'enabled': True, 'mode': 'tap'}, 'hooks': hooks}


def _read(path):
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}


def _write(path, settings):
    if path.exists():
        backup = HOME / 'backup' / f'settings-{time.strftime("%Y%m%d-%H%M%S")}.json'
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)
    write_atomic(path, json.dumps(settings, indent=2, ensure_ascii=False) + '\n')


def install(path=SETTINGS, previous=PREVIOUS, python=sys.executable):
    settings = _read(path)
    if not previous.exists():
        write_atomic(previous, json.dumps({'voice': settings.get('voice')}))
    _write(path, with_friday(settings, python))


def uninstall(path=SETTINGS, previous=PREVIOUS):
    settings = without_friday(_read(path))
    if previous.exists():
        before = json.loads(previous.read_text(encoding='utf-8'))['voice']
        settings.pop('voice', None)
        if before is not None:
            settings['voice'] = before
        previous.unlink()
    _write(path, settings)
