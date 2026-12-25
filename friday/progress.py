"""Short spoken news while Claude is still working, read from the conversation file that Claude Code writes."""
import json
import time
from pathlib import Path

from friday import state
from friday.hook import spoken_line

LOOK_EVERY = 0.5
GAP = 20         # seconds between two pieces of news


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


class Progress:
    def __init__(self):
        self.places, self.looked, self.said = {}, 0.0, -GAP

    def news(self):
        """The newest line that has not been said yet, or None."""
        now = time.monotonic()
        if now - self.looked < LOOK_EVERY:
            return None
        self.looked, latest = now, None
        turns = {turn.name: turn for turn in state.TURNS.glob('*')}
        self.places = {name: place for name, place in self.places.items() if name in turns}
        for name, turn in turns.items():
            try:
                latest = self.read(name, turn) or latest
            except (OSError, ValueError):  # the turn just ended, or its file is not readable
                pass
        if latest and now - self.said >= GAP:
            self.said = now
            return latest
        return None

    def read(self, name, turn):
        started = json.loads(turn.read_text(encoding='utf-8') or '{}')
        if not started.get('transcript'):
            return None
        started_at, place = self.places.get(name, (None, 0))
        if started_at != started['at']:
            place = started['size']
        with Path(started['transcript']).open('rb') as file:
            file.seek(place)
            new = file.read()
        new = new[:new.rfind(b'\n') + 1]
        self.places[name] = started['at'], place + len(new)
        found = [news_in(line) for line in new.decode('utf-8', 'replace').split('\n')]   # a line can have other signs in it that splitlines takes for its end
        return next((text for text in reversed(found) if text), None)
