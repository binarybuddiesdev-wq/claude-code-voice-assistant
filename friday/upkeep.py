"""The commands around Friday itself: setting it up, on and off, how it is, backup and removal."""
import json
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from friday import claude_settings, identity, startup, state
from friday.teaching import follow_name, listens_to, me, name
from friday.window import system_program

# A copy that is only for trying something out must not touch your real command.
SHIM = (state.HOME if os.environ.get('FRIDAY_HOME') else Path.home() / '.local') / 'bin' / 'friday.cmd'
NOT_EXPORTED, HIDDEN_BUT_NEEDED = {'venv', '__pycache__', 'export'}, {'.gitignore', '.gitattributes'}


def on():
    from friday.wake import TEMPLATES
    if not TEMPLATES.exists():
        sys.exit('Teach me my name first: friday name "Hey Friday"')
    startup.refresh()
    follow_name()
    if state.is_running():
        state.PAUSED.unlink(missing_ok=True)
        print(f'{identity.app_name()} is already on.')
        return
    state.STOP.unlink(missing_ok=True)
    state.PAUSED.unlink(missing_ok=True)
    state.WANTED.unlink(missing_ok=True)   # the new listener writes it: a sign of life from the one before does not count
    subprocess.Popen(state.python('listener', window=True), cwd=state.ROOT, close_fds=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    from friday import live
    look = live.Reader()
    for _ in range(150):
        time.sleep(0.1)
        if state.WANTED.exists() and look.now()[0] != 'off' and state.is_running():   # not only started: it hears you now
            print(f'{identity.app_name()} is on. Say "{state.names(state.load_config())}", wait for the tone, then speak.')
            return
    sys.exit(f'{identity.app_name()} did not start. See {state.LOG}')


def off():
    if not state.is_running():
        state.WANTED.unlink(missing_ok=True)
        claude_settings.follow_voice(False, state.load_config()['private'])   # it may have been stopped from outside
        print(f'{identity.app_name()} is off.')
        return
    state.WANTED.unlink(missing_ok=True)
    state.write_atomic(state.STOP, '')
    for _ in range(100):
        time.sleep(0.1)
        if not state.is_running():
            print('Off. The microphone is closed, and it stays off until you turn it on.' +
                  ('' if state.load_config()['private'] else ' The Space key of Claude Code works your own way again.'))
            return
    sys.exit(f'{identity.app_name()} has not stopped yet. See {state.LOG}')


def status():
    config = state.load_config()
    mode = 'off' if not state.is_running() else 'paused' if state.PAUSED.exists() else 'on'
    print(f'{identity.app_name(config)}: {mode}\nWake phrase: {state.names(config)} ({config["sensitivity"]} sensitivity)\nLanguage: {config["language"].title()}\nVoice: {config["voice"]}\n'
          f'Listens to: {listens_to()}\nStarts with Windows: {"yes" if startup.enabled() else "no"}\nPrivate mode: {"on" if config["private"] else "off"}\nSpeaks replies: {config["speak_replies"]}\nSettings: {state.CONFIG}')
    if state.LOG.exists():
        print('Recent:', *state.LOG.read_text(encoding='utf-8').splitlines()[-5:], sep='\n  ')


def check(as_json=False):
    from friday import checkup
    found = checkup.everything()
    if as_json:
        print(json.dumps(found))
        return
    for title, good, words in found:
        print(f'{"ok " if good else "?  " if good is None else "NO "} {title}: {words}')


def start_with_windows(mode):
    startup.enable() if mode == 'on' else startup.disable()
    print(f'{identity.app_name()} starts ' + ('when you sign in to Windows, unless you turned it off.' if mode == 'on' else 'only with: friday on'))


def add_shim():
    marker = 'rem friday-voice'
    if SHIM.exists() and marker not in SHIM.read_text(encoding='utf-8'):
        sys.exit(f'{SHIM} belongs to another program; I left it alone.')
    SHIM.parent.mkdir(parents=True, exist_ok=True)
    SHIM.write_text(f'@echo off\n{marker}\n{subprocess.list2cmdline(state.python("command"))} %*\n', encoding='utf-8')
    # Claude's Bash tool does not run .cmd files by bare name.
    SHIM.with_suffix('').write_text(f'#!/bin/sh\n# {marker}\nexec "$(dirname "$0")/friday.cmd" "$@"\n', encoding='utf-8', newline='\n')
    if os.environ.get('FRIDAY_HOME') or str(SHIM.parent).lower() in os.environ['PATH'].lower().split(os.pathsep):
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment', 0, winreg.KEY_ALL_ACCESS) as key:
        try:
            current, kind = winreg.QueryValueEx(key, 'Path')
        except FileNotFoundError:
            current, kind = '', winreg.REG_EXPAND_SZ
        if str(SHIM.parent).lower() not in current.lower().split(os.pathsep):
            winreg.SetValueEx(key, 'Path', 0, kind, os.pathsep.join(filter(None, [current.rstrip(';'), str(SHIM.parent)])))
    print('Open a new terminal before using the "friday" command.')


def wanted(question):
    return input(f'{question} [Y/n] ').strip().lower() in ('', 'y', 'yes')


def protect():
    """Only you may change Friday's program files. Folders outside your user folder can be changed by every account on the computer."""
    user = f'{os.environ["USERDOMAIN"]}\\{os.environ["USERNAME"]}'
    done = subprocess.run([system_program('icacls.exe'), str(state.ROOT), '/inheritance:r', '/grant:r', f'{user}:(OI)(CI)F', '*S-1-5-18:(OI)(CI)F',
                           '*S-1-5-32-544:(OI)(CI)F', '/Q'], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    print('Only you can change Friday\'s files now.' if done.returncode == 0 else 'Windows did not let me protect the Friday folder.')


def setup():
    protect()
    add_shim()
    name(input('Wake phrase [Hey Friday]: ').strip() or 'Hey Friday')
    claude_settings.install()
    print('\nClaude Code is connected for all projects. While I am on, use the wake phrase, or press Space once to start and once '
          'to send.\nWhile I am off, Space works the way you had set it.\n')
    if wanted('Learn your voice now, so that other people are ignored? It takes 20 seconds.'):
        try:
            me()
        except SystemExit as problem:   # the rest of the setup still works without it
            print(problem, 'You can do this later: friday me')
    if wanted(f'Start {identity.app_name()} by itself when you sign in to Windows? The microphone is then on.'):
        start_with_windows('on')
    on()
    print('\nLast step: restart any Claude Code window that is already open. Settings: press the Windows key and type ' + identity.app_name() + '.')


def _your_terminal():
    """Not one that Claude opened: it would wait for ever for something to be typed. An empty input counts as a terminal on Windows, so the output is looked at, too."""
    return sys.stdin.isatty() and sys.stdout.isatty()


def sarvam_key():
    """Typed by you in your own terminal, unseen, so that it is in no chat and no command history."""
    import getpass
    from friday import sarvam
    if not _your_terminal():
        sys.exit('Run this yourself in a terminal window, so that the key stays private: friday sarvam-key')
    key = getpass.getpass('Paste your Sarvam key (it stays invisible) and press Enter: ')
    if not key.strip():
        sys.exit('Nothing was changed.')
    sarvam.save_key(key)
    print('Saved on this computer only. Listen to it with: friday voice kavitha. Back to the free one: friday voice shruti')


def _password(*questions):
    """Typed by you in your own terminal, unseen, so that it is in no chat and no command history."""
    import getpass
    if not _your_terminal():
        sys.exit(f'Run this yourself in a terminal window, so that the password stays private: friday {" ".join(sys.argv[1:])}')
    typed = [getpass.getpass(question) for question in questions]
    if len(set(typed)) > 1:
        sys.exit('These were not the same. Nothing was saved.')
    return typed[0]


def save_backup(folder, stay=False):
    """`stay`: the app opened this terminal for you, so it must not close before you have read it."""
    try:
        _save_backup(folder)
    except SystemExit as problem:
        if not stay:
            raise
        print(problem)
    if stay:
        input('\nPress Enter to close.')


def _save_backup(folder):
    from friday import backup
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        sys.exit(f'There is no folder {folder}')
    try:
        target, count = backup.save(folder, _password('A password for the file (stays invisible): ', 'Once more: '))
    except backup.Wrong as error:
        sys.exit(str(error))
    print(f'{target}\n{count} files, locked. Without the password nobody can open it, not even you, so write it down somewhere safe.\nOn the other computer: friday restore "<this file>"')


def restore_backup(file):
    from friday import backup
    path = Path(file).expanduser().resolve()
    if not path.is_file():
        sys.exit(f'There is no file {path}')
    if state.is_running():
        sys.exit('Turn me off first: friday off')
    try:
        count, safe = backup.restore(path, _password('The password of the file: '))
    except backup.Wrong as error:
        sys.exit(str(error))
    follow_name()
    print(f'{count} files are back.' + (f' What was here before is in {safe}' if safe else '') + '\nTurn me on with: friday on')


def uninstall():
    off()
    startup.disable()
    claude_settings.uninstall()
    SHIM.unlink(missing_ok=True)
    SHIM.with_suffix('').unlink(missing_ok=True)
    identity.forget_start_menu()
    print(f'Removed from Claude Code. You can delete {state.ROOT} and {state.HOME} yourself.')


def export(folder):
    target = Path(folder).expanduser().resolve() / 'friday-voice.zip'
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(state.ROOT.rglob('*')):
            relative = file.relative_to(state.ROOT)
            ours = HIDDEN_BUT_NEEDED | ({'.claude'} if relative.parts[1:2] == ('skills',) else set())   # what Claude should know about Friday
            hidden = {part for part in relative.parts if part.startswith('.')} - ours   # .env, .claude, .git: yours, not the program's
            if file.is_file() and not hidden and not NOT_EXPORTED & set(relative.parts) and file.suffix != '.zip':
                archive.write(file, Path('friday-voice') / relative)
    print(f'{target} ({target.stat().st_size / 1e6:.0f} MB)\nOn the other computer: unzip it and double-click install.cmd')
