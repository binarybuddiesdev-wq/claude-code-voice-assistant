"""Is a spoken message for the project or just talk? What was learned about that from your own messages, so that it gets better with time and needs no setting. Standard library only.

Three teachers: the small Claude that decides each doubtful message (see small_talk.py), the Claude of the project when a message had nothing to do with work, and you, when you say that
something went to the wrong place. Your word counts most: such a message is kept as an example. From the others only single words are counted."""
import json
import math
import re

from friday.outside.state import before_change, HOME, log, one_at_a_time, patiently, SMALL_TALK, write_atomic
from friday.rules.private import for_memory
from friday.rules.words import clean, key, sounds, wanted_in, words

FILE = HOME / 'sorting.json'
PLACES = 'work', 'talk'
MOST_WORDS, MOST_EXAMPLES, LONGEST = 1500, 60, 160
NEWEST = 300             # so many of the words that came last always stay: each begins with a count of one, and would be the first to go
FULL = 200               # after so many times the counts of a word are halved, so that new habits can win against old ones
YOURS = 4                # how many decisions of the others your own word is worth
SURE, HITS = math.log(12), 2   # how much more a message must look like work than like talk to go to the project without asking, and by how many words
# What it knows on the first day. Only to save time: a message with two of these and no sign of ordinary talk is work without a question.
USUAL = """commit push merge rebase branch deploy build compile debug refactor function variable class component button page login header footer endpoint server database backend frontend api css html
javascript typescript python react node docker repo repository lint import dependency install script terminal stack trace exception folder file files codebase code tests unit feature schema query migration"""
PERSONAL = re.compile(r"\b(?:ha(?:ha)+|lol|joke\w*|funny|bored|tired|sleepy|hungry|sad|happy|feel\w*|friend\w*|mom|dad|mother|father|sister|brother|wife|husband|family|wedding|birthday|dinner|lunch|movie|song|remember|remind|forget|"
                      r"tell me about|i'?m|i am|my|me|you'?re|how are you|yesterday)\b|జోక్|బోర్|గుర్తు|నాకు|నేను|మా |हाहा|मज़ाक|बोर|याद|मुझे|मैं", re.IGNORECASE)


def _saved():
    try:
        saved = json.loads(patiently(FILE.read_text, encoding='utf-8-sig'))
    except (OSError, ValueError):
        saved = {}
    saved = saved if isinstance(saved, dict) else {}
    counts, examples = saved.get('words'), saved.get('examples')
    return ({word: two for word, two in counts.items() if isinstance(two, list) and len(two) == 2 and all(type(one) is int and 0 <= one <= 2 * FULL for one in two)} if isinstance(counts, dict) else {},
            [one for one in examples if isinstance(one, list) and len(one) == 2 and isinstance(one[0], str) and one[1] in PLACES] if isinstance(examples, list) else [])


def _save(counts, examples):
    if len(counts) > MOST_WORDS:   # of the older ones those that say least go first
        older = sorted(list(counts)[:-NEWEST], key=lambda word: -abs(counts[word][0] - counts[word][1]))
        gone = set(older[MOST_WORDS - NEWEST:])
        counts = {word: two for word, two in counts.items() if word not in gone}
    write_atomic(FILE, json.dumps({'words': counts, 'examples': examples[-MOST_EXAMPLES:]}, ensure_ascii=False) + '\n')


def _change(work):
    with one_at_a_time():
        before_change(FILE, dict)
        _save(*work(*_saved()))


def learned(text, place, from_you=False):
    """This message was for `place`. Never call it for one that `clearly_work` decided: then the assistant would only agree with itself more and more."""
    text = clean(for_memory(str(text)), LONGEST)
    if place not in PLACES or not text:
        return

    def work(counts, examples):
        for word in {key(word) for word in words(text)}:
            two = counts[word] = counts.pop(word, [0, 0])   # the one that came last stands last
            two[PLACES.index(place)] += YOURS if from_you else 1
            if max(two) >= FULL:
                counts[word] = [one // 2 for one in two]
        if from_you:
            examples = [*(one for one in examples if one[0].lower() != text.lower()), [text, place]]
        return counts, examples
    _change(work)


def clearly_work(text, learning=True):
    """Whether a message goes to the project without a question. It never says "clearly talk": that would let an instruction get lost, and the question is needed for the answer anyway."""
    if PERSONAL.search(text):
        return False
    counts, examples = _saved() if learning else ({}, [])
    known, score, hits = {key(word) for word in USUAL.split()}, 0.0, 0
    heard = {key(word) for word in words(text)} | {way for way in wanted_in(text) if way.startswith('L~')}   # "లాగిన్" is "login"
    usual_sounds = sounds(USUAL)
    for word in heard:
        work, talk = counts.get(word, (0, 0))
        usual = 3 if word in known or word in usual_sounds else 0
        worth = math.log((work + usual + 0.5) / (talk + 0.5))
        score, hits = score + worth, hits + (worth > 1)
    if any(place == 'talk' and len(heard & {key(word) for word in words(said)}) >= max(2, len(heard) / 2) for said, place in examples):   # you once said that something like this was talk
        return False
    return hits >= HITS and score >= SURE


def examples(text, most=6):
    """[(message, place)] that you put right, first of all those like this one."""
    wanted, saved = wanted_in(text), _saved()[1]
    order = sorted(range(len(saved)), key=lambda number: (-len(wanted & ({key(word) for word in words(saved[number][0])} | sounds(saved[number][0]))), -number))
    return [tuple(saved[number]) for number in order[:most]]


# For the plug board, see extras.py

def plug_was_talk(said):
    """The Claude of the project says that this message was no work."""
    if 0 < len(said) < 3 * LONGEST:
        learned(said, 'talk')
        log('learned that a message like the last one is just talk')


def plug_forgotten(pattern):
    if not pattern:
        with one_at_a_time():   # otherwise somebody who learns at this moment writes all of it again
            patiently(FILE.unlink, missing_ok=True)
    elif FILE.exists():
        phrase = re.compile(pattern, re.IGNORECASE)
        _change(lambda counts, examples: ({word: two for word, two in counts.items() if not phrase.search(word)}, [one for one in examples if not phrase.search(one[0])]))


def plug_clearly_work(moment):
    return clearly_work(moment.prompt, moment.config['learn'])


def plug_sorted(*message):
    learned(*message)


def plug_tell(moment):
    """Only for the one who sorts."""
    taught = examples(moment.prompt) if moment.session == SMALL_TALK and moment.yours and moment.config['learn'] else []
    return 'They corrected earlier where these belong: ' + '; '.join(f'"{said}" was {place.upper()}' for said, place in taught) + '.' if taught else ''
