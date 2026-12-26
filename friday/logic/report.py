"""What somebody who helps you needs to know when something does not work, without anything about you: no voice, name, word, folder or project. It is only shown. You read it, copy it, and send it
yourself, or do not.

Nothing is copied out of the log or the settings here. Each line is looked up in a fixed list, and only the name from that list and a number are written down."""
import builtins
import collections
import platform
import re
import time

from friday.logic import extras
from friday.outside import claude_settings, state
from friday.rules import events, settings

DAYS = 7
OPEN_SETTINGS = tuple(name for name, usual in settings.DEFAULTS.items() if isinstance(usual, bool)) + tuple(settings.OPTIONS) + tuple(settings.LIMITS) + ('language',)   # each has only values of ours: yes or no, one of a few words, or a number
ERRORS = frozenset(name for name, one in vars(builtins).items() if isinstance(one, type) and issubclass(one, BaseException)) | {'PortAudioError', 'Empty', 'TimeoutExpired', 'JSONDecodeError', 'URLError', 'HTTPError', 'ConnectionClosed', 'LibraryNotFoundError'}
_ERROR = re.compile(r'\b([A-Z]\w{3,40})\b(?=\(|$|:)')
BEGIN = 'What went wrong, and what did you do just before? (Write it here.)\n\n\n'


def _lines(now=None):
    since = time.strftime('%Y-%m-%d', time.localtime((now or time.time()) - DAYS * 86400))
    for file in (state.LOG.with_suffix('.old.log'), state.LOG):
        try:
            yield from (line for line in file.read_text(encoding='utf-8', errors='replace').splitlines() if line[:10] >= since and re.match(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ', line))
        except OSError:   # there is none, or it is just being changed
            continue


def _known(text):
    """The title of this kind of line in the History on the Help page, or None. The title is ours; the line itself goes nowhere."""
    return next((title for pattern, _, title, _ in events.EVENTS if re.match(pattern, text)), None)


def counted(now=None):
    """(how often each kind of thing happened, how often each kind of error stood in the log, the lines of no known kind)"""
    kinds, errors, others = collections.Counter(), collections.Counter(), 0
    for line in _lines(now):
        text = line[20:]
        if title := _known(text):
            kinds[title] += 1
        else:
            others += 1
        errors.update({name for name in _ERROR.findall(text) if name in ERRORS})
    return kinds, errors, others


def _settings():
    config = state.load_config()
    return ', '.join(f'{name} {("on" if config[name] else "off") if isinstance(config[name], bool) else config[name]}' for name in OPEN_SETTINGS if name in config)


def _claude():
    try:
        return 'connected' if claude_settings.connected(claude_settings.read()) else 'not connected'
    except (OSError, ValueError):
        return 'its settings cannot be read'


def _there(*parts):
    return 'yes' if (state.HOME.joinpath(*parts)).exists() else 'no'


def text():
    """The whole report, for you to read first."""
    kinds, errors, others = counted()
    mode = 'off' if not state.is_running() else 'paused' if state.PAUSED.exists() else 'on'
    def listed(found):
        return '\n'.join(f'- {name}: {times}' for name, times in found.most_common()) or '- nothing'
    return (f'{BEGIN}----\nAssistant: {state.VERSION}, {mode}\nWindows: {platform.version()}, Python {platform.python_version()}, {platform.machine()}\nClaude Code: {_claude()}\n'
            f'Learned: name {_there("wake.npz")}, voice {_there("voiceprint.npy")}, answers {_there("answers", "yes.npz")}\nParts: {", ".join(extras.EXTRAS)}\n'
            f'Settings: {_settings()}\n\nIn the last {DAYS} days:\n{listed(kinds)}\n- other lines: {others}\n\nErrors:\n{listed(errors)}\n')
