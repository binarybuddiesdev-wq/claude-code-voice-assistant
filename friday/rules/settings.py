"""Your settings: which ones there are, what each can be, and what follows from them. Where they are kept is in outside/state.py."""
import re
import time

from friday.rules.languages import LANGUAGES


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
    'movement': 'full', 'text_size': 'normal',   # the looks, see CHOICES
    'material': 'ultramarine',  # has no effect any more: the window has one look since the glass engine. Kept, so that saved settings and older versions still fit
    'quiet': False, 'quiet_from': '22:00', 'quiet_until': '07:00',   # hours in which the assistant speaks only to answer you, and for reminders
    'learn': True,              # get better at your voice and the wake phrase from messages that were really yours
    'private': False,           # turn speech into text on this computer, see stt.py
    'local_voice': False,       # speak only with the plainer voice on this computer, never online
    'terminal_size': 14.5, 'terminal_font': 'Cascadia Mono', 'terminal_gap': 1.0, 'terminal_cursor': 'block', 'terminal_blink': True,   # how the terminals of the app look, all alike
    'terminal_shell': 'powershell', 'terminal_where': 'ask',   # what a new one starts, and whether it asks for the folder or takes that of the one you are in
    'terminal_copy': False, 'terminal_warn': True, 'terminal_rest': True,   # copy what is selected; ask before ending one in which Claude works; the ring rests while you type
    'terminal_split': 0.0,      # how high the list of terminals is above the agents, in points of the page; 0 = as high as it needs to be
    'browser_search': 'google', 'browser_keep': False,   # with whom the browser of the app looks for words; whether websites know you again after the app was closed
    'browser_claude': False, 'browser_sites': [],   # whether Claude Code may use that browser, and the websites that it may always open there. Pages of this computer need no permission
    'update_check': False,      # the app looks once a day whether there is a newer version; the installer asks
}
CHOICES = {'material': ('ultramarine', 'paper', 'carbon'), 'movement': ('full', 'calm'),
           'text_size': ('normal', 'large', 'largest'), 'corner': ('left', 'right'),
           'browser_search': ('google', 'bing', 'duckduckgo')}
OPTIONS = {**CHOICES, 'sensitivity': ('easy', 'normal', 'strict'), 'speak_replies': ('voice', 'always', 'never'), 'listen_to': ('me', 'friends', 'everyone'),
           'terminal_font': ('Cascadia Mono', 'Consolas', 'Courier New'), 'terminal_gap': (1.0, 1.25, 1.5), 'terminal_cursor': ('block', 'bar', 'underline'),
           'terminal_shell': ('powershell', 'cmd', 'bash', 'vs-cmd', 'vs-powershell'), 'terminal_where': ('ask', 'same')}
CAREFUL = {'private': True, 'local_voice': True, 'voice_answers': False, 'browser_keep': False, 'browser_claude': False}   # when it is not clear what you had chosen: rather too little sent or allowed than too much
LIMITS = {'speed': (-48, 48), 'end_silence_seconds': (1, 15), 'follow_up_seconds': (5, 30), 'terminal_size': (10, 26), 'terminal_split': (0, 4000)}   # for the command, the voice and the window alike

SPEED_STEP = 12


def is_late():
    return not 6 <= time.localtime().tm_hour < 22


def is_quiet(config, now=None):
    now = now or time.strftime('%H:%M')
    begin, end = config['quiet_from'], config['quiet_until']
    return bool(config['quiet']) and (begin <= now < end if begin < end else now >= begin or now < end if begin > end else False)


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


def names(config):
    return '" or "'.join([config['wake_phrase'], *config['also_called']])


def is_clock(text):
    return isinstance(text, str) and bool(re.fullmatch(CLOCK, text))


def next_speed(now, change):
    """'slower', 'faster' or 'normal', within what a voice can do."""
    slowest, fastest = LIMITS['speed']
    return max(slowest, min(fastest, now + {'slower': -SPEED_STEP, 'faster': SPEED_STEP}[change])) if change != 'normal' else 0
