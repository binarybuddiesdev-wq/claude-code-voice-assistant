"""Whether two sounds are the same word: compared by how they sound, never by how they are written."""
import re

import numpy as np


STEP = 1280          # 80 ms

# Distances: 0 = identical. The limit sits just under the closest ordinary speech, within these bounds.
LOOSEST, STRICTEST, MARGIN = 0.46, 0.28, 0.06
SAME_WORD = 0.42     # recordings of one wake word further apart than this are probably different words
NEAR_MISS = 0.08
CONFIRMED = 0.50     # the same for a call that you say was yours
WEAK = 0.03          # a call that misses by this much counts when it is your voice
CALLED_AGAIN = 1, 10   # two calls that just fail, this many seconds apart, in your voice: you are calling and I am not hearing it

GAP_INSIDE = 0.3     # seconds of silence that can still be inside one name
WELL_KNOWN = 0.2     # an example this close to a known one teaches nothing new

MOST_LEARNED = 6


class Matcher:
    """Finds a template anywhere in a stream, allowing for faster or slower speech (dynamic time warping)."""

    def __init__(self, template):
        self.template = template
        self.reset()

    def reset(self):
        size = len(self.template)   # plain lists: numbers taken one by one out of an array cost three times as long
        self.cost, self.steps, self.lengths = [0.0] + [np.inf] * size, [0] * (size + 1), [0] * (size + 1)

    def distance(self, vector):
        cost, steps, lengths = [0.0], [0], [0]
        for i, step in enumerate((1 - self.template @ vector).tolist(), 1):
            best, taken, length = self.cost[i - 1], self.steps[i - 1], self.lengths[i - 1] + 1
            if cost[-1] < best:
                best, taken, length = cost[-1], steps[-1], max(lengths[-1], 1)
            if self.cost[i] < best:
                best, taken, length = self.cost[i], self.steps[i], self.lengths[i] + 1
            cost.append(best + step)
            steps.append(taken + 1)
            lengths.append(length)
        self.cost, self.steps, self.lengths = cost, steps, lengths  # lengths: how many vectors the match covers
        return cost[-1] / max(steps[-1], 1)


def unit(vectors, centre):
    centred = np.asarray(vectors, dtype=np.float32) - centre
    return centred / np.linalg.norm(centred, axis=-1, keepdims=True)


def closest(template, vectors):
    matcher = Matcher(template)
    return min((matcher.distance(vector) for vector in vectors), default=np.inf)


def spoken_part(audio):
    """The word alone: the strongest stretch of sound, without the tone before it or a noise after it."""
    level = np.array([np.sqrt(np.mean(audio[i:i + 320] ** 2)) for i in range(0, len(audio) - 320, 320)])
    loud = np.flatnonzero(level > max(level.max() * 0.08, 2.5 * np.percentile(level, 10)))
    if not len(loud):
        return audio[:0]
    stretches = np.split(loud, np.flatnonzero(np.diff(loud) > GAP_INSIDE * 50) + 1)
    word = max(stretches, key=lambda stretch: level[stretch].sum())
    return audio[max(0, word[0] * 320 - 800):word[-1] * 320 + 1600]


def agree(template, others):
    """A cough or a different word must not become part of the wake word."""
    return not others or min(closest(template, other) for other in others) < SAME_WORD


def matching(takes, wanted):
    """`wanted` takes that all sound alike, or None. A bad take, even the first one, does not get in the way of the good ones."""
    from itertools import combinations
    for group in combinations(takes[::-1], wanted):
        if all(agree(one, [other]) for one, other in combinations(group, 2)):
            return list(group)
    return None


def file_name(phrase):
    return re.sub(r'[\\/:*?"<>|.]', '', ' '.join(phrase.lower().split())) + '.npz'
