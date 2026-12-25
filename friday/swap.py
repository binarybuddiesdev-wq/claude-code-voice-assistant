"""Puts a new version in the place of the old one, or the old one back. It runs from a copy in the folder .update, with the Python outside of venv: so every file of the assistant can be moved, its libraries included.
It uses nothing of the assistant. updating.py has loaded and checked everything before, and leaves the job: what to move, and whether the assistant was on."""
import contextlib
import json
import msvcrt
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

PATIENCE = 40   # seconds for the window and the listener to end, and for a file that is in use


def patiently(work, *details, seconds=PATIENCE):
    until = time.monotonic() + seconds
    while True:
        try:
            return work(*details)
        except PermissionError:
            if time.monotonic() > until:
                raise
            time.sleep(0.1)


def hold(file):
    """The lock of one part of the assistant. PermissionError while that part runs."""
    handle = open(file, 'a+b')
    try:
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        handle.close()
        raise PermissionError(f'{file.name} is in use') from None
    return handle


def move(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    patiently(os.replace, source, target)


def save(source, target):
    """A copy that appears only when all of it is on the disk."""
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + '.part')
    with patiently(open, source, 'rb') as old, part.open('wb') as file:
        shutil.copyfileobj(old, file, 1 << 20)
        file.flush()
        os.fsync(file.fileno())
    os.replace(part, target)


class Job:
    def __init__(self, file):
        job = json.loads(file.read_text(encoding='utf-8'))
        self.work, self.root, self.home = file.parent, Path(job['root']), Path(job['home'])
        self.version, self.changed, self.added, self.gone, self.window = (job[name] for name in ('version', 'changed', 'added', 'gone', 'window'))
        self.on_after = self.home / 'on-after-update'   # `friday off` takes it away, also in these seconds
        self.mark = self.work / 'swapping'   # while it is there, the files may be mixed; run.py looks for it

    def log(self, words):
        with contextlib.suppress(OSError), (self.home / 'friday.log').open('a', encoding='utf-8') as file:   # another part may have it open; that must not stop the rest
            file.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {words}\n')

    def run(self, *part, seconds=180):
        """One part of the assistant, as it stands there now. Returns what it said, or None when it failed."""
        try:
            done = subprocess.run([str(self.root / 'venv' / 'Scripts' / 'python.exe'), '-I', '-X', 'utf8', str(self.root / 'friday' / 'run.py'), *part], cwd=self.root, stdin=subprocess.DEVNULL,
                                  capture_output=True, encoding='utf-8', errors='replace', timeout=seconds, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return done.stdout.strip() if done.returncode == 0 else None

    def turn_on(self):
        """Only when it was on before, and was neither turned off nor paused since, also while it begins. False when it did not work."""
        if not self.wanted():
            return True
        listens = self.run('command', 'on') is not None
        if not self.wanted():
            self.run('command', 'off')
            return True
        if listens:
            self.on_after.unlink(missing_ok=True)
        else:
            self.stop()
        return listens

    def wanted(self):
        return self.on_after.exists() and not (self.home / 'paused').exists()

    def stop(self):
        """Not with `friday off`: that is your word, and would take the mark away for the old version, too."""
        (self.home / 'wanted').unlink(missing_ok=True)
        with contextlib.suppress(PermissionError):   # then the files are in use, and moving them says so
            try:
                hold(self.home / 'running.lock').close()
            except PermissionError:
                (self.home / 'stop').write_text('', encoding='utf-8')
                patiently(hold, self.home / 'running.lock').close()

    def forward(self):
        """Each file changes places in one step, so none that both versions have is ever missing: run.py must be there when the computer stops in the middle."""
        for name in self.changed:
            save(self.root / name, self.work / 'old' / name)
        self.mark.write_text('', encoding='utf-8')
        if (self.work / 'venv').exists():
            move(self.root / 'venv', self.work / 'old-venv')
            move(self.work / 'venv', self.root / 'venv')
        for name in self.gone:
            move(self.root / name, self.work / 'old' / name)
        for name in [*self.changed, *self.added]:
            move(self.work / 'new' / name, self.root / name)
        self.mark.unlink()

    def back(self):
        """From wherever it stopped, also a second time."""
        self.mark.write_text('', encoding='utf-8')
        for name in self.added:
            patiently(lambda file: file.unlink(missing_ok=True), self.root / name)
        for name in [*self.changed, *self.gone]:
            if (self.work / 'old' / name).exists():
                move(self.work / 'old' / name, self.root / name)
        if (self.work / 'old-venv').exists():
            if (self.root / 'venv').exists():
                move(self.root / 'venv', self.work / 'failed-venv')
            move(self.work / 'old-venv', self.root / 'venv')
        self.mark.unlink()

    def tell(self, result):
        """For the app's Help page, see updating.known."""
        kept = self.home / 'update.json.swap'
        kept.write_text(json.dumps({'at': time.time(), 'result': result, 'version': self.version}), encoding='utf-8')
        patiently(os.replace, kept, self.home / 'update.json')

    def exchange(self):
        """Why it did not work, or nothing."""
        try:
            self.forward()
        except OSError as error:
            self.back()
            return f'a file could not be exchanged ({type(error).__name__})'
        if self.run('updating', 'try') != self.version:
            self.back()
            return 'the new version did not start'
        self.run('shim')
        if not self.turn_on():
            self.back()
            return 'the new version did not begin to listen'
        return ''

    def keep(self):
        """Files that the new version does not have. Most are old ones of the program, but one may be yours, so they are only put away."""
        for name in self.gone:
            with contextlib.suppress(OSError):
                shutil.copy2(self.work / 'old' / name, self._place(name))

    def _place(self, name):
        target = self.home / 'before-update' / self.version / name
        target.parent.mkdir(parents=True, exist_ok=True)
        return target

    def finish(self, why):
        if why:
            self.log(f'the update to {self.version} did not work: {why}; the version from before is here again')
            self.turn_on()
        else:
            self.log(f'updated to {self.version}')
            self.keep()
        self.on_after.unlink(missing_ok=True)
        self.tell('failed' if why else 'updated')
        for left in ('old', 'new', 'old-venv', 'failed-venv', 'venv'):
            shutil.rmtree(self.work / left, ignore_errors=True)
        if self.window:
            self.run('command', 'settings')


def main(file, way):
    job = Job(Path(file))
    with patiently(hold, job.home / 'update.lock', seconds=300):   # another update; or this one, when run.py asks for the way back in the middle of it
        if way == 'back':
            if job.mark.exists():
                job.back()
                job.on_after.unlink(missing_ok=True)   # that was some time ago: it stays off until you turn it on
                job.log(f'the update to {job.version} was interrupted; the version from before is here again')
                job.tell('failed')
            return
        try:
            for part in ('app.lock', 'running.lock'):
                patiently(hold, job.home / part).close()
        except PermissionError:
            job.finish('the assistant was still running')
            return
        job.finish(job.exchange())


if __name__ == '__main__':
    main(*sys.argv[1:])
