"""Your names, voices, notes and settings in one locked file, for another computer. Without the password nobody can read it, you included."""
import io
import json
import os
import re
import shutil
import time
import zipfile

import numpy as np

from friday.outside import state
from friday.rules import settings

MARK = b'FRIDAY-BACKUP-1\n'
SALT, NONCE, SHORTEST = 16, 12, 10   # bytes, bytes, letters of the password
LARGEST = 1_000_000_000   # bytes; three years of talks in Telugu letters can be 200 million
# Not among them: the Sarvam key (only this Windows user can read it), the log, reminders, and what was finished on which day.
WANTED = re.compile(r'(config|misheard|style|sorting|your-way|own-commands)\.json|keywords\.txt|(voiceprint|voiceprint-learned)\.npy|(wake|wake-learned)\.npz'
                    r'|names/(list\.json|[^/\\:]+\.npz|learned/[^/\\:]+\.npz)|wake-also/[^/\\:]+\.npz|friends/[^/\\:]+\.npy|answers/(yes|no)\.npz|memory/(facts\.json|\d{4}-\d\d\.jsonl)')
HERE_ONLY = {'widget_place'}   # settings that mean nothing on another screen


class Wrong(Exception):
    """With words for the user."""


def _files():
    return {name: file for file in sorted(state.HOME.rglob('*'))
            if file.is_file() and WANTED.fullmatch(name := file.relative_to(state.HOME).as_posix())}


def _lock(password, salt):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    return AESGCM(Scrypt(salt=salt, length=32, n=2 ** 17, r=8, p=1).derive(password.encode('utf-8')))   # slow on purpose, against guessing


def _look_at(name, content):
    """Raises when this is not what it should be."""
    if name.endswith('.json'):
        known = json.loads(content.decode('utf-8-sig'))
        if name in ('config.json', 'names/list.json') and not isinstance(known, dict):
            raise ValueError('not a list of names or settings')
    elif name.endswith('.npy'):
        np.load(io.BytesIO(content), allow_pickle=False)
    elif name.endswith('.npz'):
        with np.load(io.BytesIO(content), allow_pickle=False) as saved:
            [saved[part] for part in saved.files]


def damaged():
    """The names of files that are left out of a backup: with one of them in it, `restore` would refuse all the others, too."""
    found = []
    for name, file in _files().items():
        if file.suffix not in ('.json', '.npy', '.npz'):
            continue
        content = state.patiently(file.read_bytes)   # one that cannot be read now is not damaged: then there is no backup without it
        try:
            _look_at(name, content)
        except Exception as error:
            state.log(f'{state.without_name(file)} is damaged and is left out of the backup: {type(error).__name__}')
            found.append(name)
    return found


def save(folder, password):
    if len(password) < SHORTEST:
        raise Wrong(f'Use at least {SHORTEST} letters: the file holds your voice.')
    left_out = damaged()
    files = {name: file for name, file in _files().items() if name not in left_out}
    if not files:
        raise Wrong('There is nothing to save yet.')
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, file in files.items():
            archive.writestr(name, state.patiently(file.read_bytes))
    salt, nonce = os.urandom(SALT), os.urandom(NONCE)
    target = folder / f'friday-{time.strftime("%Y-%m-%d-%H%M%S")}.backup'
    with target.open('xb') as file:
        file.write(MARK + salt + nonce + _lock(password, salt).encrypt(nonce, packed.getvalue(), MARK))
    return target, len(files)


def _open(path, password):
    from cryptography.exceptions import InvalidTag
    if path.stat().st_size > LARGEST:
        raise Wrong('This file is too large to be one of my backups.')
    data = path.read_bytes()
    if not data.startswith(MARK):
        raise Wrong('This is not one of my backups.')
    salt, nonce, rest = (data := data[len(MARK):])[:SALT], data[SALT:SALT + NONCE], data[SALT + NONCE:]
    try:
        return _lock(password, salt).decrypt(nonce, rest, MARK)
    except (InvalidTag, ValueError):
        raise Wrong('Wrong password, or the file is damaged. Nothing was changed.') from None


def _checked(packed):
    """Everything is read and looked at before the first file is written."""
    with zipfile.ZipFile(io.BytesIO(packed)) as archive:
        if sum(part.file_size for part in archive.infolist()) > LARGEST or not all(WANTED.fullmatch(name) and '..' not in name for name in archive.namelist()):
            raise Wrong('Something in this file does not belong there. Nothing was changed.')
        files = {name: archive.read(name) for name in archive.namelist()}
    try:
        for name, content in files.items():
            _look_at(name, content)
    except Exception as error:
        raise Wrong('Something in this file is damaged. Nothing was changed.') from error
    return files


def restore(path, password):
    """What is here now is copied to a folder of its own first. Returns (how many files came back, that folder or None)."""
    files, before, safe = _checked(_open(path, password)), _files(), None
    if before:
        safe = state.HOME / 'before-restore' / time.strftime('%Y-%m-%d-%H%M%S')
        for name, file in before.items():
            (safe / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, safe / name)
    if 'names/list.json' in files and 'names/list.json' in before:   # names taught on this computer stay in the list
        try:
            here = dict(json.loads(before['names/list.json'].read_text(encoding='utf-8-sig')))
        except (ValueError, TypeError):   # a damaged list is a reason to restore, not one against it; its copy is in `safe`
            here = {}
        files['names/list.json'] = json.dumps({**here, **json.loads(files['names/list.json'].decode('utf-8-sig'))}, ensure_ascii=False, indent=2).encode('utf-8')
    saved = json.loads(files.pop('config.json', b'{}').decode('utf-8-sig'))
    for name, content in files.items():
        target = state.HOME / name
        target.parent.mkdir(parents=True, exist_ok=True)
        fresh = target.with_name(target.name + '.new')
        fresh.write_bytes(content)
        state.patiently(os.replace, fresh, target)
    state.save_config(**{name: value for name, value in saved.items() if name in settings.DEFAULTS and name not in HERE_ONLY})
    return len(files) + 1, safe
