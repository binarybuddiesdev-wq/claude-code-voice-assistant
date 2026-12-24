"""Spoken replies: text to speech, playback that can be interrupted, and the short signal tones."""
import asyncio
import hashlib
import queue
import re
import threading
import time
import winsound
from concurrent.futures import ThreadPoolExecutor, as_completed

import edge_tts
import miniaudio
import numpy as np
import sounddevice

from friday import live, offline, sarvam, state
from friday.languages import FIXED, LANGUAGES, rate_for

SPEECH_RATE = 24000
HEAD_START = SPEECH_RATE * 6 // 10   # audio in hand before playing starts, so a short network pause is not heard
HELD_BACK = SPEECH_RATE * 3 // 10    # kept until more arrives, so the silence at the very end can be cut off
QUIET = 0.01
PIECE, OPENING, SHORTEST_PIECE = 45, 24, 14   # letters; a short opening is ready sooner
PAUSE, SHORT_PAUSE = SPEECH_RATE // 4, SPEECH_RATE // 9
PIECE_SECONDS, OPENING_SECONDS, HOLD_SECONDS = 9, 4.5, 3.5
ANSWER_SECONDS = 5   # the service sometimes accepts a request and then stays silent


def _download(text, attempts, received):
    """Tries each (voice, rate) in turn until one starts to speak."""
    async def collect(voice, rate):
        started = False
        stream = edge_tts.Communicate(text, voice, rate=rate).stream()
        try:
            while chunk := await asyncio.wait_for(anext(stream, None), ANSWER_SECONDS):
                if chunk['type'] == 'audio':
                    started = True
                    received.put(chunk['data'])
        except Exception as error:
            return started, error
        return started, None

    for voice, rate in attempts:
        started, error = asyncio.run(collect(voice, rate))
        if started or not error:  # after the first sound a second try would repeat words
            break
    received.put(error)


def _decode(encoded):
    decoded = miniaudio.decode(encoded, output_format=miniaudio.SampleFormat.FLOAT32, nchannels=1,
                               sample_rate=SPEECH_RATE)
    return np.array(decoded.samples, dtype=np.float32)


def _online(text, attempts):
    received = queue.Queue()
    threading.Thread(target=_download, args=(text, attempts, received), daemon=True).start()
    encoded, position, needed, more = b'', 0, HEAD_START, True
    while more:
        chunk = received.get(timeout=35)
        if isinstance(chunk, Exception):
            raise chunk
        more = chunk is not None
        encoded += chunk or b''
        if more and (len(encoded) < 2000 or received.qsize()):
            continue
        audio = _decode(encoded)
        loud = np.flatnonzero(np.abs(audio) > QUIET)
        if not len(loud):
            continue
        position = position or max(0, loud[0] - SPEECH_RATE // 50)
        end = len(audio) - HELD_BACK if more else loud[-1] + SPEECH_RATE // 50
        if end - position >= needed or not more:
            yield audio[position:end]
            position, needed = max(position, end), 1


def _is_slow(voice):
    """These voices speak every language, but need seconds for a sentence and often fail on a long one."""
    return 'Multilingual' in voice


def split(text):
    """Pieces of a few words, cut where a speaker would pause."""
    pieces = []
    for part in re.findall(r'[^,.!?।…]+[,.!?।…]*|[,.!?।…]+', text):
        while len(part) > (longest := PIECE if pieces else OPENING) * 3 // 2 and ' ' in part.strip()[:longest]:
            cut = part.rindex(' ', 0, longest)
            pieces.append(part[:cut])
            part = part[cut:]
        if pieces and (len(part.strip()) < SHORTEST_PIECE or len(pieces[-1].strip()) < SHORTEST_PIECE // 2):
            pieces[-1] += part
        else:
            pieces.append(part)
    return [piece.strip() for piece in pieces if piece.strip()]


def _in_pieces(text, attempts):
    """Asks for all pieces at once and yields them in order, so the later ones are ready when the first has been said."""
    pieces, (chosen, *backup) = split(text), attempts

    def fetch(piece, ways):
        return np.concatenate(list(_online(piece, ways)))

    workers = ThreadPoolExecutor(10)
    try:
        started = time.monotonic()
        # The speed varies a lot, so the first two pieces are asked for twice and the quicker answer wins.
        opening, *waiting = [[workers.submit(fetch, piece, [chosen]) for _ in range(2 if number < 2 else 1)]
                             for number, piece in enumerate(pieces)]
        spare = workers.submit(fetch, text, backup) if backup else None
        first = _first_good(opening, OPENING_SECONDS if spare else PIECE_SECONDS)
        if first is None:  # change the voice for the whole reply, not in the middle of it
            if spare is None:
                raise TimeoutError('the voice did not answer')
            yield spare.result(PIECE_SECONDS)
            return
        if waiting:  # a start that is a little later sounds better than a gap after the first words
            _first_good(waiting[0], max(0.01, HOLD_SECONDS - (time.monotonic() - started)))
        for number, piece in enumerate(pieces):
            audio = _first_good(waiting[number - 1], PIECE_SECONDS) if number else first
            if audio is None:
                audio = fetch(piece, [chosen, *backup])
            pause = 0 if number == len(pieces) - 1 else PAUSE if piece[-1] in '.!?।…' else SHORT_PAUSE if piece[-1] == ',' else 0
            yield np.concatenate([audio, np.zeros(pause, dtype=np.float32)])
    finally:
        workers.shutdown(wait=False, cancel_futures=True)


def _first_good(tries, seconds):
    try:
        for one in as_completed(tries, seconds):
            if not one.exception():
                return one.result()
    except TimeoutError:
        pass
    return None


def synthesize(text, config):
    """Yields the speech piece by piece while the rest is still being downloaded."""
    language, voice = config['language'], config['voice']
    if config['local_voice']:
        spoken = offline.speak(text, language, SPEECH_RATE)
        if spoken is None:
            raise ValueError(f'there is no voice on this computer for {language}')
        yield spoken
        return
    if sarvam.is_one(voice):
        try:
            yield sarvam.speak(text, voice, config['speed'], SPEECH_RATE)
            return
        except Exception as error:  # the message can hold details of the account, so only its kind is written down
            state.log(f'the Sarvam voice did not answer ({type(error).__name__} {getattr(error, "code", "")}); used the free one')
            voice = LANGUAGES[language]['backup']
    voices = dict.fromkeys([voice, LANGUAGES[language]['backup']])  # each once, the chosen one first
    attempts = [(each, rate_for(each, language, config['speed'])) for each in voices]
    if len(attempts) == 1:
        attempts *= 2  # a request sometimes gets no answer; the second one usually does
    started = False
    try:
        for piece in _in_pieces(text, attempts) if _is_slow(voice) else _online(text, attempts):
            started = True
            yield piece
    except Exception as error:
        spoken = None if started else offline.speak(text, language, SPEECH_RATE)
        if spoken is None:
            raise
        state.log(f'the online voice did not answer ({type(error).__name__}); used the one on this computer')
        yield spoken


def _phrase_file(text, config):
    key = '|'.join([text, config['voice'], str(config['speed'])])
    return state.HOME / 'phrases' / f'{hashlib.sha1(key.encode(), usedforsecurity=False).hexdigest()}.npy'


def _chosen_voice(text, config):
    """The voice you chose and no other, for sentences that are kept."""
    attempts = [(config['voice'], rate_for(config['voice'], config['language'], config['speed']))]
    return np.concatenate(list(_in_pieces(text, attempts) if _is_slow(config['voice']) else _online(text, attempts * 2)))


def phrase(text, config):
    """A fixed sentence, kept after the first time so that it plays at once and without internet."""
    file = _phrase_file(text, config)
    if file.exists():
        file.touch()
        return np.load(file)
    if config['local_voice']:
        return np.concatenate(list(synthesize(text, config)))
    try:
        if sarvam.is_one(config['voice']):
            audio = sarvam.speak(text, config['voice'], config['speed'], SPEECH_RATE)
        else:
            audio = _chosen_voice(text, config)
    except Exception:  # not kept, so the real voice gets another chance next time
        return np.concatenate(list(synthesize(text, config)))
    file.parent.mkdir(parents=True, exist_ok=True)
    temporary = file.with_suffix(f'.{threading.get_ident()}.tmp')
    with temporary.open('wb') as out:
        np.save(out, audio)
    temporary.replace(file)
    return audio


def example(language, name):
    """How a voice sounds, as an mp3, or nothing. Fetched when somebody first wants to hear it and then kept on this computer: the project itself has no recordings of voices that belong to others."""
    file, voice = state.HOME / 'examples' / f'{language}-{name}.mp3', LANGUAGES[language]['voices'][name]
    if file.exists():
        return file.read_bytes()
    if sarvam.is_one(voice) or state.load_config()['local_voice']:   # one costs money, the other lets nothing go online
        return b''
    received, entry = queue.Queue(), LANGUAGES[language]
    _download(f'{entry["go_ahead"]} {entry["task_done"]}', [(voice, rate_for(voice, language))] * 2, received)
    *parts, error = [received.get() for _ in range(received.qsize())]
    if error or not parts:
        state.log(f'could not get an example of a voice: {type(error).__name__}')
        return b''
    file.parent.mkdir(parents=True, exist_ok=True)
    part = file.with_suffix(f'.{threading.get_ident()}.tmp')
    part.write_bytes(b''.join(parts))
    state.patiently(part.replace, file)
    return b''.join(parts)


def prepare_phrases(config):
    """Downloads the fixed sentences of the current voice in the background and forgets those not used for a month."""
    entry = LANGUAGES[config['language']]
    if config['local_voice']:
        return
    for text in [*entry['on_it'], *entry['still_working'], *(entry[name] for name in FIXED)]:
        try:
            phrase(text, config)
        except Exception as error:
            state.log(f'could not prepare a phrase: {type(error).__name__}')
            return
    for file in (state.HOME / 'phrases').glob('*.npy'):
        if time.time() - file.stat().st_mtime > 30 * 86400:
            file.unlink(missing_ok=True)


PART = SPEECH_RATE // 20


def play(pieces, stopped, watch=None):
    """`watch` is told the loudness and the pitches while they sound."""
    with sounddevice.OutputStream(samplerate=SPEECH_RATE, channels=1, dtype='float32', latency='low') as output:
        for audio in pieces:
            for start in range(0, len(audio), PART):
                if stopped.is_set():
                    output.abort()
                    return False
                state.mark_speaking()
                part = audio[start:start + PART]
                if watch and len(part) == PART:
                    watch(live.loudness(part), live.bands(part, SPEECH_RATE))
                output.write(part.reshape(-1, 1))
        state.mark_speaking()
    return True


def tone(*notes):
    threading.Thread(target=lambda: [winsound.Beep(note, 90) for note in notes], daemon=True).start()
