"""Private mode: speech becomes text on this computer, and only the parts spoken by a known voice are used."""
import tarfile
import urllib.request

import numpy as np
import sherpa_onnx

from friday.speaker import Anyone
from friday.state import HOME
from friday.wake import RATE

FOLDER = HOME / 'speech-to-text'
NAME = 'sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-v2-int8-2026-02-05'
SOURCE = f'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{NAME}.tar.bz2'
MODEL, TOKENS = FOLDER / 'model.int8.onnx', FOLDER / 'tokens.txt'
# Measured on 17 talks between two people: 97% of the known person's speech is kept, 2% of the other one's.
PART, HOP, KNOWN = RATE, RATE // 4, 0.46


def ready():
    return MODEL.exists() and TOKENS.exists()


def download(report=print):
    """About 290 MB, once. Continues where it stopped."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    archive, size = FOLDER / 'download.tar.bz2', None
    for _ in range(20):
        done = archive.stat().st_size if archive.exists() else 0
        if size and done >= size:
            break
        request = urllib.request.Request(SOURCE, headers={'Range': f'bytes={done}-'})
        try:
            with urllib.request.urlopen(request, timeout=30) as answer, archive.open('ab') as file:
                size = done + int(answer.headers['Content-Length'])
                while chunk := answer.read(1 << 20):
                    file.write(chunk)
        except OSError as error:
            if getattr(error, 'code', None) == 416:  # nothing left to download
                break
            report(f'  connection problem, continuing: {error}')
    with tarfile.open(archive, 'r|bz2') as packed:  # one pass: unpacking is slow
        for member in packed:
            target = {'model.int8.onnx': MODEL, 'tokens.txt': TOKENS}.get(member.name.rsplit('/', 1)[-1])
            if target:
                with packed.extractfile(member) as source, target.with_suffix('.part').open('wb') as file:
                    while chunk := source.read(1 << 20):
                        file.write(chunk)
                target.with_suffix('.part').replace(target)
    archive.unlink()


def only_known(audio, owner):
    """The audio with everybody else cut out."""
    if isinstance(owner, Anyone) or len(audio) < 2 * PART:
        return audio
    total, weight = np.zeros(len(audio), dtype=np.float32), np.full(len(audio), 1e-6, dtype=np.float32)
    importance = np.bartlett(PART).astype(np.float32) + 0.01  # the middle of a part says most about that moment
    for start in range(0, len(audio) - PART + 1, HOP):
        part = audio[start:start + PART]
        if np.sqrt(np.mean(part ** 2)) > 0.002:
            total[start:start + PART] += owner.compare(part)[0] * importance
            weight[start:start + PART] += importance
    return audio[total / weight >= KNOWN]


class Transcriber:
    def __init__(self):
        self.model = sherpa_onnx.OfflineRecognizer.from_omnilingual_asr_ctc(model=str(MODEL), tokens=str(TOKENS), num_threads=6)

    def text(self, audio):
        words = []
        for start in range(0, len(audio), 30 * RATE):  # long recordings need a lot of memory in one go
            piece = audio[start:start + 30 * RATE]
            if len(piece) < RATE // 4:
                continue
            stream = self.model.create_stream()
            stream.accept_waveform(RATE, piece)
            self.model.decode_stream(stream)
            words.append(stream.result.text.strip())
        return ' '.join(filter(None, words))
