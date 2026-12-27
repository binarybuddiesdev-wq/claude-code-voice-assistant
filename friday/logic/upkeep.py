"""The commands around the assistant itself: setting it up, on and off, how it is, backup and removal."""
import time
import zipfile
from pathlib import Path

from friday.logic import choices
from friday.logic.channel import Refused, tell
from friday.logic.teaching import follow_name, listens_to
from friday.outside import claude_settings, identity, programs, shim, startup, state
from friday.outside.window import language_number
from friday.rules import settings
from friday.rules.languages import change_to

SETTINGS_DAMAGED = f'Its settings file cannot be read: {claude_settings.SETTINGS}. Nothing in it was changed. Put it right, or bring back an older copy, and try again.'
WINDOWS_SPEAKS = {0x4A: 'telugu', 0x39: 'hindi', 0x49: 'tamil', 0x4B: 'kannada'}   # the first ten bits of Windows' number for its language
NOT_EXPORTED, HIDDEN_BUT_NEEDED = {'venv', 'python', '__pycache__', 'export'}, {'.gitignore', '.gitattributes', '.githooks', '.github'}


def connect_again():
    """Should the connection have got lost, for example with new settings of Claude Code, turning on brings it back."""
    try:
        if not claude_settings.connected(claude_settings.read()):
            claude_settings.install()
            tell('Claude Code is connected again.')
    except (OSError, ValueError, AttributeError) as error:   # its settings are damaged: they are yours, so they stay as they are
        state.log(f'could not connect Claude Code: {type(error).__name__}')   # some errors carry the whole file with them, keys included
        tell(f'Claude Code is not connected: {SETTINGS_DAMAGED}')


def give_space_back():
    """Your own voice setting of Claude Code. Its settings being damaged must not look as if the assistant could not be turned off."""
    try:
        claude_settings.follow_voice(False, state.load_config()['private'])
    except (OSError, ValueError, AttributeError, KeyError, TypeError) as error:
        state.log(f'could not give the Space key back: {type(error).__name__}')
        tell(f'The Space key of Claude Code is not your own again: {SETTINGS_DAMAGED}')


def is_on():
    return state.is_running()


def on():
    from friday.outside.wake import TEMPLATES
    if not TEMPLATES.exists():
        raise Refused('Teach me my name first: friday name "Hey Nova"')
    connect_again()
    startup.refresh()
    follow_name()
    if state.is_running():
        state.PAUSED.unlink(missing_ok=True)
        tell(f'{identity.app_name()} is already on.')
        return
    state.STOP.unlink(missing_ok=True)
    state.PAUSED.unlink(missing_ok=True)
    state.WANTED.unlink(missing_ok=True)   # the new listener writes it: a sign of life from the one before does not count
    programs.begin('listener')
    from friday.outside import live
    look = live.Reader()
    for _ in range(150):
        time.sleep(0.1)
        if state.WANTED.exists() and look.now()[0] != 'off' and state.is_running():   # not only started: it hears you now
            tell(f'{identity.app_name()} is on. Say "{settings.names(state.load_config())}", wait for the tone, then speak.')
            return
    raise Refused(f'{identity.app_name()} did not start. See {state.LOG}')


def off(for_update=False):
    if not for_update:
        state.remove(state.ON_AFTER)   # also in the seconds of an update: off means off
    if not state.is_running():
        state.WANTED.unlink(missing_ok=True)
        give_space_back()   # it may have been stopped from outside
        tell(f'{identity.app_name()} is off.')
        return
    state.WANTED.unlink(missing_ok=True)
    state.write_atomic(state.STOP, '')
    for _ in range(100):
        time.sleep(0.1)
        if not state.is_running():
            tell('Off. The microphone is closed, and it stays off until you turn it on.' +
                  ('' if state.load_config()['private'] else ' The Space key of Claude Code works your own way again.'))
            return
    raise Refused(f'{identity.app_name()} has not stopped yet. See {state.LOG}')


def connect():
    """Claude Code gets to know the assistant, for all projects. It notices that by itself, also in windows that are open, and its sign-in stays as it is."""
    try:
        claude_settings.install()
    except (OSError, ValueError, AttributeError) as error:
        raise Refused(f'{SETTINGS_DAMAGED}\n({error})') from None
    tell(f'Claude Code is connected, for all projects.\n{claude_settings.sign_in()[1]}\n')


def status():
    """How it is, as text."""
    config = state.load_config()
    mode = 'off' if not state.is_running() else 'paused' if state.PAUSED.exists() else 'on'
    recent = state.LOG.read_text(encoding='utf-8', errors='replace').splitlines()[-5:] if state.LOG.exists() else []
    return (f'{identity.app_name(config)}: {mode}\nVersion: {state.VERSION}\nWake phrase: {settings.names(config)} ({config["sensitivity"]} sensitivity)\nLanguage: {config["language"].title()}\nVoice: {config["voice"]}\n'
            f'Listens to: {listens_to()}\nStarts with Windows: {"yes" if startup.enabled() else "no"}\nPrivate mode: {"on" if config["private"] else "off"}\nSpeaks replies: {config["speak_replies"]}\nSettings: {state.CONFIG}'
            + '\n  '.join(['\nRecent:' if recent else '', *recent]))


def title():
    return identity.app_name()


def first_name():
    return state.load_config()['wake_phrase']


def start_with_windows(on):
    choices.start_with_windows(on)
    tell(f'{title()} starts ' + ('when you sign in to Windows, unless you turned it off.' if on else 'only with: friday on'))


def save_sarvam_key(key):
    from friday.outside import sarvam
    if not key.strip():
        raise Refused('Nothing was changed.')
    sarvam.save_key(key)


def pause():
    state.pause()
    tell('Paused.')


def resume():
    state.PAUSED.unlink(missing_ok=True)
    tell('Listening again.')


def open_window():
    programs.begin_window('open')
    tell(f'The {identity.app_name()} window is open.')


def protect():
    """Only you may change the assistant's program files."""
    tell('Only you can change the program files now.' if programs.only_you_may_change(state.ROOT) else 'Windows did not let me protect the program folder.')


# Setting it up. What has to be asked meanwhile is asked by ui/terminal.py

def begin_setup():
    """Everything that needs no answer from you."""
    if not state.CONFIG.exists():   # the first time: the guiding voice speaks the language of Windows, or English
        language = WINDOWS_SPEAKS.get(language_number(), 'english')
        state.save_config(**{**change_to(language, settings.DEFAULTS), 'you_speak': language})
    protect()
    if shim.add():
        tell('Open a new terminal before using the "friday" command.')
    connect()


def save_backup(folder, password):
    """`password()` asks you for one, and only when everything else is all right."""
    from friday.logic import backup
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        raise Refused(f'There is no folder {folder}')
    if left_out := backup.damaged():
        tell(f'Damaged, so not in the backup: {", ".join(left_out)}')
    try:
        target, count = backup.save(folder, password())
    except backup.Wrong as error:
        raise Refused(str(error)) from None
    tell(f'{target}\n{count} files, locked. Without the password nobody can open it, not even you, so write it down somewhere safe.\nOn the other computer: friday restore "<this file>"')


def restore_backup(file, password):
    from friday.logic import backup
    path = Path(file).expanduser().resolve()
    if not path.is_file():
        raise Refused(f'There is no file {path}')
    if state.is_running():
        raise Refused('Turn me off first: friday off')
    try:
        count, safe = backup.restore(path, password())
    except backup.Wrong as error:
        raise Refused(str(error)) from None
    follow_name()
    tell(f'{count} files are back.' + (f' What was here before is in {safe}' if safe else '') + '\nTurn me on with: friday on')


def uninstall():
    try:
        other = claude_settings.other_copy(claude_settings.read())
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        other = None   # damaged: said below
    if other:   # it would lose its connection, its command and its place in the Start menu
        raise Refused(f'Claude Code uses the copy in {other}, not this one. Nothing was taken out. You can delete {state.ROOT} yourself.')
    try:
        off()
    except Refused as problem:   # the rest is taken out all the same
        tell(str(problem))
    startup.disable()
    connected = False
    if state.load_config()['browser_claude']:
        claude_settings.browser_tools(False)
    try:
        claude_settings.uninstall()
    except (OSError, ValueError, AttributeError, KeyError, TypeError) as error:
        state.log(f'could not take the assistant out of Claude Code: {type(error).__name__}')
        connected = True
    shim.remove()
    identity.forget_start_menu()
    tell(f'I am still in the settings of Claude Code. {SETTINGS_DAMAGED} Until then keep {state.ROOT}.' if connected else f'Removed from Claude Code. You can delete {state.ROOT} and {state.HOME} yourself.')
    if state.is_running():
        raise Refused('But I still run in the background. Sign out of Windows once, that ends me for good.')


def export(folder):
    target = Path(folder).expanduser().resolve() / 'friday-voice.zip'
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(state.ROOT.rglob('*')):
            relative = file.relative_to(state.ROOT)
            ours = HIDDEN_BUT_NEEDED | ({'.claude'} if relative.parts[1:2] == ('skills',) else set())   # what Claude should know about the assistant
            hidden = {part for part in relative.parts if part.startswith('.')} - ours   # .env, .claude, .git: yours, not the program's
            if file.is_file() and not hidden and not NOT_EXPORTED & set(relative.parts) and file.suffix not in ('.zip', '.backup'):
                archive.write(file, Path('friday-voice') / relative)
    tell(f'{target} ({target.stat().st_size / 1e6:.0f} MB)\nOn the other computer: unzip it and double-click install.cmd')
