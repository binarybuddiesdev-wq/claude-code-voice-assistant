"""What is special about the way you talk just now, and what follows from many messages of yours."""
import math

import numpy as np


KEEP, ENOUGH = 40, 8          # messages remembered; how many it takes before anything is concluded from them
MOST_SLACK, MORE_SLACK, LESS_SLACK = 2.0, 1.25, 0.98   # after a message was sent too early, and after each one that was not
ROOM, HIGHEST_BAR, LOWEST_BAR = 0.05, 0.42, 0.10
FRAME, HOP = 400, 160         # 25 and 10 milliseconds
PITCHES = 70, 400
LEAST = {'speed': 0.22, 'loudness': 5.0, 'pitch': 2.5}   # share, decibels, semitones: smaller changes are nothing special
WORDS = {'speed': ('faster', 'slower'), 'loudness': ('louder', 'softer'), 'pitch': ('in a higher voice', 'in a lower voice')}


def is_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _pitch(frame, rate):
    frame = frame - frame.mean()
    spectrum = np.fft.rfft(frame, 2 * len(frame))
    same = np.fft.irfft(np.abs(spectrum) ** 2)[:len(frame)]
    low, high = rate // PITCHES[1], rate // PITCHES[0]
    place = low + int(np.argmax(same[low:high]))
    return rate / place if same[0] > 0 and same[place] > 0.45 * same[0] else None


def measure(audio, rate=16000):
    """Speed (syllables in a second), loudness (decibels) and pitch (semitones), or None when there is too little speech."""
    audio = np.asarray(audio, dtype=np.float32)[-30 * rate:]
    if len(audio) < rate:
        return None
    frames = np.lib.stride_tricks.sliding_window_view(audio, FRAME)[::HOP]
    level = 10 * np.log10(np.mean(frames ** 2, axis=1) + 1e-10)
    talking = level > max(np.percentile(level, 95) - 25, np.percentile(level, 5) + 6)
    if talking.sum() * HOP < 2 * rate:
        return None
    smooth = np.convolve(level, np.hanning(9) / np.hanning(9).sum(), 'same')
    peaks, last, valley = 0, -100, smooth[0]
    for i in range(1, len(smooth) - 1):
        valley = min(valley, smooth[i])
        if talking[i] and smooth[i - 1] < smooth[i] >= smooth[i + 1] and smooth[i] - valley > 2 and i - last > 8:
            peaks, last, valley = peaks + 1, i, smooth[i]
    long = np.lib.stride_tricks.sliding_window_view(audio, 640)[::HOP * 4]
    pitches = [found for frame, on in zip(long, talking[::4], strict=False) if on and (found := _pitch(frame, rate))]
    if not peaks or len(pitches) < 10:
        return None
    return {'speed': round(peaks / (talking.sum() * HOP / rate), 2), 'loudness': round(float(np.median(level[talking])), 1),
            'pitch': round(float(12 * np.log2(np.median(pitches) / 100)), 1)}


def compared(now, before):
    """What is clearly different from your usual way, as words."""
    if len(before) < ENOUGH:
        return []
    found = []
    for part, least in LEAST.items():
        usual = np.array([one[part] for one in before])
        middle = float(np.median(usual))
        spread = 1.48 * float(np.median(np.abs(usual - middle)))
        change, needed = float(now[part] - middle), max(2.5 * spread, least * middle if part == 'speed' else least)
        if abs(change) > needed:
            found.append(WORDS[part][int(change < 0)])
    return found
