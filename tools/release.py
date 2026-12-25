"""Makes a finished version that the assistant of other people can get, see friday/logic/updating.py.

    venv\\Scripts\\python tools\\release.py key     once: the key that signs. You type a password, in your own terminal
    venv\\Scripts\\python tools\\release.py make    the four files of the version that is committed now, in the folder releases

The secret key lies in %USERPROFILE%\\.friday-voice-release, locked with your password. Whoever has both can send a program to every user. Keep a copy of it in a safe place: without it no copy that is installed takes another version."""
import base64
import getpass
import hashlib
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

from friday.logic import updating  # noqa: E402

SECRET = Path.home() / '.friday-voice-release' / 'key.pem'
OLDEST_PYTHON = 3, 12
SHORTEST = 12   # letters of the password


def git(*words, text=True):
    done = subprocess.run(['git', '-c', 'core.autocrlf=false', *words], cwd=ROOT, capture_output=True, check=True).stdout   # noqa: S607  git has no fixed place
    return done.decode('utf-8').strip() if text else done


def new_key(password):
    """The secret one, locked, and the public one."""
    key = Ed25519PrivateKey.generate()
    return (key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.BestAvailableEncryption(password.encode())),
            base64.b64encode(key.public_key().public_bytes_raw()).decode() + '\n')


def make_key(ask=getpass.getpass):
    if SECRET.exists() or updating.KEY.exists():
        sys.exit(f'There is a key already: {SECRET if SECRET.exists() else updating.KEY}. A new one would shut out everybody who has the assistant now.')
    password = ask(f'A password for the key, at least {SHORTEST} letters (stays invisible): ')
    if len(password) < SHORTEST or password != ask('Once more: '):
        sys.exit('Too short, or not the same twice. Nothing was made.')
    secret, public = new_key(password)
    SECRET.parent.mkdir(exist_ok=True)
    with SECRET.open('xb') as file:
        file.write(secret)
    updating.KEY.write_text(public, encoding='ascii', newline='\n')
    print(f'Made. The secret half: {SECRET}\nCopy that file to a safe place, such as a USB stick, and write the password down.\nThe public half, friday/update.pub, belongs into the next commit.')


def files_of(commit):
    """{name: content} of what is committed. Never the folder itself: something of yours could lie in it."""
    with zipfile.ZipFile(io.BytesIO(git('archive', '--format=zip', commit, text=False))) as archive:
        return {name: archive.read(name) for name in archive.namelist() if not name.endswith('/')}


def news(changes, version):
    """The bold beginnings of the points under this version in CHANGELOG.md."""
    part = re.search(rf'^## {re.escape(version)}[,:].*?(?=^## |\Z)', changes, re.MULTILINE | re.DOTALL)
    if not part:
        sys.exit(f'CHANGELOG.md has no part that begins with "## {version}".')
    return [line.rstrip('.:') for line in re.findall(r'^- \*\*(.+?)\*\*', part[0], re.MULTILINE)][:8]


def packed(files):
    """The same content always gives the same archive."""
    content = io.BytesIO()
    with zipfile.ZipFile(content, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(files):
            archive.writestr(zipfile.ZipInfo(name), files[name], zipfile.ZIP_DEFLATED)
    return content.getvalue()


def build(files, sign):
    """The four files: {name: content}."""
    version = re.search(r"^VERSION = '([^']+)'", files['friday/outside/state.py'].decode('utf-8'), re.MULTILINE)[1]
    archives = {name: packed({file: content for file, content in files.items() if file.startswith('models/') == (name == 'models')}) for name in ('program', 'models')}
    offer = {'version': version, 'python': OLDEST_PYTHON, 'news': news(files['CHANGELOG.md'].decode('utf-8'), version), 'files': {name: hashlib.sha256(content).hexdigest() for name, content in sorted(files.items())},
             'archives': {name: {'sha256': hashlib.sha256(content).hexdigest(), 'size': len(content)} for name, content in archives.items()}}
    text = json.dumps(offer, ensure_ascii=False, indent=1).encode('utf-8')
    signature = base64.b64encode(sign(updating.SIGNED + text))
    return {'update.json': text, 'update.json.sig': signature, **{f'{name}.zip': content for name, content in archives.items()}}


def make(ask=getpass.getpass):
    if git('status', '--porcelain'):
        sys.exit('Something is not committed yet. A finished version is made from a commit.')
    files = files_of('HEAD')
    if 'friday/update.pub' not in files:
        sys.exit('The public key is not committed yet. Begin with: tools\\release.py key')
    try:
        key = serialization.load_pem_private_key(SECRET.read_bytes(), ask('The password of the key (stays invisible): ').encode())
    except FileNotFoundError:
        sys.exit(f'The secret key is not here: {SECRET}')
    except ValueError:
        sys.exit('That is not the password.')
    done = build(files, key.sign)
    offer = updating.opened(done['update.json'], done['update.json.sig'])   # exactly as the copies of other people will look at it
    tag = 'v' + offer['version'].replace(' ', '-')
    folder = ROOT / 'releases' / tag
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in done.items():
        (folder / name).write_bytes(content)
    print(f'{folder}\n' + '\n'.join(f'  {name}  {len(content) / 1e6:.1f} MB' for name, content in done.items()) + f'''
Users will read: {"; ".join(offer["news"])}
On GitHub: Releases, "Draft a new release", the tag {tag} at commit {git("rev-parse", "--short", "HEAD")}, add these four files,
leave "Set as a pre-release" empty (nobody would get it) and "Set as the latest release" ticked, then "Publish release".''')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    way = {'key': make_key, 'make': make}.get(' '.join(sys.argv[1:])) or sys.exit(__doc__)
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        sys.exit('Run this yourself in a terminal window, so that the password stays private.')
    way()
