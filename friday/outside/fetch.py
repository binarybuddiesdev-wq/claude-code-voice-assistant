"""Gets a model from its makers, once: continues after a break, and uses only the original. Also the parts of a newer version, see updating.py."""
import hashlib
import http.client
import socket
import tarfile
import time
import urllib.request

TRIES, PAUSE = 20, 3   # seconds before the next try


class Stopped(ValueError):
    """Another try would not help. Its words are for the user."""


def fetch(source, fingerprint, folder, files, report):
    """`files`: {name in the archive: where it goes}. A file appears only when it is complete. When the download does not finish, what is there stays, and the next call goes on from it."""
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / 'download.tar.bz2'
    if load(source, archive, report):
        unpack(archive, fingerprint, files)
        archive.unlink()


def small(source, most):
    """A short text. FileNotFoundError when there is none, another OSError when it cannot be reached."""
    try:
        with urllib.request.urlopen(source, timeout=20) as answer:   # noqa: S310  the address is fixed, in updating.py
            text = answer.read(most + 1)
    except (OSError, http.client.HTTPException) as error:
        if getattr(error, 'code', None) == 404:
            raise FileNotFoundError(source) from error
        raise OSError(f'not reached: {type(error).__name__}') from error
    if len(text) > most:
        raise OSError('much too long')
    return text


def reach(host):
    """Raises an OSError when this computer cannot be reached just now. Nothing is sent to it."""
    socket.create_connection((host, 443), 5).close()


def load(source, archive, report, most=None):
    """Whether all of it is there now. `most`: how many letters it can have; more is not taken, so that nobody can fill the disk."""
    for number in range(TRIES):
        done = archive.stat().st_size if archive.exists() else 0
        request = urllib.request.Request(source, headers={'Range': f'bytes={done}-'})   # noqa: S310  the addresses are fixed, in the files that call this
        try:
            with urllib.request.urlopen(request, timeout=30) as answer:   # noqa: S310  the same
                done = done if answer.status == 206 else 0   # otherwise it sends everything again from the beginning
                size = done + int(answer.headers['Content-Length'] or 0)   # not every server says it; the fingerprint shows whether all is there
                _save(answer, archive, 'ab' if done else 'wb', most)
            if archive.stat().st_size >= size:
                return True
        except (OSError, http.client.HTTPException) as error:
            if getattr(error, 'code', None) == 416:  # nothing left to download
                return True
            if getattr(error, 'code', None) in (404, 410):
                raise Stopped('The makers no longer have it at its place, so it cannot be downloaded any more.') from error
            report(f'  connection problem, continuing: {error}')
            if number + 1 < TRIES:
                time.sleep(PAUSE)
    return False


def _save(answer, archive, how, most=None):
    with archive.open(how) as file:
        while chunk := answer.read(1 << 20):
            if most is not None and file.tell() + len(chunk) > most:
                raise Stopped('The download is larger than it should be, so it was stopped.')
            try:
                file.write(chunk)
                file.flush()
            except OSError as error:   # not a problem of the connection, so another try would not help
                raise Stopped('It could not be saved. Is the disk full?') from error


def unpack(archive, fingerprint, files):
    with archive.open('rb') as file:
        if hashlib.file_digest(file, 'sha256').hexdigest() != fingerprint:
            file.close()
            archive.unlink()
            raise Stopped('The download was damaged or is not the original, so it was thrown away.')
    with tarfile.open(archive, 'r|bz2') as packed:  # one pass: unpacking is slow
        for member in packed:
            target = files.get(member.name.rsplit('/', 1)[-1])
            if target:
                with packed.extractfile(member) as source, target.with_suffix('.part').open('wb') as file:
                    while chunk := source.read(1 << 20):
                        file.write(chunk)
                target.with_suffix('.part').replace(target)
