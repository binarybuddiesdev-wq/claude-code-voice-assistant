"""The backup voice for when the online one cannot be reached. Plainer, but it needs no internet."""
import numpy as np

from friday.outside.wake import MODELS

FOLDER = MODELS / 'offline'
_loaded = {}


def can_speak(language):
    return (FOLDER / f'{language}.onnx').exists()


def speak(text, language, rate):
    """The speech at `rate` samples a second, or None when there is no backup voice for the language."""
    model = FOLDER / f'{language}.onnx'
    if not model.exists():
        return None
    if language not in _loaded:
        from piper_tts import PiperVoice
        _loaded.clear()  # one voice in memory is enough
        _loaded[language] = PiperVoice.load(str(model), str(model) + '.json')
    chunks = list(_loaded[language].synthesize(text))
    if not chunks:
        return None
    audio = np.concatenate([chunk.audio_float_array for chunk in chunks]).astype(np.float32)
    wanted = np.arange(0, len(audio), chunks[0].sample_rate / rate)
    return np.interp(wanted, np.arange(len(audio)), audio).astype(np.float32)
