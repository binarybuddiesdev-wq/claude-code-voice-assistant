"""What the assistant is doing at this moment, in a small piece of shared memory for the window. Nothing of it is written to disk, and of
your voice there is only the loudness, never the sound."""
import mmap
import os
import struct
import time

import numpy as np

MOODS = ('waiting', 'listening', 'thinking', 'speaking', 'asking', 'paused')
BANDS, LOWEST, HIGHEST = 48, 180, 7600
LAYOUT = struct.Struct(f'<d2B{BANDS}B')
FRESH = 1.5   # seconds without news mean that the assistant is off
NAME = 'Local\\friday-voice-' + (os.environ.get('FRIDAY_HOME') or 'now').replace('\\', '/').replace(':', '')


def _memory():
    return mmap.mmap(-1, LAYOUT.size, tagname=NAME)


def loudness(audio):
    return min(1.0, float(np.sqrt(np.mean(audio ** 2))) * 9) if len(audio) else 0.0


def bands(audio, rate):
    """How strong each pitch is, 0 to 1, from low to high."""
    size = len(audio)
    strength = 20 * np.log10(np.abs(np.fft.rfft(audio * np.hanning(size))) * 2 / size + 1e-7)
    edges = (np.linspace(LOWEST, HIGHEST, BANDS + 1) * size / rate).astype(int)
    return [float(np.clip((strength[low:max(high, low + 1)].max(initial=-120) + 85) / 65, 0, 1) ** 1.6) for low, high in zip(edges, edges[1:], strict=False)]


class Writer:
    def __init__(self):
        self.memory, self.mood, self.ended = _memory(), 'waiting', False

    def end(self):
        """The assistant stops: the window knows it at once."""
        self.ended = True
        self.memory[:] = bytes(LAYOUT.size)

    def show(self, mood=None, level=0.0, pitches=None):
        if self.ended:
            return
        self.mood = mood or self.mood
        values = [int(value * 255) for value in (level, *(pitches or [0.0] * BANDS))]
        self.memory[:] = LAYOUT.pack(time.time(), MOODS.index(self.mood), *values)


class Reader:
    def __init__(self):
        self.memory = _memory()

    def now(self):
        """(mood, loudness, pitches); the mood is 'off' when the assistant is not running."""
        at, mood, level, *pitches = LAYOUT.unpack(self.memory[:])
        if not 0 <= time.time() - at < FRESH or mood >= len(MOODS):
            return 'off', 0, []
        return MOODS[mood], level, pitches if any(pitches) else []
