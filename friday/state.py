"""Settings and small state files, kept per user in ~/.friday-voice. Standard library only: the hooks import it."""
import json
import os
import time
from pathlib import Path

HOME = Path(os.environ.get('FRIDAY_HOME') or Path.home() / '.friday-voice')
ROOT = Path(__file__).resolve().parent.parent
CONFIG, LOG, LOCK = HOME / 'config.json', HOME / 'friday.log', HOME / 'running.lock'
STOP, PAUSED, VOICE_TURN = HOME / 'stop', HOME / 'paused', HOME / 'voice-turn'
QUEUE, TURNS = HOME / 'queue', HOME / 'turns'
BUSY, ASKING = HOME / 'busy', HOME / 'asking'   # one file per Claude session: at work / waiting for a permission answer
ON_IT, LAST = HOME / 'on-it', HOME / 'last-reply.txt'
FRIENDS = HOME / 'friends'
ANSWERS = HOME / 'permission'   # one file for each question asked aloud, with your answer in it
SPEAKING = HOME / 'speaking'   # touched all the time while any part of Friday makes a sound

DEFAULTS = {
    'wake_phrase': 'Hey Friday',
    'also_called': [],          # more names it answers to
    'sensitivity': 'normal',    # easy = wakes up more readily, strict = fewer false wake-ups
    'listen_to': 'me',          # me, friends (you and the voices you added) or everyone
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
    'any_window': True,         # bring Claude Code to the front when you call from another window
    'updates': True,            # short spoken news during long work
    'on_it': True,              # a short "I'm on it" when the answer takes a while
    'voice_answers': True,      # small permission questions by voice, once you taught it with `friday answers`
    'alerts': True,             # say when Claude needs you, failed, or finished a long typed task
    'icon': True,
    'learn': True,              # get better at your voice and the wake phrase from messages that were really yours
    'private': False,           # turn speech into text on this computer, see stt.py
}


def load_config():
    try:
        saved = json.loads(CONFIG.read_text(encoding='utf-8'))
    except FileNotFoundError:
        saved = {}
    if saved.pop('only_me', True) is False:  # the setting before friends existed
        saved.setdefault('listen_to', 'everyone')
    return {**DEFAULTS, **saved}


def names(config):
    return '" or "'.join([config['wake_phrase'], *config['also_called']])


def write_atomic(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f'{path.name}.{os.getpid()}.tmp')
    temporary.write_text(text, encoding='utf-8')
    os.replace(temporary, path)


def save_config(**changes):
    config = {**load_config(), **changes}
    write_atomic(CONFIG, json.dumps(config, indent=2, ensure_ascii=False) + '\n')
    return config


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


def queue_speech(**item):
    write_atomic(QUEUE / f'{time.time_ns()}.json', json.dumps(item, ensure_ascii=False))


def log(message):
    HOME.mkdir(parents=True, exist_ok=True)
    if LOG.exists() and LOG.stat().st_size > 1_000_000:
        os.replace(LOG, LOG.with_suffix('.old.log'))
    with LOG.open('a', encoding='utf-8') as file:
        file.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {message}\n')


def hold_lock():
    """Lock held for the life of the process, so a crash can never leave Friday looking 'on'."""
    import msvcrt
    HOME.mkdir(parents=True, exist_ok=True)
    handle = open(LOCK, 'a+b')
    try:
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        handle.close()
        return None
    return handle


def is_running():
    handle = hold_lock()
    if handle is None:
        return True
    handle.close()
    return False
