"""The lively English voice: Supertonic 3, on this computer. It can laugh and sigh, and is quick enough for a small laptop."""
import queue
import re
import threading
import time
from contextlib import suppress

import numpy as np

from friday.outside.fetch import fetch
from friday.outside.state import HOME

FOLDER = HOME / 'lively-voice'
NAME = 'sherpa-onnx-supertonic-3-tts-int8-2026-05-11'
SOURCE = f'https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/{NAME}.tar.bz2'
FINGERPRINT = '82fa96f91c4ef8abaae3a14a3f4153facf88bed821d1f7331cec2700f432c427'   # as published by the makers
FILES = ('duration_predictor.int8.onnx', 'text_encoder.int8.onnx', 'vector_estimator.int8.onnx', 'vocoder.int8.onnx', 'tts.json', 'unicode_indexer.bin', 'voice.bin', 'LICENSE')
MARK = 'lively-'         # a voice of this kind: the mark and its number in the model
WOMAN, MAN = 'lively-3', 'lively-5'   # the two with the most melody: 4.3 and 4.5 semitones, the others 2.3 to 4.4
# Steps of the model for each piece: more sound better and take longer. Measured with 1 thread on 2 processor threads of an i7-13620H: 0.34 seconds for each second of speech with 8, 0.23 with 5.
BEST, LEAST = 8, 4
TOO_SLOW, QUICK = 0.6, 0.25   # seconds for each second of speech, from which it takes fewer steps, or more again
THREADS = 2
SHORT, LONG = 12, 70      # letters
_loaded, _busy, _steps = [], threading.Lock(), [BEST]


def is_one(voice):
    return voice.startswith(MARK)


def ready():
    return all((FOLDER / name).exists() for name in FILES)


def download(report):
    """About 123 MB, once."""
    fetch(SOURCE, FINGERPRINT, FOLDER, {name: FOLDER / name for name in FILES}, report)


def _engine():
    if not _loaded:
        import sherpa_onnx as sherpa
        place = {name.split('.')[0]: str(FOLDER / name) for name in FILES}
        model = sherpa.OfflineTtsSupertonicModelConfig(duration_predictor=place['duration_predictor'], text_encoder=place['text_encoder'], vector_estimator=place['vector_estimator'],
                                                       vocoder=place['vocoder'], tts_json=place['tts'], unicode_indexer=place['unicode_indexer'], voice_style=place['voice'])
        _loaded.append(sherpa.OfflineTts(sherpa.OfflineTtsConfig(model=sherpa.OfflineTtsModelConfig(supertonic=model, num_threads=THREADS))))
    return _loaded[0]


def sentences(text):
    """Spoken one after the other, so that the first is heard soon. A very short one belongs to the next."""
    found = []
    for part in re.findall(rf'(?:(?![.!?…]+\s).){{{LONG},}}?[,;:—–](?=\s)|.+?(?:[.!?…]+(?=\s|$)|$)', ' '.join(text.split())):   # not in "3.5" or "Node.js"; a long one also where a speaker takes a breath
        if found and len(found[-1].strip()) < SHORT:
            found[-1] += part
        else:
            found.append(part)
    return [part.strip() for part in found if re.search(r'\w', part)]


def _at_rate(audio, before, after):
    """The same sound with another number of samples a second, without the highest tones that would not fit."""
    if before == after or not len(audio):
        return audio
    length = round(len(audio) * after / before)
    return (np.fft.irfft(np.fft.rfft(audio)[:length // 2 + 1], length) * (length / len(audio))).astype(np.float32)


def warm_up():
    """Into memory, about 260 MB and a second or two, before the first answer needs it."""
    with _busy:
        _engine()


def speak(text, voice, speed, how, rate):
    """Yields the sentences. `speed` in per cent, `how` from feeling.py."""
    return _ahead(_made(text, voice, speed, how, rate))


def _ahead(pieces):
    """The same pieces, but the next one is made while you hear one."""
    ready, stop = queue.Queue(2), threading.Event()

    def hand_over(piece):
        while not stop.is_set():
            with suppress(queue.Full):
                return ready.put(piece, timeout=0.1)

    def work():
        try:
            for piece in pieces:
                hand_over(piece)
                if stop.is_set():
                    return
            hand_over(None)
        except Exception as error:
            hand_over(error)

    threading.Thread(target=work, daemon=True).start()
    try:
        while (piece := ready.get()) is not None:
            if isinstance(piece, Exception):
                raise piece
            yield piece
    finally:   # also when you interrupt it
        stop.set()


def _made(text, voice, speed, how, rate):
    import sherpa_onnx as sherpa
    for number, sentence in enumerate(sentences(text)):
        with _busy:   # one at a time: the page may want an example while it speaks
            engine, began = _engine(), time.monotonic()
            way = sherpa.GenerationConfig()
            way.sid, way.speed, way.num_steps, way.extra = int(voice.removeprefix(MARK)), max(0.6, min(1.6, 1 + (speed + how[1]) / 100)), _steps[0], {'lang': 'en'}
            made = engine.generate(f'{how[3]} {sentence}' if how[3] and not number else sentence, way)
            audio, took = np.array(made.samples, dtype=np.float32), time.monotonic() - began
        if not len(audio):
            raise ValueError('the lively voice made no sound')
        share = took * made.sample_rate / len(audio)
        _steps[0] = max(LEAST, _steps[0] - 2) if share > TOO_SLOW else min(BEST, _steps[0] + 1) if share < QUICK else _steps[0]
        yield _at_rate(audio, made.sample_rate, rate)
