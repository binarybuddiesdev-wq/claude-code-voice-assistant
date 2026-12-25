"""Who said what when several people talk in one message."""
import time

import numpy as np

from friday.rules.sound import RATE


PIECE = RATE // 10               # everything here is counted in pieces of 0.1 second
GAP, SHORTEST, LONGEST = 3, 3, 100   # silent pieces that end a stretch of speech; a shorter stretch is a cough; a longer one is cut, so that work can begin
PART, HOP = 15, 5                # pieces that are described together
# Measured on 20 made-up meetings of 2 to 20 out of 45 Telugu speakers, many without a pause between two of them, half in a room with echo and noise: the right person for 93 % of the
# speech with 2 or 3 people, 83 to 92 % with 5, 80 to 89 % with 10, 82 % with 20. In two real English meetings of four, where they also talk at once: 89 and 83 %.
# 0.35 is better there (93, 87 %), but takes different people for one in large groups (20 people: 68 %).
SAME = 0.40                      # groups of parts as alike as this, on average, are one person
FEWEST_BESIDE_YOU = 2            # the same when it is not a group: no voice of somebody else should be missed, see NOISE
FEWEST = 3                       # parts that make a person, 2.5 seconds; fewer are a moment in which two talked at once. 5 is a little better, but loses who says only a sentence
SWITCH = 1.5                     # how much more like the next person a moment must sound before the turn goes over
EDGE = 4                         # pieces around a change in which the quietest place is looked for, so that no word is cut in two
FORGET = 3600                    # seconds after which the numbers of unknown people begin again
MOMENT = 1.5                     # seconds that somebody else must talk to be worth mentioning when it is not a group
# Speech is noticed a little too long, so a pause in a noisy room was taken for one more voice, quiet and like nobody. A part that is not at least this much louder than the room when nobody speaks is left out.
# 26 Telugu speakers alone in noise of 14 and 8 dB: "2 people" in 23 and 31 % of the messages instead of 69 and 65 %, in a quiet room 27 % as before. With a second person who says 2.5 seconds as loud as the first:
# 96 and 88 % instead of 100 and 100 %, at a third of that 77 and 38 % instead of 100 and 73 %. A higher limit leaves out more noise, and more people.
NOISE = 1.3
KNOWN = 0.55                     # a person as close as this to a voiceprint has its name


def unit(vectors):
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


def people_in(vectors, weights):
    """The number of the person for each part: the two closest groups are joined until none are alike any more."""
    number = np.arange(len(vectors))
    alike, size = vectors @ vectors.T, np.array(weights, dtype=float)
    np.fill_diagonal(alike, -2)
    for _ in range(len(vectors) - 1):
        a, b = np.unravel_index(np.argmax(alike), alike.shape)
        if alike[a, b] < SAME:
            break
        alike[a] = alike[:, a] = (alike[a] * size[a] + alike[b] * size[b]) / (size[a] + size[b])
        size[a] += size[b]
        alike[a, a] = alike[b] = alike[:, b] = -2
        number[number == b] = a
    return number


def follow(likeness):
    """The most likely person for each piece of a stretch, when changing from one to another has a price (Viterbi)."""
    best, back = likeness[0].copy(), []
    for now in likeness[1:]:
        top = best.argmax()
        stay = best >= best[top] - SWITCH
        back.append(np.where(stay, np.arange(len(best)), top))
        best = np.where(stay, best, best[top] - SWITCH) + now
    path = [int(best.argmax())]
    for step in reversed(back):
        path.append(int(step[path[-1]]))
    return np.array(path[::-1])


class Stretch:
    """Speech without a pause."""

    def __init__(self, begin, sound, describe):
        self.begin, self.sound, self.pieces = begin, sound, len(sound) // PIECE
        starts = list(range(0, max(1, self.pieces - PART + 1), HOP))
        if self.pieces - PART > starts[-1]:
            starts.append(self.pieces - PART)
        self.parts = [(start, min(self.pieces, start + PART)) for start in starts]
        self.described = np.array([describe(sound[a * PIECE:b * PIECE]) for a, b in self.parts])
        self.loud = np.abs(sound[:self.pieces * PIECE]).reshape(self.pieces, PIECE).mean(axis=1)
        self.part_loud = np.array([self.loud[a:b].mean() for a, b in self.parts])
        self.words = {}

    def whose(self, centres):
        likeness, weight = np.zeros((self.pieces, len(centres))), np.full((self.pieces, 1), 1e-6)
        for (a, b), vector in zip(self.parts, self.described, strict=True):
            importance = 1.05 - np.abs(np.linspace(-1, 1, b - a))[:, None]   # the middle of a part says most about that moment
            likeness[a:b] += importance * (centres @ vector)
            weight[a:b] += importance
        return follow(likeness / weight)

    def cut(self, path):
        """[(first, last, person)], changed at the quietest place nearby."""
        edges = [0]
        for i in np.flatnonzero(np.diff(path)) + 1:
            low, high = max(edges[-1] + 1, i - EDGE), min(self.pieces, i + EDGE + 1)
            edges.append(low + int(self.loud[low:high].argmin()) if low < high else i)
        people = [path[0], *path[np.flatnonzero(np.diff(path)) + 1]]
        return [(a, b, int(who)) for a, b, who in zip(edges, [*edges[1:], self.pieces], people, strict=True) if b > a]


class Met:
    """People without a name keep their number from one message to the next. Only in memory, and only for a while."""

    def __init__(self):
        self.centres, self.last = {}, 0.0

    def number(self, centre, taken):
        now = time.monotonic()
        if now - self.last > FORGET:
            self.centres = {}
        self.last = now
        alike = {n: float(other @ centre) for n, other in self.centres.items() if n not in taken}
        n = max(alike, key=alike.get, default=None)
        if n is None or alike[n] < KNOWN:
            n = len(self.centres) + 1
        self.centres[n] = unit(self.centres.get(n, 0) + centre)
        return n
