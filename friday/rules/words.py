"""Short texts that are kept or shown: cleaned, and compared by their words, also in another form or another script. Standard library only."""
import re
import unicodedata
from functools import lru_cache

COMMON = frozenset("""the and for you your that this with have was were are but not what when where which who how why can could would should will just like about from they them there then than into out our his her
its it's i'm don't did does doing done been being had has get got let make made want need now okay please yes yeah tell said say also some any all one more very much here know think going really thing things
yesterday today earlier remember talked discuss discussed hey claude code chey cheyyi cheppu adi idi undi unnadi kani mari ela enti okka naku nuvvu nenu ante inka user""".split())

# Written down wrongly or on purpose, one of these for another would turn an answer of yours around. Without apostrophes; every word that ends like "don't" counts, too.
NEVER = frozenset('''yes yeah yep no nope nah not never none nothing neither nor without cannot cant wont dont do stop cancel ok okay allow deny forbid accept reject refuse decline agree disagree approve keep
avunu kadu vaddu oddu ledu sare haan nahi nahin illai illa vendam venda houdu howdu beda అవును కాదు వద్దు లేదు ఆపు సరే हाँ हां नहीं मत ठीक ஆம் இல்லை வேண்டாம் சரி ಹೌದು ಇಲ್ಲ ಬೇಡ ಸರಿ'''.split())
# These are refused only for one another ("skip" = "run"): "log on" = "logon" is a usual correction.
OPPOSITES = frozenset('go wait skip run start stop pause continue on off true false enable disable add remove delete save use avoid push pull open close before after more less with'.split())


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

_NOT_ENGLISH = re.compile(r'[^\x00-\x7f]+')
_UNSEEN = re.compile('[\u00ad\u0300-\u036f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e\u2060-\u206f\u3164\ufe00-\ufe0f\ufeff\uffa0\U000e0000-\U000e0fff]')   # also accents, but not the vowel signs of Indian letters
_LOOKS_LIKE = str.maketrans('μаеорсухіјѕһԁԛԝкмтвнАВЕКМНОРСТУХІЈЅαοιυνρκτχΑΒΕΖΗΙΚΜΝΟΡΤΥΧıʼʻ’‘ʹ′`´', 'uaeopcyxijshdqwkmtbhABEKMHOPCTYXIJSaoiuvpktxABEZHIKMNOPTYXi' + "'" * 8)


def bare(text):
    """How a reader takes a text: without signs that cannot be seen, and with plain letters for those that only look like them. Every check of foreign words looks at this; it is never what is kept."""
    return _NOT_ENGLISH.sub(lambda found: _bare(found[0]), text).replace('`', "'")   # only these parts: a page can have a million letters


@lru_cache(20000)
def _bare(text):
    letters = _UNSEEN.sub('', unicodedata.normalize('NFD', unicodedata.normalize('NFKC', text))).translate(_LOOKS_LIKE)
    return unicodedata.normalize('NFC', ''.join(map(_plain_letter, letters)))


@lru_cache(5000)
def _plain_letter(letter):
    """Unicode's own name says which letter it is: LATIN SMALL LETTER O WITH STROKE, LATIN LETTER SMALL CAPITAL P. A list made by hand is never complete."""
    if letter.isascii() or '\u0900' <= letter <= '\u0d7f':
        return letter
    if unicodedata.category(letter) in ('Cf', 'Mn', 'Me'):   # not to be seen, or a mark on another letter
        return ''
    name = unicodedata.name(letter, '')
    found = re.search(r'\bLATIN .*\bLETTER (?:[A-Z]+ )*?([A-Z]{1,2})(?: WITH .*)?$', name) or re.search(r'\bLATIN .*\bLETTER SHARP (S)$', name) or re.match('REGIONAL INDICATOR SYMBOL LETTER (.)$', name)
    return letter if not found else found[1] if 'SMALL' not in name else found[1].lower()


def has_turned(text):
    """Letters upside down or reversed: `bare` reads them by their name, but some look like another one, and nobody writes them by chance."""
    return any(re.search('LETTER.* (TURNED|REVERSED|INVERTED|SIDEWAYS) ', unicodedata.name(letter, '')) for letter in set(text) if not letter.isascii())


def clean(text, longest=60):
    return ' '.join(''.join(letter for letter in ' '.join(text.split()) if letter.isprintable() and letter not in '"“”<>{}\u034f\u115f\u1160\u3164\uffa0').split())[:longest]


def tidy(text):
    """A note as Claude writes it, without the signs that only look like a command: `postgres`, tea & coffee, short; direct."""
    return re.sub(r'(?<!&)\s&\s(?!&)', ' and ', text.replace('`', '')).replace(';', ',')


def newest(parts, most):
    """As many of the last ones as fit."""
    while len(text := '; '.join(parts)) > most:
        parts = parts[1:]
    return text
