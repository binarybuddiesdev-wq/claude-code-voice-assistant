"""When a reminder is due, and what it may say."""
import re
from datetime import datetime, timedelta

from friday.rules.private import permits, without_private
from friday.rules.words import clean


MOST, LONGEST, FURTHEST = 30, 160, 366   # how many, letters, days
SPARE = 20   # more places for those that you put off, so that "remind me again" works with a full list, too
EVERY = ('day', 'weekday', 'week')
SNOOZE, SNOOZE_WITHIN = 10, 12 * 3600    # minutes; seconds after it was said in which "remind me again" makes sense


def cleaned(text):
    """It will be spoken, perhaps by an online voice, so private details are taken out as in every spoken line."""
    return clean(without_private(text), LONGEST)


def for_claude(text):
    """The words of a reminder as a Claude may read them. Somebody else in the room can set one, so it may allow nothing. It is still kept, and spoken as it is."""
    return '(it allows something, so its words are only spoken, and shown on the Today page)' if permits(text) else text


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


def following(at, every):
    """The same time on the next day that counts."""
    at += timedelta(days=7 if every == 'week' else 1)
    while every == 'weekday' and at.weekday() > 4:
        at += timedelta(days=1)
    return at
