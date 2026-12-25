"""The microphone. It is open only as long as the `with` around it goes on."""
import queue

import numpy as np
import sounddevice

from friday.rules.sound import BLOCK, RATE

TROUBLES = sounddevice.PortAudioError, queue.Empty   # what it raises when it is gone or gives nothing


def microphone(blocks):
    """Puts the sound into this queue, a tenth of a second at a time."""
    def on_audio(data, _frames, _time, _status):
        blocks.put(np.frombuffer(data, dtype=np.float32).copy())

    return sounddevice.RawInputStream(samplerate=RATE, channels=1, dtype='float32', blocksize=BLOCK, callback=on_audio)


def look_again():
    """Windows' list of microphones is read once; without this a newly plugged-in one is never found."""
    sounddevice._terminate()
    sounddevice._initialize()
