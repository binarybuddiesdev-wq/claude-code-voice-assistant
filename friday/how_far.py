"""You ask "how far are you?" while Claude works, and hear it at once: what it is doing, for how long, and what it said last. Claude itself is not asked, so its work goes on. Standard library only.

It is read from the conversation file that Claude Code writes. Only a message that is nothing but this question counts; everything else is for Claude."""
import json
import os
import re
import time
from datetime import datetime

from friday import state
from friday.feeling import split
from friday.languages import LANGUAGES, plain
from friday.telling import spoken_line

SHOWN = 'Told how far it is'
LOOK_AT = 400_000   # bytes at the end of the conversation file
_NOW = r'(?: (?:right )?now| so far| yet| at the moment| ఇప్పుడు| అసలు| अभी| இப்போ| ಈಗ)?'
# ~ is any ending, Indian vowel signs included
ASKED = re.compile((r"(?:(?:so )?(?:how far (?:are you|along are you|did you get|have you (?:got|gotten|come)|is it|is the work)|how ?i?s (?:it|the work|that|everything) (?:going|coming(?: along)?)|what ?(?:a?re) you (?:doing|working on|up to)"
                   r"|what ?i?s (?:happening|going on|the status)|(?:are you|is it|is that) (?:done|ready|finished)|(?:are you )?still working(?: on it)?|how much longer|(?:give me (?:a|the) )?status(?: update)?|any (?:progress|news|update))"
                   r"|(?:ఇప్పుడు )?(?:(?:పని |work )?(?:ఎంత ?వరకు|ఎక్కడి ?దాకా|ఎక్కడి ?వరకు) వచ్చ~|(?:ఏం|ఏమి|ఏమ్) చేస్తున్నా~|(?:పని |work )?(?:అయిపోయిందా|అయిందా|అయ్యిందా)|ఇంకా ?ఎంత ?సేపు|ఇంకెంత ?సేపు|(?:status|స్టేటస్) (?:ఏంటి|చెప్పు|ఏమిటి))"
                   r"|(?:entha ?varaku|ekkadi ?daka) vach~|em chestunna~|(?:pani )?ayipoyinda"
                   r"|(?:अभी )?(?:(?:काम )?कहा[ँं] तक (?:पहु[ँं]च~|हुआ)|(?:काम )?कितना (?:हुआ|हो गया|बाकी है)|क्या कर रह~ (?:हो|है|हैं)|(?:काम )?हो गया(?: क्या)?|और कितना (?:समय|टाइम|time))"
                   r"|(?:kaam )?kahan tak (?:pahunch~|hua)|kya kar rah~ ho"
                   r"|(?:இப்போ )?(?:எவ்வளவு (?:தூரம்|முடிஞ்ச~)(?: ~)?|என்ன (?:பண்ற~|பண்ணிட்டு இருக்~|செய்ற~)|முடிஞ்சு?தா|முடிந்ததா)"
                   r"|(?:ಈಗ )?(?:(?:ಕೆಲಸ )?ಎಲ್ಲಿ ?ವರೆಗೆ ಬಂ~|(?:ಕೆಲಸ )?ಎಷ್ಟು ಆಯ್ತು|ಏ(?:ನ್|ನು) ಮಾಡ್ತಿದ್ದೀ~|ಮುಗೀ?ಿ?ತಾ|ಆಯ್ತಾ))" + _NOW).replace('~', r'[\w\u0900-\u0d7f]*'))
_TESTS = re.compile(r'\b(?:tests?|pytest|unittest|jest|vitest|check|lint)\b', re.IGNORECASE)
KINDS = {**dict.fromkeys(('Read', 'Glob', 'Grep', 'LS', 'LSP', 'NotebookRead'), 'looking'), **dict.fromkeys(('Edit', 'Write', 'MultiEdit', 'NotebookEdit'), 'changing'), **dict.fromkeys(('WebSearch', 'WebFetch'), 'searching')}


def is_asked(text, config):
    said = plain(text, [config['wake_phrase'], *config['also_called']])
    return len(said) < 60 and bool(ASKED.fullmatch(said))


def _kind(tool):
    """What a step is, by the name of its tool. Nothing else of it is ever spoken."""
    name, details = str(tool.get('name')), tool.get('input') if isinstance(tool.get('input'), dict) else {}
    if name in ('Bash', 'PowerShell'):
        return 'testing' if _TESTS.search(str(details.get('command'))) else 'running'
    return KINDS.get(name, 'thinking')


def _entries(file):
    """The last entries of the conversation, the newest first."""
    with open(file, 'rb') as talk:
        talk.seek(max(0, os.path.getsize(file) - LOOK_AT))
        lines = talk.read().split(b'\n')
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:   # the first one is cut, and the last one may just be written
            continue
        if isinstance(entry, dict) and not entry.get('isSidechain') and entry.get('type') in ('assistant', 'user'):
            yield entry


def _at(entry):
    try:
        return datetime.fromisoformat(str(entry.get('timestamp'))).timestamp()
    except ValueError:
        return None


def looked_up(file, began):
    """(what it is doing, the last line it said aloud in this work, or '')"""
    doing, said = None, ''
    for entry in _entries(file):
        if (at := _at(entry)) is not None and at < began - 2:
            break
        content = entry['message'].get('content') if isinstance(entry.get('message'), dict) else None
        parts = [part for part in content if isinstance(part, dict)] if isinstance(content, list) else []
        tools = [part for part in parts if part.get('type') == 'tool_use'] if entry['type'] == 'assistant' else []
        doing = doing or (_kind(tools[-1]) if tools else 'thinking')
        if entry['type'] == 'assistant':
            said = spoken_line('\n'.join(str(part.get('text', '')) for part in parts if part.get('type') == 'text'))
        if said:
            break
    return doing or 'thinking', split(said)[1] if said else ''


def _began(session):
    """When the work in this window began, or None when there is none."""
    try:
        began = (state.BUSY / session).stat().st_mtime
    except OSError:
        return None
    try:
        return min(began, float(json.loads(state.patiently((state.TURNS / session).read_text, encoding='utf-8'))['at']))
    except (OSError, ValueError, KeyError, TypeError):   # typed, so no answer aloud was promised
        return began


def answer(moment, began):
    words, minutes = LANGUAGES[moment.config['language']], round((time.time() - began) / 60)
    try:
        doing, said = looked_up(moment.transcript, began)
    except OSError:
        doing, said = 'thinking', ''
    return ' '.join(filter(None, [words['since'].format(minutes=minutes) if minutes > 1 else words['just_started'], words[f'doing_{doing}'], said]))


# For the plug board, see extras.py

def plug_take(moment):
    """Only for you: what Claude said last may be nobody else's business."""
    if not moment.yours or moment.config['speak_replies'] == 'never' or not is_asked(moment.prompt, moment.config) or (began := _began(moment.session)) is None:
        return None
    state.queue_speech(text=answer(moment, began))
    state.log('said how far the work is')
    return SHOWN
