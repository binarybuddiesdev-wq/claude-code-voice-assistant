"""Words that speech-to-text often gets wrong for you, and what you really said. Claude adds them when you correct it. Standard library only."""
import json

from friday.state import HOME, one_at_a_time, write_atomic

FILE = HOME / 'misheard.json'
MOST, LONGEST = 60, 60


def clean(text, longest=LONGEST):
    return ' '.join(''.join(letter for letter in text if letter.isprintable() and letter not in '"“”<>{}').split())[:longest]


def words():
    """Cleaned again here, because they are given to Claude and somebody else may have written the file."""
    try:
        known = json.loads(FILE.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return {}
    known = known if isinstance(known, dict) else {}
    return {clean(wrong): clean(right) for wrong, right in [*known.items()][-MOST:] if isinstance(right, str) and clean(wrong) and clean(right)}


def remember(wrong, right):
    wrong, right = clean(wrong), clean(right)
    if not wrong or not right or wrong.lower() == right.lower():
        return False
    with one_at_a_time():   # Claude and the window may both add a word
        known = {key: value for key, value in words().items() if key.lower() != wrong.lower()}
        write_atomic(FILE, json.dumps(dict([*known.items(), (wrong, right)][-MOST:]), ensure_ascii=False, indent=2) + '\n')
    return True


def forget(wrong):
    with one_at_a_time():
        known = words()
        kept = {key: value for key, value in known.items() if key.lower() != clean(wrong).lower()}
        write_atomic(FILE, json.dumps(kept, ensure_ascii=False, indent=2) + '\n')
    return len(kept) < len(known)
