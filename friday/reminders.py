"""What Friday should remind you of, and when. Said once, by the listener. Standard library only."""
import json
import re
import time
from datetime import datetime, timedelta

from friday.heard import clean
from friday.hook import PRIVATE
from friday.state import HOME, one_at_a_time, write_atomic

FILE = HOME / 'reminders.json'
MOST, LONGEST, FURTHEST = 30, 160, 366   # how many, letters, days


def waiting():
    """[(when, text)], the next one first. Checked again here, because somebody else may have written the file."""
    try:
        known = json.loads(FILE.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return []
    good = [(one[0], _good(one[1])) for one in (known if isinstance(known, list) else [])
            if isinstance(one, list) and len(one) == 2 and type(one[0]) in (int, float) and isinstance(one[1], str)]
    return sorted((when, text) for when, text in good if text)[:MOST]


def _good(text):
    """It will be spoken, perhaps by an online voice, so private details are taken out as in every spoken line."""
    return clean(PRIVATE.sub(' ', text), LONGEST)


def _save(known):
    write_atomic(FILE, json.dumps(known, ensure_ascii=False, indent=2) + '\n', lasting=True)


def moment(when, now=None):
    """'20' = in 20 minutes; '18:30' = today, or tomorrow when that is over; '2026-12-26 09:00'. None when it is none of these."""
    now = now or datetime.now()
    try:
        if re.fullmatch(r'\d{1,6}', when):
            found = now + timedelta(minutes=int(when))
        elif re.fullmatch(r'\d{1,2}:\d\d', when):
            hour, minute = map(int, when.split(':'))
            found = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            found += timedelta(days=found <= now)
        else:
            found = datetime.strptime(when, '%Y-%m-%d %H:%M')
    except (ValueError, OverflowError):
        return None
    return found if now < found <= now + timedelta(days=FURTHEST) else None


def add(when, text):
    """The moment at which it will be said, or None when something about it is not right."""
    at, text = moment(when.strip()), _good(text)
    if at is None or not text:
        return None
    with one_at_a_time():
        known = waiting()
        if len(known) >= MOST:
            return None
        _save([*known, (at.timestamp(), text)])
    return at


def forget(text):
    """One by its words, or all of them with 'everything'."""
    with one_at_a_time():
        known = waiting()
        kept = [] if text == 'everything' else [one for one in known if one[1].lower() != clean(text, LONGEST).lower()]
        if len(kept) < len(known):
            _save(kept)
    return len(kept) < len(known)


def due():
    """The next one whose time has come, taken off the list, so that it is said only once. None when there is none."""
    if not FILE.exists():
        return None
    now = time.time()
    if not any(when <= now for when, _ in waiting()):
        return None
    with one_at_a_time():
        known = waiting()
        if not known or known[0][0] > now:
            return None
        _save(known[1:])
    return known[0][1]
