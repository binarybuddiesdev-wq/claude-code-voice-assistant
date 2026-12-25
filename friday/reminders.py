"""What the assistant should remind you of, and when. Said once, by the listener. Standard library only."""
import json
import re
import time
from datetime import datetime, timedelta

from friday.private import permits, without_private
from friday.state import HOME, before_change, one_at_a_time, patiently, write_atomic
from friday.words import clean

FILE, LAST = HOME / 'reminders.json', HOME / 'reminder-last.json'
MOST, LONGEST, FURTHEST = 30, 160, 366   # how many, letters, days
SPARE = 20   # more places for those that you put off, so that "remind me again" works with a full list, too
EVERY = ('day', 'weekday', 'week')
SNOOZE, SNOOZE_WITHIN = 10, 12 * 3600    # minutes; seconds after it was said in which "remind me again" makes sense


def waiting():
    """[(when, text, how often)], the next one first. Checked again here, because somebody else may have written the file."""
    try:
        known = json.loads(patiently(FILE.read_text, encoding='utf-8-sig'))
    except (OSError, ValueError):
        return []
    good = [(one[0], _good(one[1]), one[2] if len(one) == 3 and one[2] in EVERY else '') for one in (known if isinstance(known, list) else [])
            if isinstance(one, list) and len(one) in (2, 3) and type(one[0]) in (int, float) and 0 <= one[0] < 1e10 and isinstance(one[1], str)]   # a time that no calendar has would stop everybody who shows it
    return sorted(one for one in good if one[1])[:MOST + SPARE]


def _good(text):
    """It will be spoken, perhaps by an online voice, so private details are taken out as in every spoken line."""
    return clean(without_private(text), LONGEST)


def for_claude(text):
    """The words of a reminder as a Claude may read them. Somebody else in the room can set one, so it may allow nothing. It is still kept, and spoken as it is."""
    return '(it allows something, so its words are only spoken, and shown on the Today page)' if permits(text) else text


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


def _following(at, every):
    """The same time on the next day that counts."""
    at += timedelta(days=7 if every == 'week' else 1)
    while every == 'weekday' and at.weekday() > 4:
        at += timedelta(days=1)
    return at


def add(when, text, every='', most=MOST):
    """The moment at which it will be said, or None when something about it is not right."""
    at, text = moment(when.strip()), _good(text)
    if at is None or not text or every not in ('', *EVERY):
        return None
    if every == 'weekday' and at.weekday() > 4:
        at = _following(at, every)
    with one_at_a_time():
        before_change(FILE, list)
        known = waiting()
        if len(known) >= most:
            return None
        _save([*known, (at.timestamp(), text, every)])
    return at


def forget(text, at=None):
    """One by its words: the next one, or the one at the moment `at`. All of them with 'everything'."""
    with one_at_a_time():
        known = waiting()
        found = [one for one in known if text == 'everything' or one[1].lower() == clean(text, LONGEST).lower() and at in (None, one[0])]
        for one in found if text == 'everything' else found[:1]:
            known.remove(one)
        if found:
            _save(known)
    return bool(found)


def due():
    """The one to say now, as in `waiting`, or None. It stays in the list until `said`, so that it is not lost when no voice answers."""
    if not FILE.exists():
        return None
    known = waiting()
    return known[0] if known and known[0][0] <= time.time() else None


def said(one):
    """It leaves the list, or moves on to its next day when it comes again and again."""
    now, (when, text, every) = time.time(), one
    with one_at_a_time():
        known = waiting()
        if one in known:   # otherwise you deleted it meanwhile
            known.remove(one)
            if every:   # days on which the assistant was off are not made up for
                at = datetime.fromtimestamp(when)
                while at.timestamp() <= now:
                    at = _following(at, every)
                known.append((at.timestamp(), text, every))
            _save(known)
        write_atomic(LAST, json.dumps([now, text], ensure_ascii=False))


def last_said():
    """The one that was said a while ago, or ''."""
    try:
        at, text = json.loads(LAST.read_text(encoding='utf-8'))
        return _good(text) if time.time() - at < SNOOZE_WITHIN else ''
    except (OSError, ValueError, TypeError):
        return ''


def snooze(minutes=SNOOZE):
    """The last one once more, later. The moment, or None when there was none."""
    text = last_said()
    return add(str(minutes), text, most=MOST + SPARE) if text else None
