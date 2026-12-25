"""Settings and small state files, kept per user in ~/.friday-voice. Standard library only: the hooks import it."""
import itertools
import json
import os
import re
import sys
import threading
import time
from contextlib import contextmanager, suppress
from pathlib import Path

from friday.languages import LANGUAGES

HOME = Path(os.environ.get('FRIDAY_HOME') or Path.home() / '.friday-voice')
ROOT = Path(__file__).resolve().parent.parent
CONFIG, LOG, LOCK = HOME / 'config.json', HOME / 'friday.log', HOME / 'running.lock'
LAST_GOOD = HOME / 'config-last-good.json'   # a copy for the day on which the other one is damaged
APP_LOCK, SHOW, CLOSE = HOME / 'app.lock', HOME / 'show-window', HOME / 'close-window'   # the widget and the window; asks it to open the window, or to end because of an update
STOP, PAUSED, VOICE_TURN = HOME / 'stop', HOME / 'paused', HOME / 'voice-turn'
VOICE_LOST = HOME / 'voice-lost'   # when a spoken message was given up, see sending.py
WANTED = HOME / 'wanted'   # the assistant should be on; the hooks start it again if it is not
ON_AFTER = HOME / 'on-after-update'   # it was on when an update began, and nobody turned it off since; see swap.py. Every way of turning off or pausing takes it away, and only updating.py writes it, once
SEND_NOW = HOME / 'send-now'   # your spoken message is waiting behind the work Claude is doing
HUSH = HOME / 'hush'   # the widget's stop button
KEY_TAKEN = HOME / 'key-taken'   # another program has the key that should make the assistant listen, see talk_key.py
HANDED = HOME / 'handed'   # one file per Claude session: what you said to it in another window, see projects.py
NEAR, REFUSED, MINE = HOME / 'near.json', HOME / 'refused.json', HOME / 'that-was-me'   # when a call just failed, or a message was not sent because of its voice; which one you say was yours, see missed.py
QUEUE, TURNS = HOME / 'queue', HOME / 'turns'
TALKS = HOME / 'talks'   # what you just asked, one file per Claude session, until the answer is there and both go to the memory
SMALL_TALK = 'small-talk'   # the name under which talks outside Claude Code are kept, see small_talk.py
GIVEN = HOME / 'given'   # empty, one file per Claude session: when it was last told which commands there are
BUSY, ASKING = HOME / 'busy', HOME / 'asking'   # one file per Claude session: at work / waiting for a permission answer
WHO_SAID = HOME / 'who-said.json'   # the people in the message that is just being sent, see group.py
MANNER = HOME / 'manner'   # what was special about the message that is just being sent, such as: faster than usual
VERSION = '0.9 beta'   # its part in CHANGELOG.md and its tag in git have the same number, see the skill friday-release
AUTOMATED = '<cross-session', '<task-notification', 'Another Claude session', '[Cross-session', '[SYSTEM'   # so begins a message that a program wrote, not you
ON_IT, LAST = HOME / 'on-it', HOME / 'last-reply.txt'
FRIENDS = HOME / 'friends'
ANSWERS = HOME / 'permission'   # one file for each question asked aloud, with your answer in it
SPEAKING = HOME / 'speaking'   # touched all the time while any part of the assistant makes a sound

QUEUED = itertools.count()   # Windows' clock can stand still for 15 milliseconds, so it alone does not make a name that nothing else has
CLOCK = r'(?:[01]\d|2[0-3]):[0-5]\d'
TALK_KEY = r'(?:(?:Ctrl|Alt|Shift)\+){0,3}[A-Z][A-Za-z0-9]{0,9}'   # which of them can be used: talk_key.problem

DEFAULTS = {
    'wake_phrase': 'Hey Friday',
    'also_called': [],          # more names it answers to
    'sensitivity': 'normal',    # easy = wakes up more readily, strict = fewer false wake-ups
    'listen_to': 'me',          # me, friends (you and the voices you added) or everyone
    'group': False,             # several people talk to it together: their voices keep the message open, too
    'end_silence_seconds': 3.5,  # the longest silence before sending; less when you clearly finished
    'smart_end': True,
    'no_speech_seconds': 8.0,
    'conversation': True,       # listen again after each spoken reply, without the wake phrase
    'follow_up_seconds': 12.0,  # how long to wait for you before going back to sleep
    'language': 'telugu',       # what the spoken replies are in; see languages.py
    'voice': 'te-IN-ShrutiNeural',
    'you_speak': 'telugu',      # the script of private mode; follows `friday language`, except for English
    'speed': 0,                 # per cent faster or slower than normal
    'speak_replies': 'voice',   # voice = only to prompts you spoke, always, never
    'by_key': False, 'talk_key': '',   # a key makes it listen, too, beside the name; '' = none was chosen yet, see talk_key.py
    'any_window': True,         # bring Claude Code to the front when you call from another window
    'updates': True,            # short spoken news during long work
    'send_now': True,           # a spoken message goes to Claude at once, also while it is working
    'on_it': True,              # a short "I'm on it" when the answer takes a while
    'voice_answers': True,      # small permission questions by voice, once you taught it with `friday answers`
    'alerts': True,             # say when Claude needs you, failed, or finished a long typed task
    'widget': False,            # the small window in the corner
    'corner': 'right', 'on_top': True,
    'material': 'ultramarine', 'movement': 'full', 'text_size': 'normal',   # the looks, see CHOICES
    'quiet': False, 'quiet_from': '22:00', 'quiet_until': '07:00',   # hours in which the assistant speaks only to answer you, and for reminders
    'learn': True,              # get better at your voice and the wake phrase from messages that were really yours
    'private': False,           # turn speech into text on this computer, see stt.py
    'local_voice': False,       # speak only with the plainer voice on this computer, never online
    'update_check': False,      # the app looks once a day whether there is a newer version; the installer asks
}
CHOICES = {'material': ('ultramarine', 'paper', 'carbon'), 'movement': ('full', 'calm'),
           'text_size': ('normal', 'large', 'largest'), 'corner': ('left', 'right')}
OPTIONS = {**CHOICES, 'sensitivity': ('easy', 'normal', 'strict'), 'speak_replies': ('voice', 'always', 'never'), 'listen_to': ('me', 'friends', 'everyone')}
CAREFUL = {'private': True, 'local_voice': True, 'voice_answers': False}   # when it is not clear what you had chosen: rather too little sent or allowed than too much
LIMITS = {'speed': (-48, 48), 'end_silence_seconds': (1, 15), 'follow_up_seconds': (5, 30)}   # for the command, the voice and the window alike


def python(part, *arguments, window=False):
    """The command line that starts one part of the assistant, see run.py."""
    program = Path(sys.executable).with_name('pythonw.exe' if window else 'python.exe')
    return [str(program), '-I', '-X', 'utf8', str(ROOT / 'friday' / 'run.py'), part, *arguments]


def is_late():
    return not 6 <= time.localtime().tm_hour < 22


def is_quiet(config, now=None):
    now = now or time.strftime('%H:%M')
    begin, end = config['quiet_from'], config['quiet_until']
    return bool(config['quiet']) and (begin <= now < end if begin < end else now >= begin or now < end if begin > end else False)


def patiently(work, *details, **more):
    """Windows refuses a file for the moment in which another part of the assistant has it open."""
    for _ in range(50):
        try:
            return work(*details, **more)
        except PermissionError:
            time.sleep(0.01)
    return work(*details, **more)


def remove(path):
    patiently(path.unlink, missing_ok=True)


def end_listener():
    """You turned it off: the listener ends, nothing starts it again, and neither does an update that is going on."""
    remove(ON_AFTER)
    remove(WANTED)
    write_atomic(STOP, '')


def pause():
    remove(ON_AFTER)
    write_atomic(PAUSED, '')


def fits(setting, value):
    """Whether a setting can have this value. The file may have been changed by hand."""
    usual = DEFAULTS.get(setting)
    if setting in OPTIONS:
        return value in OPTIONS[setting]
    if setting in ('language', 'you_speak'):
        return isinstance(value, str) and value in LANGUAGES
    if setting in ('quiet_from', 'quiet_until'):
        return isinstance(value, str) and bool(re.fullmatch(CLOCK, value))
    if setting == 'talk_key':
        return isinstance(value, str) and (not value or bool(re.fullmatch(TALK_KEY, value)))
    if isinstance(usual, bool):
        return isinstance(value, bool)
    if isinstance(usual, (int, float)):
        low, high = LIMITS.get(setting, (0, 60))
        return type(value) in (int, float) and low <= value <= high
    if isinstance(usual, list):
        return isinstance(value, list) and all(isinstance(one, str) and one.strip() for one in value)
    return not isinstance(usual, str) or isinstance(value, str) and bool(value.strip())


def _settings_in(file):
    """What is written there, {} when there is no such file, or None when it is damaged."""
    try:
        saved = json.loads(patiently(file.read_text, encoding='utf-8-sig'))   # an editor may have put a mark at the beginning
    except FileNotFoundError:
        return {}
    except ValueError:
        return None
    return saved if isinstance(saved, dict) else None


def _from_before():
    """The settings when their own file is damaged or gone; {} for somebody new."""
    try:
        written = patiently(CONFIG.read_bytes).replace(b'\0', b'').lower()   # it is newer: what it still says, or began to say, about the careful ones counts
    except FileNotFoundError:
        written = b''
        if not LAST_GOOD.exists():
            return {}
    before = _settings_in(LAST_GOOD) or CAREFUL
    return {**before, **{setting: careful for setting, careful in CAREFUL.items() if re.search(rf'"{setting}"\s*:(?!\s*{json.dumps(not careful)}\b)'.encode(), written)}}


def load_config():
    """Always usable settings. When the file is damaged or gone, those from before; `mend_config` puts it in order."""
    saved = _settings_in(CONFIG) or _from_before()
    if saved.pop('only_me', True) is False:  # the setting before friends existed
        saved.setdefault('listen_to', 'everyone')
    if 'icon' in saved:  # the dot before the widget existed
        saved.setdefault('widget', saved.pop('icon'))
    saved |= {setting: careful for setting, careful in CAREFUL.items() if setting in saved and not fits(setting, saved[setting])}
    return {**DEFAULTS, **{setting: value for setting, value in saved.items() if fits(setting, value)}}


def set_aside(file, stay=False):
    """A damaged file is kept under another name, so that nothing of yours is lost. `stay`: also in its place until the new one is there, for settings: gone, and no new one because the disk is full, would look like nothing chosen."""
    kept = file.with_name(f'{file.stem}.damaged-{time.strftime("%Y%m%d-%H%M%S")}{file.suffix}')
    if stay:
        kept.write_bytes(patiently(file.read_bytes))
    else:
        patiently(os.replace, file, kept)
    log(f'{file.name} was damaged; it is kept as {kept.name}')


def before_change(file, kind):
    """Called before a list of yours is written again. A damaged one is kept under another name, and one that cannot be read at the moment raises: otherwise the new list would replace all of it."""
    try:
        if not isinstance(json.loads(patiently(file.read_text, encoding='utf-8-sig')), kind):
            set_aside(file)
    except FileNotFoundError:
        pass
    except ValueError:
        set_aside(file)


def mend_config():
    """Puts damaged settings in order, from the last good ones. Returns whether that was needed, so that you can be told."""
    for _ in range(5):
        saved = _settings_in(CONFIG)
        if saved is not None:
            break
        time.sleep(0.1)   # an editor may be writing it at this moment
    if saved is None or not saved and LAST_GOOD.exists():
        save_config()
        return True
    if wrong := [setting for setting, value in saved.items() if not fits(setting, value)]:
        log(f'these settings have a value that is not possible, so I use the usual one: {", ".join(wrong)[:200]}')
        if CAREFUL.keys() & set(wrong):   # this may change what the assistant does, so it is said aloud, and only once
            save_config()
            return True
    if saved and saved != _settings_in(LAST_GOOD):
        write_atomic(LAST_GOOD, json.dumps(saved, indent=2, ensure_ascii=False) + '\n')
    return False


def names(config):
    return '" or "'.join([config['wake_phrase'], *config['also_called']])


def write_atomic(path, text, lasting=False):
    """The old file or the new one, never half of one. `lasting` = also when the power goes out just now; for settings, as it takes longer."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f'{path.name}.{os.getpid()}-{threading.get_ident()}.tmp')
    try:
        with temporary.open('w', encoding='utf-8') as file:
            file.write(text)
            if lasting:
                file.flush()
                os.fsync(file.fileno())
        patiently(os.replace, temporary, path)
    except (OSError, ValueError):   # the disk is full, or a letter that cannot be written
        temporary.unlink(missing_ok=True)
        raise


def save_config(**changes):
    with one_at_a_time():   # a change by voice and one in the window may come together
        config, damaged = {**load_config(), **changes}, _settings_in(CONFIG) is None
        if damaged:
            set_aside(CONFIG, stay=True)
        for file in (CONFIG, LAST_GOOD):
            write_atomic(file, json.dumps(config, indent=2, ensure_ascii=False) + '\n', lasting=file is CONFIG)
    return config


@contextmanager
def one_at_a_time():
    until, handle = time.monotonic() + 3, None
    while handle is None and time.monotonic() < until:
        handle = hold_lock(HOME / 'config.lock')
        if handle is None:
            time.sleep(0.02)
    try:
        yield
    finally:
        if handle:
            handle.close()


def mark_speaking():
    try:
        SPEAKING.write_text(str(os.getpid()))
    except OSError:  # being read at this moment; the next mark follows at once
        pass


def another_part_speaks(within):
    """A command such as `friday name` speaks by itself; the listener must not take that for you."""
    try:
        return time.time() - SPEAKING.stat().st_mtime < within and SPEAKING.read_text() != str(os.getpid())
    except OSError:
        return False


def session_file(folder, data):
    return folder / (''.join(c for c in str(data.get('session_id', 'unknown')) if c.isalnum() or c in '-_') or 'unknown')


def mark_question(mark, kind, claude):
    """With the number of its Claude Code program, so that a question of a closed window can be forgotten."""
    write_atomic(mark, f'{kind} {claude}')


def question_kind(mark):
    try:
        return (mark.read_text(encoding='utf-8').split() or [''])[0]
    except OSError:
        return ''


def question_owner(mark):
    """The number of its Claude Code program, or 0."""
    try:
        return int((mark.read_text(encoding='utf-8').split() + ['0', '0'])[1])
    except (OSError, ValueError):
        return 0


def open_questions(kinds=('asked', 'shown', 'voice')):
    """Claude Code windows where a permission question may be on the screen."""
    found = []
    for file in ASKING.glob('*'):
        if question_kind(file) in kinds:
            found.append(file)
    return found


def question_times():
    """When each open question was last marked, to notice the ones that come while you speak."""
    found = {}
    for file in open_questions():
        try:
            found[file] = file.stat().st_mtime_ns
        except OSError:   # answered at this moment
            pass
    return found


def forget_leftovers(running):
    """Marks of programs that ended without tidying up. Without this, the assistant could stay paused or wait for an old question for ever."""
    for mark, part in [(PAUSED, 0), *((mark, 1) for mark in ASKING.glob('*'))]:
        try:
            owner = mark.read_text(encoding='utf-8').split()[part:part + 1]
        except OSError:
            continue
        if owner and owner[0].isdigit() and int(owner[0]) and int(owner[0]) not in running:
            remove(mark)
            log(f'forgot a leftover mark: {mark.parent.name}')


def queue_speech(**item):
    write_atomic(QUEUE / f'{time.time_ns()}-{next(QUEUED):06}-{os.getpid()}.json', json.dumps(item, ensure_ascii=False))


def log(message):
    """Never raises: it is called where something already went wrong, and must not make that worse. An error about letters carries the whole text with it, such as your message, so only its kind is kept; one about a file can have the name of a friend in it."""
    message = re.sub(r'(Unicode\w*Error)\(.*', r'\1', str(message), flags=re.DOTALL)
    message = re.sub(r'\b(friends|names|learned|wake-also)([\\/]+)[^\\/"]*?(\.np[yz])', r'\1\2...\3', message)
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        if LOG.exists() and LOG.stat().st_size > 1_000_000:
            with suppress(OSError):   # another part is reading or writing it; next time
                os.replace(LOG, LOG.with_suffix('.old.log'))
        with LOG.open('a', encoding='utf-8', errors='replace') as file:
            file.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {message}\n')
    except OSError:
        pass


def without_name(file):
    """A file as the log may call it: those in folders have the names of friends, or those you call the assistant by."""
    return file.name if file.parent == HOME else f'a file in {file.parent.name}'


def hold_lock(path=LOCK):
    """Lock held for the life of the process, so a crash can never leave the assistant looking 'on'."""
    import msvcrt
    HOME.mkdir(parents=True, exist_ok=True)
    handle = open(path, 'a+b')
    try:
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        handle.close()
        return None
    return handle


def is_running(path=LOCK):
    handle = hold_lock(path)
    if handle is None:
        return True
    handle.close()
    return False
