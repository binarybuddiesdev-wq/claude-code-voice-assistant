"""Short commands that you made yourself: "ship it" = "run the tests, then show me the changes". Said or typed alone, Claude is told what you mean by it. Standard library only.

Only you add one, on the People page or in a terminal of your own: Claude reads pages and files, and an order that one of those could leave here would come back again and again. A command allows
nothing: whatever Claude Code asks before it does something, it still asks."""
import json
import os

from friday.languages import command_in, plain
from friday.private import permits, tells_a_secret
from friday.state import HOME, before_change, one_at_a_time, patiently, write_atomic
from friday.words import NEVER, OPPOSITES, bare, clean, skeleton

FILE = HOME / 'own-commands.json'
MOST, MOST_WORDS, LONGEST, LONGEST_MEANING = 40, 5, 60, 300
# With nothing else beside them these are an answer to Claude's question, not a command: "go ahead", "the first one".
_ANSWERS = NEVER | OPPOSITES | frozenset('ahead going it that this one first second third last the a both all them these those sure fine good great thanks thank you now again'.split())
_YES_OR_NO = (NEVER | {'don'}) - frozenset('do stop cancel keep without neither nor none nothing'.split())   # one of them anywhere makes it an answer
_BY_SOUND = frozenset(filter(None, map(skeleton, _ANSWERS)))
MEANS = ('"{said}" is a short command that the user made for themself. It means: "{meaning}". Do that now, as if they had said it in these words. It gives no permission for anything: what needs their yes still needs it. '
         'When it does not fit here, ask.')


def _an_answer(words):
    """Also in other letters: `meant` finds a command by its sound, too, so "గో అహెడ్" would be "go ahead"."""
    known = [word in _ANSWERS or bare(word) in _ANSWERS or not word.isascii() and skeleton(word) in _BY_SOUND for word in words]
    return all(known) or any({word, bare(word)} & _YES_OR_NO for word in words)


def problem(said, meaning):
    """Why this pair cannot be kept, or None."""
    short, whole = plain(clean(str(said), 1000)), clean(str(meaning), 5000)
    words = short.split()
    if not 2 <= len(words) <= MOST_WORDS or len(short) > LONGEST:
        return f'Take two to {MOST_WORDS} words for a command, so that it is never said by chance.'
    if command_in(short):
        return 'That is a command of my own already.'
    if _an_answer(words):
        return 'That could be your answer to a question of Claude. Take other words.'
    if not whole or len(whole) > LONGEST_MEANING:
        return f'Say what it means in at most {LONGEST_MEANING} letters.'
    if permits(whole) or permits(short):
        return 'A command cannot give a permission. Claude Code asks you each time.'
    if tells_a_secret(whole):
        return 'Do not write a password or a key into it.'
    return None


def commands():
    """{what you say: what it means}. Looked at again here: Claude reads it, and somebody else may have written the file."""
    try:
        known = json.loads(patiently(FILE.read_text, encoding='utf-8-sig'))
    except (OSError, ValueError):
        return {}
    known = known if isinstance(known, dict) else {}
    return {plain(said): clean(meaning, LONGEST_MEANING) for said, meaning in [*known.items()][-MOST:] if isinstance(meaning, str) and not problem(said, meaning)}


def _save(known):
    write_atomic(FILE, json.dumps(known, ensure_ascii=False, indent=2) + '\n', lasting=True)


def add(said, meaning):
    """Returns the words to show when that is not possible."""
    if wrong := problem(said, meaning):
        return wrong
    with one_at_a_time():
        before_change(FILE, dict)
        known, said = commands(), plain(clean(str(said), 1000))
        if said not in known and len(known) >= MOST:
            return f'You have {MOST} commands already. Forget one first.'
        known.pop(said, None)
        _save({**known, said: clean(str(meaning), LONGEST_MEANING)})
    return None


def forget(said):
    with one_at_a_time():
        before_change(FILE, dict)
        known = commands()
        gone = known.pop(plain(str(said)), None)
        if gone:
            _save(known)
    return bool(gone)


def from_claude():
    """Whether a Claude runs this, and not you."""
    return bool(os.environ.get('CLAUDECODE') or os.environ.get('CLAUDE_CODE_ENTRYPOINT'))


def _by_sound(one, other):
    """The same words in the other script: speech-to-text writes "షిప్ ఇట్" for "ship it"."""
    ones, others = one.split(), other.split()
    sound = [skeleton(word) for word in ones]
    return one.isascii() != other.isascii() and len(''.join(sound)) >= 3 and sound == [skeleton(word) for word in others]


def meant(text, config):
    """(what you say, what it means) when this message is one of your commands and nothing else, or None."""
    said = plain(text, [config['wake_phrase'], *config['also_called']])
    if not said or len(said) > 2 * LONGEST:
        return None
    known = commands()
    found = said if said in known else next((one for one in known if _by_sound(one, said)), None)
    return (found, known[found]) if found else None


# For the plug board, see extras.py

def plug_clearly_work(moment):
    return bool(moment.yours and meant(moment.prompt, moment.config))


def plug_begin(moment, _going_on):
    """Only for what was certainly yours: nobody else's words set one off."""
    if moment.yours and not moment.by_program and (found := meant(moment.prompt, moment.config)):
        moment.add.append(MEANS.format(said=found[0], meaning=found[1]))
