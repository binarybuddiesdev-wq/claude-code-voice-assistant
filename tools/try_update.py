"""A real update from start to end, in a copy: venv\\Scripts\\python tools\\try_update.py. With a key, a small server and data of its own; nothing of yours is touched, and only libraries come from the internet.
The copy is never turned on, so no microphone is opened: that it is on again afterwards is only tested with a stand-in, in tests/test_updating.py."""
import datetime
import functools
import http.server
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
import release  # noqa: E402
from cryptography import x509  # noqa: E402
from cryptography.hazmat.primitives import hashes, serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec  # noqa: E402

from friday.logic import updating  # noqa: E402

LONGEST = 240   # seconds until an update has to be over


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def server(folder, place):
    """https on this computer, with a certificate that only the copy believes."""
    key, name, now = ec.generate_private_key(ec.SECP256R1()), x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, 'localhost')]), datetime.datetime.now(datetime.UTC)
    card = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(1).not_valid_before(now - datetime.timedelta(days=1)).not_valid_after(now + datetime.timedelta(days=1))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName('localhost')]), False).add_extension(x509.BasicConstraints(True, None), True).sign(key, hashes.SHA256()))
    pem = place / 'server.pem'
    pem.write_bytes(card.public_bytes(serialization.Encoding.PEM) + key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    one = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=folder))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(pem)
    one.socket = context.wrap_socket(one.socket, server_side=True)
    threading.Thread(target=one.serve_forever, daemon=True).start()
    return one, pem


def changed(files, version, **more):
    """These files as a later version."""
    text = files['friday/outside/state.py'].decode('utf-8')
    later = {**files, 'friday/outside/state.py': re.sub(r"^VERSION = '[^']+'", f"VERSION = '{version}'", text, flags=re.MULTILINE).encode('utf-8'),
             'CHANGELOG.md': f'# Changes\n\n## {version}, today\n\n- **Something new.** Words.\n'.encode()}
    return {name: content for name, content in {**later, **more}.items() if content is not None}


class Copy:
    def __init__(self, place):
        self.place, self.program, self.home, self.offered = place, place / 'program', place / 'home', place / 'offered'
        self.home.mkdir()
        self.offered.mkdir()
        self.server, card = server(self.offered, place)
        secret, public = release.new_key('only for this try')
        self.key = serialization.load_pem_private_key(secret, b'only for this try')
        names = release.git('ls-files', '--cached', '--others', '--exclude-standard').splitlines()
        self.files = {name: (ROOT / name).read_bytes() for name in names if (ROOT / name).is_file()} | {'friday/update.pub': public.encode()}
        here = f'https://localhost:{self.server.server_port}/'
        self.files['friday/logic/updating.py'] = self.files['friday/logic/updating.py'].replace(updating.PLACE.encode(), here.encode())
        self.environment = {**os.environ, 'FRIDAY_HOME': str(self.home), 'SSL_CERT_FILE': str(card)}
        self.write(self.files)
        shutil.copytree(ROOT / 'venv', self.program / 'venv')
        (self.home / 'mine.txt').write_text('stays', encoding='utf-8')
        (self.program / 'my own notes.txt').write_text('stays, too', encoding='utf-8')

    def write(self, files):
        for name, content in files.items():
            (self.program / name).parent.mkdir(parents=True, exist_ok=True)
            (self.program / name).write_bytes(content)

    def offer(self, files, spoil=None):
        for name, content in release.build(files, self.key.sign).items():
            (self.offered / name).write_bytes(spoil(name, content) if spoil else content)

    def friday(self, *words):
        done = subprocess.run([str(self.program / 'venv' / 'Scripts' / 'python.exe'), '-I', '-X', 'utf8', str(self.program / 'friday' / 'run.py'), 'command', *words], cwd=self.place, env=self.environment,
                              stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8', timeout=LONGEST, check=False)
        return (done.stdout + done.stderr).strip()

    def update(self):
        """What `friday update` said, and how it ended."""
        (self.home / 'update.json').unlink(missing_ok=True)
        begun, said = time.monotonic(), self.friday('update')
        while time.monotonic() - begun < LONGEST and 'is here and checked' in said:
            time.sleep(0.3)
            try:
                if result := json.loads((self.home / 'update.json').read_text(encoding='utf-8')).get('result'):
                    time.sleep(2)   # it still tidies up
                    return said, f'{result} after {time.monotonic() - begun:.0f} s'
            except (OSError, ValueError):
                pass
        return said, 'nothing was changed'


def expect(what, good, seen=''):
    print(f'{"good  " if good else "WRONG "} {what}' + ('' if good else f': {seen}'), flush=True)
    return good


def same(copy, files):
    """Whether exactly these files are there."""
    wrong = [name for name, content in files.items() if not (copy.program / name).exists() or (copy.program / name).read_bytes() != content]
    return not wrong and copy.friday('--version') == re.search(r"^VERSION = '([^']+)'", files['friday/outside/state.py'].decode('utf-8'), re.MULTILINE)[1]


def exchanges(copy):
    good, first = [], copy.files
    copy.offer(changed(first, '99.1'), lambda name, content: content.replace(b'Something new', b'Something bad') if name == 'update.json' else content)
    said, end = copy.update()
    good.append(expect('a list that somebody changed is refused', 'not signed' in said and same(copy, first), said + end))
    copy.offer(changed(first, '99.1'), lambda name, content: content[:-9] + b'x' * 9 if name == 'program.zip' else content)
    said, end = copy.update()
    good.append(expect('a changed download is refused', 'not the original' in said and same(copy, first), said + end))

    broken = changed(first, '99.1', **{'friday/outside/wake.py': b'this is no program\n', 'friday/added.py': b'', 'docs/USAGE.md': None})
    copy.offer(broken)
    said, end = copy.update()
    good.append(expect(f'a version that does not start: the old one is back ({end})', 'failed' in end and same(copy, first) and not (copy.program / 'friday/added.py').exists(), said + end))

    second = changed(first, '99.2', **{'friday/added.py': b'"""New."""\n', 'docs/USAGE.md': None})
    copy.offer(second)
    said, end = copy.update()
    good.append(expect(f'a new version ({end})', 'updated' in end and same(copy, second) and not (copy.program / 'docs/USAGE.md').exists(), said + end))
    good.append(expect('it is the newest now', 'newest version' in copy.friday('update')))

    return good + yours(copy)


def libraries(copy):
    first = copy.files
    third = changed(first, '99.3', **{'requirements.txt': first['requirements.txt'] + b'# another list\n'})
    before = (copy.program / 'venv' / 'pyvenv.cfg').stat().st_ctime_ns
    copy.offer(third)
    said, end = copy.update()
    good = [expect(f'a version with other libraries ({end})', 'updated' in end and same(copy, third) and (copy.program / 'venv' / 'pyvenv.cfg').stat().st_ctime_ns != before, said + end)]
    return good + yours(copy)


def yours(copy):
    return [expect('what is yours stays, and nothing is left over', (copy.home / 'mine.txt').exists() and (copy.program / 'my own notes.txt').exists() and sorted(file.name for file in (copy.program / '.update').iterdir()) == ['job.json', 'swap.py'],
                   [file.name for file in (copy.program / '.update').iterdir()])]


def session(folder, name, work):
    place = folder / name
    place.mkdir()
    copy = Copy(place)
    try:
        return all(work(copy))
    finally:
        copy.server.shutdown()
        if (copy.home / 'friday.log').exists():
            print((copy.home / 'friday.log').read_text(encoding='utf-8'))


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    with tempfile.TemporaryDirectory(prefix='friday-update-', ignore_cleanup_errors=True) as folder:
        place = Path(folder).resolve()
        with ThreadPoolExecutor(2) as both:   # each in a copy of its own
            good = [one.result() for one in [both.submit(session, place, 'a', exchanges), both.submit(session, place, 'b', libraries)]]
    sys.exit(not all(good))


if __name__ == '__main__':
    main()
