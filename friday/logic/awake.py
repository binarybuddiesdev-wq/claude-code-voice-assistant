"""The first thing that the hook asks. Every prompt in every project comes through here, also while the assistant is off, so this loads next to nothing."""
from friday.outside import state


def anybody():
    """Whether the assistant is on, or should be."""
    return state.is_running() or state.WANTED.exists()
