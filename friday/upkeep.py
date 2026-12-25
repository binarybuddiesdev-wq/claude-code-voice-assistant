"""The commands around the assistant itself: setting it up, on and off, how it is, backup and removal."""
import ctypes
import json
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from friday import claude_settings, identity, shim, startup, state, updating
from friday.languages import change_to
from friday.teaching import follow_name, listens_to, me, name
from friday.window import system_program

SETTINGS_DAMAGED = f'Its settings file cannot be read: {claude_settings.SETTINGS}. Nothing in it was changed. Put it right, or bring back an older copy, and try again.'
WINDOWS_SPEAKS = {0x4A: 'telugu', 0x39: 'hindi', 0x49: 'tamil', 0x4B: 'kannada'}   # the first ten bits of Windows' number for its language
NOT_EXPORTED, HIDDEN_BUT_NEEDED = {'venv', '__pycache__', 'export'}, {'.gitignore', '.gitattributes', '.githooks', '.github'}


def connect_again():
    """Should the connection have got lost, for example with new settings of Claude Code, turning on brings it back."""
    try:
        if not claude_settings.connected(claude_settings.read()):
            claude_settings.install()
            print('Claude Code is connected again.')
    except (OSError, ValueError, AttributeError) as error:   # its settings are damaged: they are yours, so they stay as they are
        state.log(f'could not connect Claude Code: {type(error).__name__}')   # some errors carry the whole file with them, keys included
        print(f'Claude Code is not connected: {SETTINGS_DAMAGED}')


def give_space_back():
    """Your own voice setting of Claude Code. Its settings being damaged must not look as if the assistant could not be turned off."""
    try:
        claude_settings.follow_voice(False, state.load_config()['private'])
    except (OSError, ValueError, AttributeError, KeyError, TypeError) as error:
        state.log(f'could not give the Space key back: {type(error).__name__}')
        print(f'The Space key of Claude Code is not your own again: {SETTINGS_DAMAGED}')


def on():
    from friday.wake import TEMPLATES
    if not TEMPLATES.exists():
        sys.exit('Teach me my name first: friday name "Hey Nova"')
    connect_again()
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


def off(for_update=False):
    if not for_update:
        state.remove(state.ON_AFTER)   # also in the seconds of an update: off means off
    if not state.is_running():
        state.WANTED.unlink(missing_ok=True)
        give_space_back()   # it may have been stopped from outside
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
    print(f'{identity.app_name(config)}: {mode}\nVersion: {state.VERSION}\nWake phrase: {state.names(config)} ({config["sensitivity"]} sensitivity)\nLanguage: {config["language"].title()}\nVoice: {config["voice"]}\n'
          f'Listens to: {listens_to()}\nStarts with Windows: {"yes" if startup.enabled() else "no"}\nPrivate mode: {"on" if config["private"] else "off"}\nSpeaks replies: {config["speak_replies"]}\nSettings: {state.CONFIG}')
    if state.LOG.exists():
        print('Recent:', *state.LOG.read_text(encoding='utf-8', errors='replace').splitlines()[-5:], sep='\n  ')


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


def wanted(question):
    return input(f'{question} [Y/n] ').strip().lower() in ('', 'y', 'yes')


def protect():
    """Only you may change the assistant's program files. Folders outside your user folder can be changed by every account on the computer."""
    user = f'{os.environ["USERDOMAIN"]}\\{os.environ["USERNAME"]}'
    done = subprocess.run([system_program('icacls.exe'), str(state.ROOT), '/inheritance:r', '/grant:r', f'{user}:(OI)(CI)F', '*S-1-5-18:(OI)(CI)F',
                           '*S-1-5-32-544:(OI)(CI)F', '/Q'], capture_output=True, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
    print('Only you can change the program files now.' if done.returncode == 0 else 'Windows did not let me protect the program folder.')


def first_language():
    language = WINDOWS_SPEAKS.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, 'english')
    return {**change_to(language, state.DEFAULTS), 'you_speak': language}


def connect():
    """Claude Code gets to know the assistant, for all projects. It notices that by itself, also in windows that are open, and its sign-in stays as it is."""
    try:
        claude_settings.install()
    except (OSError, ValueError, AttributeError) as error:
        sys.exit(f'{SETTINGS_DAMAGED}\n({error})')
    print(f'Claude Code is connected, for all projects.\n{claude_settings.sign_in()[1]}\n')


def setup():
    if not state.CONFIG.exists():   # the first time: the guiding voice speaks the language of Windows, or English
        state.save_config(**first_language())
    protect()
    shim.add()
    connect()
    phrase = ''
    while not phrase:   # there is no usual name: everyone chooses one
        phrase = input('What do you want to call me? Any name, in any language, for example Hey Nova: ').strip()
    name(phrase)
    print('\nWhile I am on, use the wake phrase, or press Space once to start and once to send. While I am off, Space works the way you had set it.\n')
    if wanted('Learn your voice now, so that other people are ignored? It takes 20 seconds.'):
        try:
            me()
        except SystemExit as problem:   # the rest of the setup still works without it
            print(problem, 'You can do this later: friday me')
    if wanted(f'Start {identity.app_name()} by itself when you sign in to Windows? The microphone is then on.'):
        start_with_windows('on')
    if updating.possible() and wanted('Look once a day whether there is a newer version? GitHub is asked for it and gets nothing from me. You decide when it is installed.'):
        state.save_config(update_check=True)
    on()
    called = state.load_config()['wake_phrase']
    print(f'''
Try it now, in any Claude Code window. One that is open already works, too:
  1. Say "{called}" and wait for the two tones and the red REC.
  2. Say: "Tell me in one sentence what this folder is for."
  3. After the answer say: "Remember that I like short answers."
Another language for my answers: friday language telugu (or hindi, tamil, kannada, english).
All settings: press the Windows key and type {identity.app_name()}. How I get to know you: docs\\FIRST-STEPS.md''')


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
    if left_out := backup.damaged():
        print(f'Damaged, so not in the backup: {", ".join(left_out)}')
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
    try:
        off()
    except SystemExit as problem:   # the rest is taken out all the same
        print(problem)
    startup.disable()
    connected = False
    try:
        claude_settings.uninstall()
    except (OSError, ValueError, AttributeError, KeyError, TypeError) as error:
        state.log(f'could not take the assistant out of Claude Code: {type(error).__name__}')
        connected = True
    shim.remove()
    identity.forget_start_menu()
    print(f'I am still in the settings of Claude Code. {SETTINGS_DAMAGED} Until then keep {state.ROOT}.' if connected else f'Removed from Claude Code. You can delete {state.ROOT} and {state.HOME} yourself.')
    if state.is_running():
        sys.exit('But I still run in the background. Sign out of Windows once, that ends me for good.')


def export(folder):
    target = Path(folder).expanduser().resolve() / 'friday-voice.zip'
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(state.ROOT.rglob('*')):
            relative = file.relative_to(state.ROOT)
            ours = HIDDEN_BUT_NEEDED | ({'.claude'} if relative.parts[1:2] == ('skills',) else set())   # what Claude should know about the assistant
            hidden = {part for part in relative.parts if part.startswith('.')} - ours   # .env, .claude, .git: yours, not the program's
            if file.is_file() and not hidden and not NOT_EXPORTED & set(relative.parts) and file.suffix not in ('.zip', '.backup'):
                archive.write(file, Path('friday-voice') / relative)
    print(f'{target} ({target.stat().st_size / 1e6:.0f} MB)\nOn the other computer: unzip it and double-click install.cmd')
