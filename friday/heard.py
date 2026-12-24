"""Words that speech-to-text often gets wrong for you, and what you really said. Claude adds them when you correct it. Standard library only."""
import json

from friday.state import HOME, write_atomic

FILE = HOME / 'misheard.json'
MOST, LONGEST = 60, 60


def clean(text):
    return ' '.join(''.join(letter for letter in text if letter.isprintable() and letter not in '"“”<>{}').split())[:LONGEST]


def words():
    try:
        return json.loads(FILE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def remember(wrong, right):
    wrong, right = clean(wrong), clean(right)
    if not wrong or not right or wrong.lower() == right.lower():
        return False
    known = {key: value for key, value in words().items() if key.lower() != wrong.lower()}
    write_atomic(FILE, json.dumps(dict([*known.items(), (wrong, right)][-MOST:]), ensure_ascii=False, indent=2) + '\n')
    return True


def forget(wrong):
    known = words()
    kept = {key: value for key, value in known.items() if key.lower() != clean(wrong).lower()}
    write_atomic(FILE, json.dumps(kept, ensure_ascii=False, indent=2) + '\n')
    return len(kept) < len(known)
