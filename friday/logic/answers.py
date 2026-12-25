"""Your own way of saying "yes, allow it" and "no", recognised by its sound like the wake phrase."""
from collections import deque

import numpy as np

from friday.outside import wake
from friday.outside.state import HOME
from friday.rules import matching
from friday.rules.sound import RATE

FOLDER = HOME / 'answers'
KINDS = ('yes', 'no')
YOUR_VOICE = 0.50     # stricter than for the wake phrase
CLEARER = 0.04        # "yes" must also fit better than "no" by this much


def files():
    return {kind: FOLDER / f'{kind}.npz' for kind in KINDS}


def known():
    return all(file.exists() for file in files().values())


def save(templates):
    for kind, takes in templates.items():
        wake.write_arrays(files()[kind], np.savez, *takes)


def load():
    return [wake._saved(file) for file in files().values()]


def forget():
    for file in files().values():
        file.unlink(missing_ok=True)


def too_similar(yes, no):
    return min(matching.closest(one, other) for one in yes for other in no) < matching.SAME_WORD


class Answers:
    """Listens for one of the two answers. `owner` has to be you: friends cannot allow anything."""

    def __init__(self, owner):
        self.owner = owner
        self.words = {}
        for kind, file in files().items():
            templates = wake._saved(file)
            self.words[kind] = wake.WakeWord(templates, wake.strictness(templates))
        self.reset()

    def reset(self):
        self.lately, self.nearest, self.likeness = deque(maxlen=2 * RATE // 1600), dict.fromkeys(KINDS, 9.0), 0.0
        for word in self.words.values():
            word.reset()

    def details(self):
        return ', '.join(f'{kind} {self.nearest[kind]:.2f} (limit {word.threshold:.2f})' for kind, word in self.words.items()) + f', voice {self.likeness:.2f}'

    def heard_in(self, block):
        """'yes', 'no', or None. When in doubt it is not a yes."""
        self.lately.append(block)
        found = {kind: word.heard_in(block) for kind, word in self.words.items()}
        self.nearest = {kind: min(self.nearest[kind], word.closest) for kind, word in self.words.items()}
        if found['no']:
            return 'no'
        if found['yes']:
            close, other = self.words['yes'].closest, self.words['no'].closest
            likeness, who = self.owner.compare(np.concatenate(self.lately)[-3 * RATE // 2:])
            self.likeness = max(self.likeness, likeness)
            if other - close >= CLEARER and who == 'me' and likeness >= YOUR_VOICE:
                return 'yes'
        return None
