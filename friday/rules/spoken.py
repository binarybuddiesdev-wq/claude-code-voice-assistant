"""The line that is spoken: which one it is, and what must not be in it."""
import json
import re

from friday.rules.private import without_private


MAX_SPOKEN_CHARS = 400


def for_voice(text, most):
    return re.sub(r'\s+', ' ', without_private(text[:4 * most])).strip()[:most] or None


def spoken_line(message, most=MAX_SPOKEN_CHARS):
    lines = re.findall(r'^(?:[>*_]|[^\S\n])*🔊[^\S\n]*(\S.*)$', message or '', flags=re.MULTILINE)
    return for_voice(lines[-1], most) if lines else None



def news_in(line):
    """The spoken line in one entry, unless it belongs to the final reply, which is spoken when Claude stops."""
    if '🔊' not in line and '\\ud83d\\udd0a' not in line:
        return None
    entry = json.loads(line)
    message = entry.get('message') or {}
    if entry.get('type') != 'assistant' or entry.get('isSidechain') or message.get('stop_reason') != 'tool_use':
        return None
    texts = [part.get('text', '') for part in message.get('content') or [] if part.get('type') == 'text']
    return spoken_line('\n'.join(texts))
