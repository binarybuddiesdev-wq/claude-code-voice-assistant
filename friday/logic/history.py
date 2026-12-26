"""What the History on the Help page shows: read from the log, which says what was done with each sound, but never the words."""
import re
import time
from functools import lru_cache

from friday.outside import state
from friday.rules.events import EVENTS


def _files():
    """The log files and what they look like now. Everything below is kept until that changes: the page asks every three seconds, and mostly nothing is new."""
    return tuple((file, file.stat().st_size, file.stat().st_mtime_ns) for file in (state.LOG.with_suffix('.old.log'), state.LOG) if file.exists())


@lru_cache(1)
def _lines(files):
    return [line for file, *_ in files for line in file.read_text(encoding='utf-8', errors='replace').splitlines()]


@lru_cache(2)
def _shown(files, most):
    found = []
    for line in reversed(_lines(files)):
        for pattern, kind, title, words in EVENTS:
            if match := re.match(pattern, line[20:]):
                found.append([line[:10], line[11:16], kind, title, words(match) if callable(words) else words])
                break
        if len(found) == most:
            break
    return found


def shown(most=150):
    """The newest first: [day, time, kind, title, explanation]."""
    return _shown(_files(), most)


def counts():
    """How well the name works: [wake-ups, those for nothing, sounds in other voices that were kept out]."""
    today = [line[20:] for line in _lines(_files()) if line.startswith(time.strftime('%Y-%m-%d'))]
    return [sum(line.startswith(start) for line in today) for start in ('woke up (', ('that was not a voice I know', 'you called, but I heard no message'), 'something sounded like my name, but not')]
