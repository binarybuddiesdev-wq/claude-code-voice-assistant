"""Several people in one message: who said what. Works on this computer, while you are still talking, so that nothing has to be waited for."""
import itertools
import json
import queue
import threading
import time
from collections import deque

import numpy as np

from friday.outside import state
from friday.rules.sound import RATE
from friday.rules.together import EDGE, FEWEST, FEWEST_BESIDE_YOU, GAP, KNOWN, LONGEST, Met, MOMENT, NOISE, PART, people_in, PIECE, SHORTEST, Stretch, unit
from friday.rules.voices import CLEARLY_OTHER

NUMBERS = itertools.count(1)     # of the messages
CHANGING = threading.Lock()      # around state.WHO_SAID: a late result must not land on the next message
LOOK_AGAIN = 200                 # pieces of new speech after which the people are sorted once more, so that little is left to do at the end


class Group:
    """Takes the sound of one message piece by piece. `finish` gives [(name, seconds, words)]: 'me', a friend's name, or 1, 2, 3... for people it does not know."""

    def __init__(self, voices, people, transcriber=None, met=None, together=True):
        self.voices, self.people, self.transcriber, self.met, self.together = voices, people, transcriber, met or Met(), together
        self.stretch, self.silent, self.at, self.new = [], 0, 0, 0
        self.room = []        # how loud each piece is in which nobody speaks
        self.before = deque(maxlen=GAP)   # speech is noticed a little late: without this the first word is missing
        self.found, self.waiting, self.left_out = [], queue.Queue(), []
        self.strange = []     # numbers about each voice it does not know, for the log
        self.unsure = False   # somebody may have talked whom `finish` does not name
        self.thread = threading.Thread(target=self.work, daemon=True)
        self.thread.start()

    def add(self, block, talking):
        self.at += 1
        if not talking:
            self.room.append(float(np.abs(block).mean()))
        if talking and not self.stretch:
            self.stretch.extend(self.before)
        self.before.append(block)
        if talking or self.stretch:
            self.stretch.append(block)
            self.silent = 0 if talking else self.silent + 1
            if self.silent >= GAP or len(self.stretch) >= LONGEST:
                self.cut()

    def cut(self):
        spoken = len(self.stretch) - self.silent
        if spoken >= SHORTEST:
            self.waiting.put((self.at - len(self.stretch), np.concatenate(self.stretch[:spoken])))
        if not self.silent:   # cut in the middle of speech: nothing is said twice
            self.before.clear()
        self.stretch, self.silent = [], 0

    def work(self):
        """Voices first; between them the words, so that most are written while you still talk."""
        unwritten = []
        while True:
            try:
                item = self.waiting.get(block=not unwritten)
                if item is None:
                    return
                self.found.append(Stretch(*item, self.voices.describe))
                self.new += self.found[-1].pieces
                if self.transcriber and self.new >= LOOK_AGAIN:
                    self.new, unwritten = 0, self.sorted()[0]
            except queue.Empty:
                stretch, first, last, _ = unwritten.pop(0)
                self.words(stretch, first, last)
            except Exception as error:   # your message matters more
                self.unsure = True
                state.log(f'could not tell who spoke: {error!r}')

    def words(self, stretch, first, last, until=float('inf')):
        for (a, b), words in stretch.words.items():   # a change that moved a little does not change the words
            if abs(a - first) <= EDGE and abs(b - last) <= EDGE:
                return words
        if not self.transcriber or time.monotonic() > until:
            return ''
        return stretch.words.setdefault((first, last), self.transcriber.text(stretch.sound[first * PIECE:last * PIECE]))

    def stop(self):
        self.cut()
        self.waiting.put(None)

    def only_noise(self, loud):
        """No louder than the room when nobody speaks: a pause that was taken for speech. Never in a group: there a soft voice that is left out would make the message yours alone."""
        known = not self.together and len(self.room) >= GAP   # without a pause the room is not known, and everybody counts
        return loud < NOISE * np.median(self.room) if known else loud < 0

    def sorted(self):
        """([(stretch, first piece, last piece, person)], what each person sounds like)."""
        vectors = np.concatenate([stretch.described for stretch in self.found])
        length = np.array([b - a for stretch in self.found for a, b in stretch.parts])
        clear = length == PART if (length == PART).any() else length > 0
        voice = clear & ~self.only_noise(np.concatenate([stretch.part_loud for stretch in self.found]))
        clear = voice if voice.any() else clear
        number = people_in(vectors[clear], length[clear])
        persons, many = np.unique(number, return_counts=True)
        fewest = FEWEST if self.together else FEWEST_BESIDE_YOU
        enough = many >= fewest if (many >= fewest).any() else np.arange(len(many)) == many.argmax()
        every = np.array([unit(vectors[clear][number == person].sum(axis=0)) for person in persons])
        persons, centres, self.left_out = persons[enough], every[enough], every[~enough]
        whole = [[] for _ in persons]   # once more, from parts in which only one person talks
        for stretch in self.found:
            path = stretch.whose(centres)
            for (a, b), vector in zip(stretch.parts, stretch.described, strict=True):
                if b - a == PART and (path[a:b] == path[a]).all():
                    whole[path[a]].append(vector)
        centres = np.array([unit(np.sum(own, axis=0)) if own else centre for own, centre in zip(whole, centres, strict=True)])
        return [(stretch, *one) for stretch in self.found for one in stretch.cut(stretch.whose(centres))], centres

    def closest(self, centre):
        return max(((float((prints @ centre).max()), name) for name, prints in self.people.items()), default=(0, ''))

    def named(self):
        """[(stretch, first piece, last piece, name)]"""
        if not self.found:
            return []
        pieces, centres = self.sorted()
        names, taken = {}, set()
        known = KNOWN if self.together else CLEARLY_OTHER   # when you talk alone, an unclear moment is yours and not a stranger's
        for person in dict.fromkeys(person for *_, person in pieces):   # numbered as they begin to talk
            likeness, name = self.closest(centres[person])
            if likeness < known:
                name = self.met.number(centres[person], taken)
                taken.add(name)
            names[person] = name
            if likeness < known:
                self.strange.append((name, self.numbers(pieces, person, likeness)))
        # A word or two of somebody else is given to whoever sounds closest. In 288 messages with one it is noticed in 81 %; without one, 13 % of 288 count as unsure, too.
        # Measured with one known voice. A friend's word sounds known, but the friend is not among the names.
        brief = [vector for stretch in self.found if stretch.pieces < PART and not self.only_noise(stretch.part_loud).all() for vector in stretch.described]
        for likeness, name in map(self.closest, (*self.left_out, *brief)):
            self.unsure |= likeness < CLEARLY_OTHER or name not in names.values()
        return [(stretch, first, last, names[person]) for stretch, first, last, person in pieces]

    @staticmethod
    def numbers(pieces, person, likeness):
        """How such a voice differs from the rest of the message, so that a wrong second voice can be understood later. No sound and no words."""
        def loud(own):
            values = [stretch.loud[a:b] for stretch, a, b, who in pieces if (who == person) == own]
            return float(np.concatenate(values).mean()) if values else 0.0
        length, begins = sum(b - a for _, a, b, _ in pieces), next(i for i, piece in enumerate(pieces) if piece[3] == person)
        before = sum(b - a for _, a, b, _ in pieces[:begins])
        return f'likeness {likeness:.2f}, {loud(True) / max(loud(False), 1e-9):.1f} times as loud as the others, begins after {100 * before / max(length, 1):.0f} % of the speech'

    def finish(self, patience=4):
        """After `patience` seconds the words that are not written yet are left out; who spoke is always there."""
        until = time.monotonic() + patience
        self.stop()
        self.thread.join(30)
        self.unsure |= self.thread.is_alive()
        turns = []
        for stretch, first, last, name in self.named():
            words, seconds = self.words(stretch, first, last, until), (last - first) * PIECE / RATE
            if turns and turns[-1][0] == name:
                turns[-1][1:] = turns[-1][1] + seconds, f'{turns[-1][2]} {words}'.strip()
            else:
                turns.append([name, seconds, words])
        return [(name, round(seconds, 1), words) for name, seconds, words in turns]


def expect(group):
    """Tells `hook.py` that who said what will follow, or without a group that it will not. Returns the number of the message for `tell`."""
    with CHANGING:
        number = next(NUMBERS)
        state.remove(state.WHO_SAID)
        if group:
            state.write_atomic(state.WHO_SAID, json.dumps({'group': group.together, 'message': number}))
        return number


def tell(group, number):
    """Leaves for `hook.py` who said what in message `number`, if that is still the one that is being sent."""
    turns = group.finish()
    talked = {}
    for name, seconds, _ in turns:
        talked[name] = talked.get(name, 0) + seconds
    if not group.together:   # a cough or a word from the television is not worth a remark
        turns = [turn for turn in turns if turn[0] == 'me' or talked[turn[0]] >= MOMENT]
    with CHANGING:
        try:
            now = json.loads(state.patiently(state.WHO_SAID.read_text, encoding='utf-8')).get('message')
        except (OSError, ValueError):
            now = None   # sent long ago, or lost
        if now == number:
            state.write_atomic(state.WHO_SAID, json.dumps({'group': group.together, 'message': number, 'unsure': bool(group.unsure), 'turns': turns}, ensure_ascii=False))
    if len(talked) > 1:
        state.log(f'{len(talked)} people spoke in this message, {sum(isinstance(name, str) for name in talked)} of them I know')
        for name, numbers in group.strange:
            state.log(f'voice {name}, not known: {talked.get(name, 0):.1f} s, {numbers}')
