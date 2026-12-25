"""What the steps have to tell while they go on. Whoever started them listens: the typed command prints it, the window draws it, and Claude Code's hook hands it to Claude.
A step never knows which of them it is, so none of them has to change with another one. Standard library only: the hook loads it.

When something cannot be done, a step raises `Refused` with the words for the user."""
from friday.rules.refusal import Refused

__all__ = 'Refused', 'tell', 'told_to'

_listeners = []


def told_to(listener):
    """From now on `listener(words, **facts)` gets everything. `facts` are for a screen that shows more than words, such as step='voice', done=5, of=20."""
    _listeners[:] = [listener]


def tell(words, **facts):
    for listener in _listeners:
        listener(words, **facts)
