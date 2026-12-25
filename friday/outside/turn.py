"""Have you finished, or are you only thinking? Judged from how the sentence sounds (Smart Turn v3, on this computer)."""
import numpy as np

from friday.outside.wake import _model
from friday.rules.sound import RATE

SECONDS, FRAME, HOP, BANDS = 8, 400, 160, 80
# Measured on 120 Telugu sentences: at SURE half of the endings are noticed and one pause in seven is mistaken for one.
# So a high score only shortens the silence that is needed; it never ends a message by itself.
SURE, LIKELY = 0.95, 0.5
WAIT_WHEN_SURE, WAIT_WHEN_LIKELY = 0.8, 1.5   # when this cuts you off, tuning.py makes it longer for you


def _mel_filters():
    """The filters Whisper uses (Slaney scale)."""
    frequencies = np.linspace(0, RATE / 2, FRAME // 2 + 1)
    top = 15 + 27 * np.log(RATE / 2 / 1000) / np.log(6.4)
    mel = np.linspace(0, top, BANDS + 2)
    points = np.where(mel < 15, 200 * mel / 3, 1000 * np.exp((mel - 15) * np.log(6.4) / 27))
    widths, ramps = np.diff(points), points[:, None] - frequencies
    triangles = np.maximum(0, np.minimum(-ramps[:-2] / widths[:-1, None], ramps[2:] / widths[1:, None]))
    return triangles * (2 / (points[2:] - points[:-2]))[:, None]


class Turn:
    def __init__(self):
        self.model, self.filters, self.window = _model('turn.onnx', 2), _mel_filters(), np.hanning(FRAME + 1)[:-1]

    def finished(self, audio):
        """How likely it is, from 0 to 1, that the speaker is done."""
        size = SECONDS * RATE
        audio = np.concatenate([np.zeros(size, dtype=np.float32), audio])[-size:]
        audio = np.pad((audio - audio.mean()) / np.sqrt(audio.var() + 1e-7), FRAME // 2, mode='reflect')
        frames = np.lib.stride_tricks.sliding_window_view(audio, FRAME)[::HOP][:-1]
        power = np.abs(np.fft.rfft(frames * self.window, axis=1)) ** 2
        mel = np.log10(np.maximum(self.filters @ power.T, 1e-10))
        mel = (np.maximum(mel, mel.max() - 8) + 4) / 4
        return float(self.model(mel[None].astype(np.float32)))

    def silence_needed(self, audio, longest):
        score = self.finished(audio)
        wait = WAIT_WHEN_SURE if score >= SURE else WAIT_WHEN_LIKELY if score >= LIKELY else longest
        return min(wait, longest)
