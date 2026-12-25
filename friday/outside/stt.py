"""Private mode: speech becomes text on this computer, and only the parts spoken by a known voice are used."""
import os
import re
import unicodedata

import numpy as np
import onnxruntime

from friday.outside.fetch import fetch
from friday.outside.state import HOME
from friday.rules.sound import RATE
from friday.rules.voices import Anyone

FOLDER = HOME / 'speech-to-text'
NAME = 'sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-v2-int8-2026-02-05'
SOURCE = f'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{NAME}.tar.bz2'
FINGERPRINT = '951b32409aade32bd525310bb39e9666773ba3fc611a39e817f620936d76c631'   # as published by the makers
MODEL, TOKENS = FOLDER / 'model.int8.onnx', FOLDER / 'tokens.txt'
# Measured on 17 talks between two people: 97% of the known person's speech is kept, 2% of the other one's.
PART, HOP, KNOWN = RATE, RATE // 4, 0.46


# "Turn off", "switch off", "go to sleep" and "ఆఫ్ అయిపో" by their consonants: this model writes a word or two by its sound, such as "ternof", "tnof", "swich of" or "af aipo".
ENDINGS = (('off', re.compile(r'[tdj]+r?nf|sv(t?ch?|tch)f|af+a?[pb]a?l?a?')), ('sleep', re.compile(r'gtslp?')))


def by_sound(text):
    """Letters of any script as Latin consonants. Vowels count only at the beginning, and in what follows an f."""
    sound = ''
    for letter in unicodedata.normalize('NFC', str(text).lower()):
        name = unicodedata.name(letter, '')
        if letter.isascii() or not name:
            sound += letter if letter.isalpha() else ''
        elif 'VOWEL SIGN' in name:
            sound += 'a'
        elif 'LETTER' in name:
            spoken = name.split()[-1].lower()
            sound += 'a' if spoken[0] in 'aeiou' else spoken.rstrip('aeiou')
        elif 'ANUSVARA' in name:
            sound += 'n'
    sound = re.sub(r'(.)\1+', r'\1', re.sub('[aeiouy]+', 'a', sound.replace('ph', 'f').replace('w', 'v')))
    return sound if re.match('af', sound) else sound[:1] + sound[1:].replace('a', '')


def ending_in(text):
    """'off', 'sleep' or None, for a word or two that this model wrote."""
    sound = by_sound(text)
    return next((command for command, way in ENDINGS if way.fullmatch(sound)), None)


def ready():
    return MODEL.exists() and TOKENS.exists()


def download(report):
    """About 290 MB, once. Continues where it stopped."""
    fetch(SOURCE, FINGERPRINT, FOLDER, {'model.int8.onnx': MODEL, 'tokens.txt': TOKENS}, report)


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


class Letters:
    """Keeps the text in one script. The model knows 1,600 languages and by itself mixes, say, Tamil and Kannada letters into a
    Telugu sentence. The Indian scripts have the same order in Unicode, so a letter of another one counts for its counterpart.
    Measured on 112 Telugu sentences: 9% wrong letters instead of 43%."""
    SCRIPTS = {'hindi': 0x900, 'tamil': 0xB80, 'telugu': 0xC00, 'kannada': 0xC80}
    TAMIL = 0xB80    # has one letter where the others have four, so it says too little about them
    BLANK, SPECIAL = 0, 4

    def __init__(self, tokens, language):
        start = self.SCRIPTS[language]
        self.tokens, places = tokens, {token: place for place, token in enumerate(tokens)}
        self.allowed, same = np.zeros(len(tokens), dtype=bool), []
        for place, token in enumerate(tokens):
            code = ord(token) if len(token) == 1 else 0
            block = code & ~0x7F
            self.allowed[place] = place == self.BLANK or block == start or token in " .,?!'-" or token.isascii() and token.isalpha()
            twin = places.get(chr(start + (code & 0x7F)))
            if 0x900 <= code < 0xD80 and block != start and twin is not None and (block != self.TAMIL):
                same.append((place, twin))
        self.others, self.twins = np.array(same or np.zeros((0, 2), dtype=int)).T

    def text(self, scores):
        likely = np.exp(scores - scores.max(axis=1, keepdims=True))
        likely /= likely.sum(axis=1, keepdims=True)
        np.add.at(likely.T, self.twins, likely.T[self.others].copy())
        best = np.where(self.allowed, likely, -1).argmax(axis=1)
        best = best[np.append(True, best[1:] != best[:-1])]
        return ''.join(self.tokens[place] for place in best if place >= self.SPECIAL).strip()


class Transcriber:
    def __init__(self, language):
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = min(6, os.cpu_count() or 6)   # more than the computer has only get in each other's way
        self.model = onnxruntime.InferenceSession(str(MODEL), options, providers=['CPUExecutionProvider'])
        lines = TOKENS.read_text(encoding='utf-8').split('\n')
        self.letters = Letters([line.rsplit(' ', 1)[0] for line in lines if line], language)

    def text(self, audio):
        words = []
        for start in range(0, len(audio), 30 * RATE):  # long recordings need a lot of memory in one go
            piece = audio[start:start + 30 * RATE]
            if len(piece) < RATE // 4:
                continue
            piece = (piece - piece.mean()) / np.sqrt(piece.var() + 1e-5)
            words.append(self.letters.text(self.model.run(None, {'x': piece[None].astype(np.float32)})[0][0]))
        # A message that starts with ! or / would be a command for Claude Code instead of a message.
        return ' '.join(filter(None, words)).lstrip(" .,?!'-/")
