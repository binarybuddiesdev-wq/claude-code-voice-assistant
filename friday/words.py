"""Short texts that are kept or shown: cleaned, and compared by their words, also in another form or another script. Standard library only."""
import re
import unicodedata
from functools import lru_cache

COMMON = frozenset("""the and for you your that this with have was were are but not what when where which who how why can could would should will just like about from they them there then than into out our his her
its it's i'm don't did does doing done been being had has get got let make made want need now okay please yes yeah tell said say also some any all one more very much here know think going really thing things
yesterday today earlier remember talked discuss discussed hey claude code chey cheyyi cheppu adi idi undi unnadi kani mari ela enti okka naku nuvvu nenu ante inka user""".split())


@lru_cache(20000)
def skeleton(word):
    """The consonants of a word, so that a word counts as the same in Latin and in Indian letters: speech-to-text writes "login" on one day and "లాగిన్" on the next."""
    sound = ''
    if word.isascii():
        for ways, one in (('ch', 'C'), ('sh', 's'), ('ph', 'f'), ('ck', 'k'), ('ce', 'se'), ('ci', 'si'), ('x', 'ks')):
            word = word.replace(ways, one)
        sound = re.sub('[aeiouyh\\W\\d_]', '', word.translate(str.maketrans('cqwjz', 'kkvgg')))
    else:
        for letter in unicodedata.normalize('NFC', word):
            name = unicodedata.name(letter, '')
            if 'ANUSVARA' in name:
                sound += 'n'
            elif ' LETTER ' in name and (spoken := name.split()[-1])[0] not in 'AEIOU':
                sound += {'C': 'C', 'J': 'g', 'Z': 'g', 'Y': '', 'H': '', 'W': 'v'}.get(spoken[0], 'f' if spoken.startswith('PH') else spoken[0].lower())
    return re.sub(r'(.)\1+', r'\1', sound)[:4]


def words(text):
    """What a text is about: the longer words."""
    found = re.findall(r"[^\W_][\w'\u0900-\u0d7f]*", str(text).lower())
    return [word for word in found if len(word) > 2 and word not in COMMON]


@lru_cache(20000)
def key(word):
    """The beginning of a word without its ending, so that "tests" finds "testing" and "married" finds "marry"."""
    if not word.isascii():
        return word[:5]
    word = word.split("'")[0] or word
    for ending in ('ing', 'ed', 'es', 's'):
        if word.endswith(ending) and len(word) - len(ending) >= 3 and not word.endswith('ss'):
            word = word[:-len(ending)]
            if ending in ('ing', 'ed') and word[-1] == word[-2] and len(word) > 3 and word[-1] not in 'lrs':   # running
                word = word[:-1]
            break
    return word[:6] if len(word) < 4 or word[-1] not in 'eiy' else word[:-1][:6]


def sounds(text):
    """Kept beside each exchange: L or I for the script, then the consonants."""
    return {f'{"L" if word.isascii() else "I"}~{sound}' for word in words(text) if len(sound := skeleton(word)) > 2}


def wanted_in(text):
    """What to look for: the words themselves, and their sound in the other kind of script."""
    return {key(word) for word in words(text)} | {('I' if one[0] == 'L' else 'L') + one[1:] for one in sounds(text)}


# Short texts

def clean(text, longest=60):
    return ' '.join(''.join(letter for letter in ' '.join(text.split()) if letter.isprintable() and letter not in '"“”<>{}').split())[:longest]


def tidy(text):
    """A note as Claude writes it, without the signs that only look like a command: `postgres`, tea & coffee, short; direct."""
    return re.sub(r'(?<!&)\s&\s(?!&)', ' and ', text.replace('`', '')).replace(';', ',')


def newest(parts, most):
    """As many of the last ones as fit."""
    while len(text := '; '.join(parts)) > most:
        parts = parts[1:]
    return text
