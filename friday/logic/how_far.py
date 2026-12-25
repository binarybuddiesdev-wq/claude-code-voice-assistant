"""You ask "how far are you?" while Claude works, and hear it at once: what it is doing, for how long, and what it said last. Claude itself is not asked, so its work goes on. Standard library only.

It is read from the conversation file that Claude Code writes. Only a message that is nothing but this question counts; everything else is for Claude."""
import json
import os
import time

from friday.outside import state
from friday.rules.asked import _at, _kind, is_asked
from friday.rules.feeling import split
from friday.rules.languages import LANGUAGES
from friday.rules.spoken import spoken_line

SHOWN = 'Told how far it is'
LOOK_AT = 400_000   # bytes at the end of the conversation file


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
