"""The way from Claude Code to the browser of the app: a pipe of this computer. Whoever comes has to know the key, which lies in your data folder; without it nothing is answered. The app is at one end, web_tools.py at the other."""
import json
import os
import secrets
import threading
import time
from multiprocessing import AuthenticationError, connection

from friday.outside import state, window

DOOR = state.HOME / 'browser.door'   # how to reach the app, only while its window is open
LARGEST = 200_000    # bytes of one request
PATIENCE = 330       # seconds: you may be asked whether a website is allowed


class Door:
    """The end in the app. `answer(request)` gives back a dictionary."""

    def __init__(self, answer):
        self.answer, self.listener = answer, None

    def open(self):
        if self.listener:
            return
        pipe, key = rf'\\.\pipe\friday-{secrets.token_hex(16)}', secrets.token_bytes(32)
        self.listener = connection.Listener(pipe, 'AF_PIPE', authkey=key)
        threading.Thread(target=self._welcome, args=(self.listener,), daemon=True).start()
        state.write_atomic(DOOR, json.dumps({'pipe': pipe, 'key': key.hex(), 'pid': os.getpid(), 'born': window.born(os.getpid())}))

    def close(self):
        listener, self.listener = self.listener, None
        if listener:
            state.remove(DOOR)
            listener.close()

    def _welcome(self, listener):
        while self.listener is listener:
            try:
                guest = listener.accept()
            except (AuthenticationError, EOFError, OSError):   # without the key, gone again, or closed
                time.sleep(0.05)
                continue
            threading.Thread(target=self._serve, args=(guest,), daemon=True).start()

    def _serve(self, guest):
        try:
            with guest:
                asked = json.loads(guest.recv_bytes(LARGEST))
                guest.send_bytes(json.dumps(self.answer(asked)).encode())
        except (EOFError, OSError):   # Claude Code was ended
            pass
        except (ValueError, KeyError, TypeError) as error:
            state.log(f'the browser was asked for something unknown: {type(error).__name__}')


def ask(**request):
    """The end of Claude Code. Raises OSError when the app is closed."""
    try:
        door = json.loads(state.patiently(DOOR.read_text, encoding='utf-8'))
        if not door['born'] or window.born(int(door['pid'])) != door['born']:
            raise OSError('the app is closed')
        with connection.Client(str(door['pipe']), 'AF_PIPE', authkey=bytes.fromhex(door['key'])) as way:
            way.send_bytes(json.dumps(request).encode())
            if not way.poll(PATIENCE):
                raise OSError('the app does not answer')
            return json.loads(way.recv_bytes())
    except (EOFError, AuthenticationError, ValueError, KeyError, TypeError) as error:
        raise OSError(f'the app could not be reached: {type(error).__name__}') from None
