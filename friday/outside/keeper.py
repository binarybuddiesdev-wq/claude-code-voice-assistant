"""Keeps one terminal of the app alive, also while the app is closed. A program of its own for each: `run.py keeper <its number>`. It holds the text window (console.py), remembers what was last on its screen,
and lets the app and the listener come and go through a pipe of this computer. Whoever comes has to know the key, which lies in your data folder; without it nothing is answered.

The other half of this file is what those two use: `begin`, `alive`, `ask`. A keeper goes on after an update with the program it was started with, so a newer app may meet an older keeper: add answers, never change one."""
import base64
import itertools
import json
import os
import re
import secrets
import sys
import threading
import time
from multiprocessing import AuthenticationError
from multiprocessing import connection
from pathlib import Path

from friday.outside import programs, state, window

FOLDER = state.HOME / 'terminals'   # <number>.json: what the app keeps about it; <number>.door: how to reach its keeper, only while there is one
NUMBER = re.compile(r'[0-9a-f]{12}')
MOST, SPARE = 4_000_000, 500_000   # bytes of its past, about 40,000 lines; cut only now and then
AT_ONCE = 250_000            # bytes in one answer
BEHIND, PATIENCE = 1_000_000, 0.5   # when the app is so far behind, the program in the terminal waits a moment, as in every terminal
READS_ON = 2                 # seconds in which it must ask again to count as still reading
LONGEST_WAIT = 20            # seconds until an answer without news
LARGEST = 4_000_000          # bytes of one request; a long pasted text
STARTS, ANSWERS = 12, 5      # seconds until a new keeper must be there; until it must answer
MODES = re.compile(rb'\x1b\[\?([\d;]{1,40})([hl])')
TITLE = re.compile(rb'\x1b\][02];([^\x07\x1b]{0,300})(?:\x07|\x1b\\)')
PLACE = rb'\x1b\]9;9;%b;"?([^\x07\x1b"]{1,600})"?(?:\x07|\x1b\\)'   # with the secret word of this terminal, see shells.starts
UNFINISHED = 1000   # a sign for the terminal can come in two parts


# What it remembers

class Memory:
    """Everything that was written to the screen, counted from the first byte. The sizes belong to it: the same bytes in a window of another width give another picture."""

    def __init__(self, cols, rows, sign=''):
        self.marks = (TITLE, 'title'), (re.compile(PLACE % re.escape(sign.encode())), 'place')
        self.written, self.begins, self.sizes, self.modes = bytearray(), 0, [(0, cols, rows)], {}
        self.title, self.place, self.rest = '', '', b''

    @property
    def end(self):
        return self.begins + len(self.written)

    def add(self, some):
        self.written += some
        looked = self.rest + some
        for pattern, name in self.marks:
            if found := pattern.findall(looked):
                setattr(self, name, found[-1].decode('utf-8', 'replace'))
        self.rest = looked[-UNFINISHED:]
        if len(self.written) > MOST + SPARE:
            self.forget(len(self.written) - MOST)

    def forget(self, many):
        """The oldest lines go. What they had switched on stays on, such as the second screen of a program that began long ago."""
        cut = self.written.find(b'\n', many) + 1 or many
        for numbers, on in MODES.findall(self.written[:cut]):
            self.modes.update(dict.fromkeys(numbers.split(b';'), on))
        del self.written[:cut]
        self.begins += cut
        known = [size for size in self.sizes if size[0] <= self.begins][-1:]
        self.sizes = [(self.begins, *known[0][1:]), *(size for size in self.sizes if size[0] > self.begins)]

    def resized(self, cols, rows):
        if self.sizes[-1][1:] != (cols, rows):
            self.sizes.append((self.end, cols, rows))

    def since(self, at):
        """(where it goes on, [[columns, rows, bytes]], whether something before it is gone)"""
        gone = at < self.begins
        begin = self.begins if gone else min(at, self.end)
        end, pieces = min(self.end, begin + AT_ONCE), []
        for (start, cols, rows), (stop, *_) in zip(self.sizes, [*self.sizes[1:], (end,)], strict=True):
            low, high = max(start, begin), min(stop, end)
            if low < high or start >= begin and stop <= end:   # a new size counts also when nothing was written after it
                pieces.append([cols, rows, bytes(self.written[low - self.begins:high - self.begins])])
        if gone and pieces:
            pieces[0][2] = b''.join(b'\x1b[?' + number + on for number, on in self.modes.items()) + pieces[0][2]
        return end, pieces, gone


class Keeper:
    """The program itself."""

    def __init__(self, console, cols, rows, sign=''):
        self.console, self.memory, self.news, self.over = console, Memory(cols, rows, sign), threading.Condition(), False
        self.unwanted = False   # you ended it
        self.reader = 0, 0.0   # how far the app has read, and until when that counts: an app that was closed must not slow the terminal down

    def listen(self):
        """What the terminal writes, until its end."""
        while some := self.console.read():
            with self.news:
                self.memory.add(some)
                self.news.notify_all()
                if self.far_ahead():
                    self.news.wait_for(lambda: not self.far_ahead(), PATIENCE)
        with self.news:
            self.over = True
            self.news.notify_all()

    def far_ahead(self):
        return time.monotonic() < self.reader[1] and self.memory.end - self.reader[0] > BEHIND

    def end_with_the_program(self):
        self.console.wait()
        self.console.close()

    def read(self, at=0, wait=0, **_):
        with self.news:
            self.reader = at, time.monotonic() + READS_ON
            self.news.notify_all()
            self.news.wait_for(lambda: self.over or self.memory.end != at or self.memory.sizes[-1][0] > at, min(max(0, wait), LONGEST_WAIT))
            end, pieces, gone = self.memory.since(at)
            self.reader = end, time.monotonic() + READS_ON
            return {'at': end, 'pieces': [[cols, rows, base64.b64encode(some).decode()] for cols, rows, some in pieces], 'gone': gone, 'over': self.over and end == self.memory.end, **self.facts()}

    def facts(self, **_):
        cols, rows = self.memory.sizes[-1][1:]
        return {'pid': self.console.pid, 'inside': self.console.inside(), 'whole': self.console.whole, 'title': self.memory.title, 'place': self.memory.place, 'cols': cols, 'rows': rows}

    def type(self, text='', **_):
        self.console.write(text.encode('utf-8', 'replace'))
        return {}

    def size(self, cols, rows, **_):
        with self.news:
            if self.memory.sizes[-1][1:] != (cols, rows):
                self.console.resize(cols, rows)
                self.memory.resized(cols, rows)
        return {}

    def end(self, **_):
        self.unwanted = True
        threading.Thread(target=self.console.close, daemon=True).start()
        return {}

    def answer(self, written):
        """One request; `do` is one of these five and nothing else."""
        asked = json.loads(written)
        works = {'read': self.read, 'facts': self.facts, 'type': self.type, 'size': self.size, 'end': self.end}
        return works[asked.pop('do')](**asked)

    def serve(self, guest):
        try:
            with guest:
                while True:
                    guest.send_bytes(json.dumps(self.answer(guest.recv_bytes(LARGEST))).encode())
        except (EOFError, OSError):   # the app was closed
            pass
        except (ValueError, KeyError, TypeError) as error:
            state.log(f'a terminal was asked for something unknown: {type(error).__name__}')

    def welcome(self, listener):
        while True:
            try:
                guest = listener.accept()
            except (AuthenticationError, EOFError, OSError):   # without the key, or gone again
                time.sleep(0.05)
                continue
            threading.Thread(target=self.serve, args=(guest,), daemon=True).start()


def keep(number):
    from friday.outside import console
    os.chdir(Path.home())   # not in the folder of the assistant, which could not be moved then
    about = json.loads((FOLDER / f'{number}.json').read_text(encoding='utf-8'))
    cols, rows = about['size']
    held = console.Console(about['command'], about['folder'], console.fresh_environment(**about['environment']), cols, rows)
    keeper, door = Keeper(held, cols, rows, about.get('sign', '')), FOLDER / f'{number}.door'
    pipe, key = rf'\\.\pipe\friday-{secrets.token_hex(16)}', secrets.token_bytes(32)
    try:
        with connection.Listener(pipe, 'AF_PIPE', authkey=key) as listener:
            threading.Thread(target=keeper.welcome, args=(listener,), daemon=True).start()
            threading.Thread(target=keeper.end_with_the_program, daemon=True).start()
            state.write_atomic(door, json.dumps({'pipe': pipe, 'key': key.hex(), 'pid': os.getpid(), 'born': window.born(os.getpid())}))
            if not (FOLDER / f'{number}.json').exists():
                held.close()   # it took too long, see `begin`
            keeper.listen()
            time.sleep(1)   # until the app has read the last words
    finally:
        shut = held.shut_from_outside() and not keeper.unwanted
        held.close()
        state.remove(door)
        if not shut:   # it ended by itself. When Windows shuts down it stays, and the app opens the terminal again
            state.remove(FOLDER / f'{number}.json')


# For the app and the listener

def _door(number):
    try:
        found = json.loads(state.patiently((FOLDER / f'{number}.door').read_text, encoding='utf-8'))
        return {'pipe': str(found['pipe']), 'key': bytes.fromhex(found['key']), 'pid': int(found['pid']), 'born': int(found['born'])}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def alive(number):
    """Whether its keeper is still there. Its number alone does not count: after a restart of Windows another program can have it."""
    door = _door(number)
    return bool(door and door['born'] and window.born(door['pid']) == door['born'])


def begin(number, about):
    """Starts one and waits until it can be reached. `about` has the command, the folder, the environment and the size."""
    state.write_atomic(FOLDER / f'{number}.json', json.dumps(about, ensure_ascii=False))
    state.remove(FOLDER / f'{number}.door')
    programs.begin('keeper', number, lasting=True)
    until = time.monotonic() + STARTS
    while not alive(number):
        if time.monotonic() > until:
            state.remove(FOLDER / f'{number}.json')   # when it comes later, it sees that nobody wants it any more
            raise OSError('the terminal did not start')
        time.sleep(0.03)


_open, _lock = {}, threading.Lock()   # the ways in that are open: reading waits, so it has one of its own


class Way:
    def __init__(self, number):
        door = _door(number)
        if not door:
            raise OSError('this terminal is not open')
        self.lock, self.pipe = threading.Lock(), connection.Client(door['pipe'], 'AF_PIPE', authkey=door['key'])

    def ask(self, request, patience):
        with self.lock:
            self.pipe.send_bytes(request)
            if not self.pipe.poll(patience):
                raise OSError('the terminal does not answer')
            return json.loads(self.pipe.recv_bytes())


def ask(number, do, **more):
    """Raises OSError when the terminal is gone or does not answer."""
    if not NUMBER.fullmatch(str(number)):
        raise OSError('there is no such terminal')
    place = number, bool(more.get('wait'))
    for again in itertools.count():
        with _lock:
            fresh = place not in _open
            try:
                way = _open[place] = _open.get(place) or Way(number)
            except (EOFError, AuthenticationError) as error:
                raise OSError(f'the terminal could not be reached: {type(error).__name__}') from None
        try:
            return way.ask(json.dumps({'do': do, **more}).encode(), ANSWERS + more.get('wait', 0))
        except (EOFError, OSError, ValueError) as error:
            leave(number)
            if fresh or again or do == 'type':   # typed twice would be worse than not typed
                raise OSError(f'the terminal is gone: {type(error).__name__}') from None


def leave(number):
    """Closes the ways to it. The terminal goes on."""
    with _lock:
        for place in [place for place in _open if place[0] == number]:
            _open.pop(place).pipe.close()


def main():
    number, *how = sys.argv[1:]
    if not NUMBER.fullmatch(number):
        return
    if how != ['stay']:   # started once more, so that Windows no longer counts it as a part of the app: Claude Code in here would otherwise seem to run in the app's own window, see window.hosts_claude
        programs.begin('keeper', number, 'stay', lasting=True)
        return
    try:
        keep(number)
    except Exception as error:
        state.log(f'a terminal could not go on: {type(error).__name__}')
        raise


if __name__ == '__main__':
    main()
