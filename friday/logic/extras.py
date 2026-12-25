"""The plug board. Each part named here adds something to the talk with Claude, and none of them needs another one of them to be there: take a name out of `EXTRAS`, or delete its file, and
the rest goes on. A new part is a file with one or more of these functions, and its name here. Whoever calls does not know who answers, and nobody loads one of these files at the top of another one. Standard library only.

    plug_least(moment)            letters to keep free for this part, before the others take them
    plug_tell(moment)             text for Claude together with your message, or ''
    plug_take(moment)             answers your message itself, so that Claude Code never gets it: the words to show, or None
    plug_was_last(moment)         True when your last talk was with this part and not with Claude Code
    plug_begin(moment, going_on)  your message goes to Claude Code now; `going_on`: it was still at work
    plug_end(data, line, spoken)  its answer is there; `line` is the one with the speaker sign
    plug_noted(kind, text)        Claude wrote a note, such as ("remember", "likes tea"): True when this part has taken it
    plug_keep(...)                an exchange to remember, see memory.keep
    plug_long_without_a_note(moment)   True when Claude should look back for something worth noting
    plug_was_talk(said)           a message that went to Claude Code had nothing to do with work
    plug_take_notes(answer, all_kinds, said)   takes the notes out of an answer: (how many, words by which the talk may be looked for)
    plug_clearly_work(moment)     True when this message is for Claude Code without a question
    plug_sorted(said, place, from_you)   it was for "work" or "talk"
    plug_forget_talk(words)       you want an earlier talk deleted
    plug_forgotten(pattern)       you want everything with these words deleted; '' is everything

A fault in one of them is written into the log, and the others still get their turn."""
import importlib

from friday.outside import state

EXTRAS = 'notes', 'heard', 'style', 'memory', 'diary', 'morning', 'sorting', 'own_commands', 'how_far', 'projects', 'small_talk'   # in this order: it is also the order of the texts for Claude


def _call(name, event, details):
    try:
        work = getattr(importlib.import_module(f'friday.logic.{name}'), f'plug_{event}', None)
        return work(*details) if work else None
    except ModuleNotFoundError as error:
        if error.name != f'friday.logic.{name}':   # its own file is missing: it was taken out
            state.log(f'the part "{name}" failed: {error!r}')
    except Exception as error:
        state.log(f'the part "{name}" failed: {error!r}')
    return None


def each(event, *details):
    """What all parts say to this, without the empty answers."""
    return [answer for name in EXTRAS if (answer := _call(name, event, details))]


def first(event, *details):
    """The answer of the first part that has one, or None."""
    return next((answer for name in EXTRAS if (answer := _call(name, event, details))), None)


def told(moment):
    """The texts of all parts, in at most `moment.room` letters: each one sees how many are left for it."""
    kept, texts = {name: _call(name, 'least', (moment,)) or 0 for name in EXTRAS}, []
    moment.room -= sum(kept.values())
    for name in EXTRAS:
        moment.room += kept[name]
        if text := _call(name, 'tell', (moment,)):
            texts.append(text)
            moment.room -= len(text)
    return texts


def part(name):
    """One part for the pages and commands that show what it keeps, or None when it was taken out."""
    try:
        return importlib.import_module(f'friday.logic.{name}') if name in EXTRAS else None
    except ModuleNotFoundError as error:
        if error.name != f'friday.logic.{name}':
            raise
        return None


def ask(name, function, *details, otherwise=None):
    """What a `function` of this part returns, or `otherwise` when it was taken out."""
    found = part(name)
    return getattr(found, function)(*details) if found else otherwise
