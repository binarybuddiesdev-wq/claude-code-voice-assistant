"""Calls that just failed, and messages in a voice that was not certain, kept for some minutes so that you can say "that was me". What was heard stays in the memory of the
background program and is gone when it ends; the file for the window holds only the times."""
import json
import time
from collections import deque

from friday.outside import state

MOST, MINUTES = 5, 10
WAIT = 6   # seconds for the background program to answer the window


class JustMissed:
    def __init__(self, file=state.NEAR):
        self.file = file
        self.calls = deque(maxlen=MOST)   # (when, what was heard)

    def add(self, heard):
        self.calls.append((time.time_ns() // 1_000_000, heard))
        self._tell()

    def _tell(self):
        state.write_atomic(self.file, json.dumps([when for when, _ in self.calls]))

    def has(self, when):
        return any(str(call[0]) == when for call in self.calls)

    def answer(self, learn):
        """The window says that one of them was you. `learn` gets what was heard and returns a word for how it went."""
        wanted = state.patiently(state.MINE.read_text, encoding='utf-8')
        if not wanted.isdigit():   # an answer that the window has not taken yet
            return
        call = next((call for call in self.calls if call[0] == int(wanted)), None)
        try:
            result = learn(call[1]) if call else 'gone'
        except Exception as error:
            state.log(f'could not learn from the call: {error!r}')
            result = 'failed'
        if call:
            self.calls.remove(call)
            self._tell()
        state.write_atomic(state.MINE, result)


# For the window

def lately(file=state.NEAR):
    """When, as numbers, the newest first."""
    try:
        times = json.loads(file.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    oldest = (time.time() - MINUTES * 60) * 1000
    return sorted((when for when in times if type(when) is int and when >= oldest), reverse=True) if isinstance(times, list) else []


def that_was_me(when):
    """What became of it: a word from wake.learn_confirmed or speaker.learn_confirmed, or 'gone', 'failed', 'off'."""
    state.write_atomic(state.MINE, str(int(when)))
    until = time.monotonic() + WAIT
    try:
        while time.monotonic() < until:
            time.sleep(0.1)
            if (answer := state.patiently(state.MINE.read_text, encoding='utf-8')) and not answer.isdigit():
                return answer
        return 'off'
    finally:
        state.remove(state.MINE)
