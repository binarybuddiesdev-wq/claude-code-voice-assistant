"""Newer versions: looks for one, gets it, checks that it is the original, and hands it to swap.py. Nothing here starts by itself without your yes, see `update_check` in rules/settings.py.

A finished version lies on GitHub as four files, made by tools/release.py: update.json says which files belong to it, with a fingerprint for each; update.json.sig is the signature under that; program.zip and models.zip hold the files.
Only the signature decides whether something is the original, not the place it comes from. Its secret key is with whoever makes the versions, the public one is friday/update.pub."""
import base64
import hashlib
import json
import shutil
import sys
import time
import zipfile
from pathlib import Path

from friday.logic.channel import Refused, tell
from friday.outside import programs, state
from friday.rules.versions import fits, number

PLACE = 'https://github.com/binarybuddiesdev-wq/claude-code-voice-assistant/releases/latest/download/'
KEY = state.ROOT / 'friday' / 'update.pub'
FOUND, LOCK = state.HOME / 'update.json', state.HOME / 'update.lock'
WORK = state.ROOT / '.update'
SIGNED = b'friday-voice update 1\n'   # stands before what is signed, so that a signature for something else is worth nothing here
MOST = 1_000_000   # letters of update.json
DAY = 24 * 3600
OURS = 'friday', 'tests', 'tools', 'docs', 'licenses', 'models'   # what lies in these folders and is not in the new version is put away, see swap.Job.keep; everywhere else only what it brings is touched
ROOM, ROOM_FOR_LIBRARIES = 50_000_000, 900_000_000


class Wrong(Exception):
    """With a sentence for the user."""


def is_newer(version):
    return (number(version) or (0,)) > number(state.VERSION)


def from_git():
    """Whoever works on it with Git gets newer versions with Git. Files that were exchanged would look like changes of their own there."""
    return (state.ROOT / '.git').exists()


def possible():
    return KEY.exists() and not from_git()


# Is it the original?

def opened(text, signature):
    """What update.json says, but only with a signature that fits."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(KEY.read_text(encoding='ascii'))).verify(base64.b64decode(signature, validate=True), SIGNED + text)
        offer = json.loads(text)
    except (InvalidSignature, ValueError, OSError):
        raise Wrong('What I found is not signed by the makers of this assistant, so I did not use it.') from None
    if not fits(offer):
        raise Wrong('I do not understand the newest version. Get it by hand, as in docs/INSTALL.md.')
    return offer


def fingerprint(file):
    with file.open('rb') as content:
        return hashlib.file_digest(content, 'sha256').hexdigest()


# Looking for one

def newest():
    """What the newest finished version is, whether it is newer or not."""
    from friday.outside.fetch import small
    if not KEY.exists():
        raise Wrong('Updates are not set up in this copy: it has no key to check them with.')
    try:
        text, signature = small(PLACE + 'update.json', MOST), small(PLACE + 'update.json.sig', 1000)
    except FileNotFoundError:
        raise Wrong('There is no finished version to get yet.') from None
    except OSError:
        raise Wrong('I could not reach GitHub. Is there internet?') from None
    return opened(text, signature)


def look():
    """Looks once and writes down what it found, for the app. Returns the offer when it is newer."""
    try:
        offer = newest()
    except Wrong:
        _note()   # so that it is not tried again at once
        raise
    newer = is_newer(offer['version'])
    _note(**{'version': offer['version'], 'news': [' '.join(line.split())[:200] for line in offer['news'][:8]], 'size': offer['archives']['program']['size']} if newer else {})
    return offer if newer else None


def _note(**what):
    state.write_atomic(FOUND, json.dumps({'at': time.time(), **what}, ensure_ascii=False))


def look_every_day():
    state.save_config(update_check=True)


def put_off():
    """So that the look that begins now is not begun a second time."""
    _note(**{name: value for name, value in _noted().items() if name != 'at'})


def _noted():
    try:
        found = json.loads(FOUND.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def known():
    """For the app: {'possible', 'git', and version, news and size of a newer one, or the result of the last update}."""
    found = _noted()
    said = {'possible': possible(), 'git': from_git()}
    if found.get('result') in ('updated', 'failed') and number(found.get('version')):
        return {**said, 'result': found['result'], 'version': found['version']}
    if is_newer(found.get('version')) and isinstance(found.get('news'), list) and type(found.get('size')) is int:
        return {**said, 'version': found['version'], 'news': [str(line) for line in found['news']], 'size': found['size']}
    return said


def due(config):
    """Once a day, and only when you said yes to that."""
    if not config['update_check'] or not possible():
        return False
    at = _noted().get('at')
    return type(at) not in (int, float) or not 0 <= time.time() - at < DAY   # a clock that was wrong must not stop it for ever


# Getting it. The assistant goes on meanwhile, and until the last step nothing is changed

def prepare(offer, report=tell):
    """Everything for the new version, checked, in the folder .update. Returns the job for swap.py."""
    if sys.version_info[:len(offer['python'])] < tuple(offer['python']):
        raise Wrong(f'Version {offer["version"]} needs Python {".".join(map(str, offer["python"]))} or newer. Install that first, delete the folder venv, and run install.cmd again.')
    different = {name: known for name, known in offer['files'].items() if not (state.ROOT / name).is_file() or fingerprint(state.ROOT / name) != known}
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(exist_ok=True)
    for archive, needed in (('program', True), ('models', any(name.startswith('models/') for name in different))):
        if needed:
            _unpack(_get(archive, offer['archives'][archive], report), different)
    if missing := [name for name in different if not (WORK / 'new' / name).exists()]:
        raise Wrong(f'The download is not complete: {len(missing)} files are missing. Try again.')
    if _libraries(WORK / 'new' / 'requirements.txt') not in (None, _libraries(state.ROOT / 'requirements.txt')):
        _new_libraries(report)
    changed = [name for name in different if (state.ROOT / name).exists()]
    return {'root': str(state.ROOT), 'home': str(state.HOME), 'version': offer['version'], 'changed': changed, 'added': [name for name in different if name not in changed], 'gone': _gone(offer['files'])}


def _room(needed):
    if shutil.disk_usage(state.ROOT).free < needed:
        raise Wrong(f'There is too little room on the disk: about {needed / 1e6:.0f} MB are needed.')


def _get(name, known, report):
    from friday.outside.fetch import load
    _room(3 * known['size'] + ROOM)
    report(f'Getting the {name}, {known["size"] / 1e6:.0f} MB...')
    archive = WORK / f'{name}.zip'
    if not load(f'{PLACE}{name}.zip', archive, report, most=known['size']):
        raise Wrong('The download did not finish. Try again later.')
    if fingerprint(archive) != known['sha256']:
        raise Wrong('The download was damaged or is not the original, so I threw it away. Nothing was changed.')
    return archive


def _unpack(archive, different):
    with zipfile.ZipFile(archive) as packed:
        for name in different.keys() & set(packed.namelist()):
            target = WORK / 'new' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with packed.open(name) as source, target.open('wb') as file:
                shutil.copyfileobj(source, file, 1 << 20)
            if fingerprint(target) != different[name]:
                raise Wrong('A file in the download is not the original. Nothing was changed.')
    archive.unlink()


def _libraries(file):
    """The list without its line ends, which differ between a zip and a copy made with Git."""
    return file.read_text(encoding='utf-8').split() if file.exists() else None


def _new_libraries(report):
    _room(ROOM_FOR_LIBRARIES)
    report('Getting newer libraries. This can take some minutes...')
    for command in ([outside(), '-I', '-m', 'venv', str(WORK / 'venv')],
                    [str(WORK / 'venv' / 'Scripts' / 'python.exe'), '-I', '-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', '--require-hashes', '-r', str(WORK / 'new' / 'requirements.txt')]):
        if not programs.went_well(command, 3600):
            raise Wrong('The newer libraries could not be installed. Nothing was changed. Is there internet?')


def outside():
    """The Python that venv was made from. One inside of venv could not move that folder."""
    return str(Path(sys._base_executable).with_name('python.exe'))


def _gone(files):
    keep = {name.lower() for name in files}
    here = [file.relative_to(state.ROOT).as_posix() for folder in OURS for file in (state.ROOT / folder).rglob('*') if file.is_file() and '__pycache__' not in file.parts]
    return [name for name in here if name.lower() not in keep]


# The last step

def update(window=False):
    """`friday update`. `window`: the app asked for it, so it opens again afterwards."""
    if from_git():
        raise Wrong('This copy was made with Git, so it is updated with Git: friday off, git pull, install.cmd --files-only, friday on.')
    from friday.outside.fetch import Stopped
    with state.hold_lock(LOCK) or _busy():
        offer = look()
        if not offer:
            tell(f'You have the newest version, {state.VERSION}.')
            return
        try:
            job = prepare(offer)
        except Stopped as problem:
            raise Wrong(f'{problem} Nothing was changed.') from None
        except (OSError, zipfile.BadZipFile) as error:
            state.log(f'the update could not be prepared: {type(error).__name__}')
            raise Wrong('The update could not be prepared. Nothing was changed. Is the disk full?') from None
        hand_over(job, window)


def _busy():
    raise Wrong('An update is going on already.')


def hand_over(job, window):
    from friday.logic.upkeep import off
    was_on = state.is_running() and not state.PAUSED.exists()   # paused: it stays off then, because turning on opens the microphone
    state.write_atomic(WORK / 'job.json', json.dumps({**job, 'window': window}, ensure_ascii=False))
    shutil.copyfile(state.ROOT / 'friday' / 'outside' / 'swap.py', WORK / 'swap.py')
    if was_on:
        state.write_atomic(state.ON_AFTER, '')   # before it is turned off here: when you turn it off in the same moment, that takes the mark away, and nobody writes it again
    try:
        off(for_update=True)
    except Refused:   # it does not stop; nothing has been changed
        state.remove(state.ON_AFTER)
        raise
    tell(f'Everything is here and checked. I put in version {job["version"]} now and am back in about ten seconds.')
    programs.begin_from([outside(), '-I', '-X', 'utf8', str(WORK / 'swap.py'), str(WORK / 'job.json'), 'forward'], state.HOME)
    state.write_atomic(state.CLOSE, '')   # last of all: when the app started this, nobody reads what is printed any more


def try_out():
    """swap.py asks the new version this before it keeps it: does every part load, with its libraries and models? Its answer is the version. Never rename it: the version before asks for it by this name."""
    import importlib
    from friday.outside import speaker, turn, wake
    for file in sorted((state.ROOT / 'friday').rglob('*.py')):
        if file.stem not in ('run', '__main__'):
            importlib.import_module('.'.join(file.relative_to(state.ROOT).with_suffix('').parts))
    for library in ('cryptography', 'distlib', 'edge_tts', 'piper', 'sherpa_onnx', 'sounddevice', 'webview'):
        importlib.import_module(library)
    wake.Speech(), speaker.Voices(), turn.Turn()
    print(state.VERSION)


if __name__ == '__main__' and sys.argv[1:] == ['try']:
    try_out()
