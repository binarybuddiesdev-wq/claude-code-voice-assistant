"""What the assistant finds out about your way of speaking, from messages that were certainly yours. Numbers and words only, no sound,
and only on this computer: how your calls sound to the voice check, how you usually talk, and which words are often misheard."""
import json

from friday.outside.state import before_change, HOME, log, one_at_a_time, patiently, write_atomic
from friday.rules.manner import compared, ENOUGH, HIGHEST_BAR, is_number, KEEP, LEAST, LESS_SLACK, LOWEST_BAR, measure, MORE_SLACK, MOST_SLACK, ROOM

FILE = HOME / 'your-way.json'


def _saved():
    try:
        saved = json.loads(patiently(FILE.read_text, encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return saved if isinstance(saved, dict) else {}


def load():
    """Only what can be used: a damaged file must not keep the assistant from starting."""
    saved = _saved()
    calls, manner, slack = (saved.get(part) for part in ('calls', 'manner', 'slack'))
    return {'calls': [one for one in calls if is_number(one)] if isinstance(calls, list) else [],
            'manner': [one for one in manner if isinstance(one, dict) and all(is_number(one.get(part)) for part in LEAST)] if isinstance(manner, list) else [],
            'slack': slack if is_number(slack) else 1.0}


def _change(change):
    """`change` gets what is known and returns what is new in it. The listener learns several things at the same moment."""
    try:
        with one_at_a_time():
            before_change(FILE, dict)
            known = load()
            write_atomic(FILE, json.dumps({**known, **change(known)}))
    except OSError as error:   # in use all the time, or the disk is full: what is known stays, and your message matters more
        log(f'could not keep what I just learned about your way of talking: {type(error).__name__}')


def keep(kind, value):
    _change(lambda known: {kind: [*known[kind], value][-KEEP:]})


# Your calls

def call_was_yours(likeness):
    keep('calls', round(float(likeness), 3))


def voice_bar():
    """How much a call has to sound like a known voice. None until enough real calls were heard, or when they do not tell voices apart.
    The weakest one in eight does not count: a single call in a noisy moment would switch this off. Calling again always helps."""
    calls = sorted(load()['calls'])
    if len(calls) < ENOUGH:
        return None
    bar = min(calls[len(calls) // ENOUGH] - ROOM, HIGHEST_BAR)
    return bar if bar >= LOWEST_BAR else None


# Your pauses

def slack():
    return min(MOST_SLACK, max(1.0, float(load()['slack'])))


def sent_too_early(too_early):
    """You were still talking, or you were not: how much longer than usual to wait for you."""
    now = slack()
    if too_early and now < MOST_SLACK or not too_early and now > 1:
        _change(lambda _: {'slack': round(min(MOST_SLACK, slack() * MORE_SLACK) if too_early else max(1.0, slack() * LESS_SLACK), 3)})


# Your manner


def manner_of(audio, remember=keep):
    """How this message differs from your usual way of talking ('' = as always), and remembers it. `remember`: who does that, because it writes a file, and your message is waiting."""
    now = measure(audio)
    if now is None:
        return ''
    found = compared(now, load()['manner'])
    remember('manner', now)
    return ' and '.join(found) if len(found) < 3 else f'{found[0]}, {found[1]} and {found[2]}'
