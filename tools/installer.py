"""Builds the setup file for people who have no Python: venv\\Scripts\\python tools\\installer.py <python-3.14.7-embed-amd64.zip>

It takes what is committed (with --trial also what is not), Python's own small package from python.org, and the libraries in requirements.txt with their fingerprints. Inno Setup 7 packs it.
The result is releases\\voice-assistant-setup.exe. It is not signed, so Windows warns about it; publish its fingerprint with it, which is printed at the end."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import release  # noqa: E402

PYTHON = '3.14.7'
FINGERPRINT = 'd297e5ff019966817ad8502465176139f2d3d840fa4ed84b13bed399a6ab1f15'   # of python-3.14.7-embed-amd64.zip, from python.org
PACKER = Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs' / 'Inno Setup 7' / 'ISCC.exe'
RUNTIME = 'msvcp140.dll', 'msvcp140_1.dll', 'vcruntime140.dll', 'vcruntime140_1.dll'   # Microsoft's, needed by onnxruntime. A new Windows does not have the first two; all four are of one kind
FOR_UPDATES = 'venv', 'ensurepip'   # the small Python lacks them, and an update with newer libraries needs them, see _new_libraries in updating.py


def small_python(archive, target):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != FINGERPRINT:
        sys.exit(f'{archive} is not the original package of Python {PYTHON}. Nothing was built.')
    with zipfile.ZipFile(archive) as packed:
        packed.extractall(target)
    for fixed in target.glob('*._pth'):   # it would lock Python to its own folder, without our libraries
        fixed.unlink()
    for name in FOR_UPDATES:
        shutil.copytree(Path(sys.base_prefix) / 'Lib' / name, target / 'Lib' / name, ignore=shutil.ignore_patterns('__pycache__'))


def runtime(target):
    """Microsoft lets these files be passed on with a program, as they lie in the folder Redist of its build tools."""
    places = [Path(os.environ.get(name, '')) / 'Microsoft Visual Studio' for name in ('ProgramFiles', 'ProgramFiles(x86)')]
    found = [folder for place in places for folder in place.glob('*/*/VC/Redist/MSVC/*/x64/Microsoft.VC*.CRT') if all((folder / name).is_file() for name in RUNTIME)]
    if not found:
        sys.exit('The files of Microsoft that belong into the setup file are missing. They come with the Visual Studio Build Tools (C++).')
    newest = max(found, key=lambda folder: [int(number) for number in folder.parts[-3].split('.')])
    for name in RUNTIME:
        shutil.copyfile(newest / name, target / name)


def libraries(target, needed):
    """An own venv. Nothing in it may name the folder it was built in: that is wrong everywhere else, and tells who built it."""
    subprocess.run([Path(sys.base_prefix) / 'python.exe', '-I', '-m', 'venv', target], check=True)
    subprocess.run([target / 'Scripts' / 'python.exe', '-I', '-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', '--no-compile', '--require-hashes', '-r', needed], check=True)
    for file in (target / 'Scripts').iterdir():
        if file.is_file() and file.name not in ('python.exe', 'pythonw.exe') and file.suffix != '.dll':   # commands of the libraries, with the place where they were made
            file.unlink()
    for folder in list(target.rglob('__pycache__')):
        shutil.rmtree(folder)
    (target / 'pyvenv.cfg').unlink()   # setup writes it, with the place where it really is


def names_this_computer(folder):
    """Files with the name of whoever builds it, or the place where it was built."""
    places = {form for place in (folder, Path.home()) for form in (str(place), place.as_posix(), str(place).replace('\\', '\\\\'))}
    words = [word.lower().encode(code) for word in places for code in ('utf-8', 'utf-16-le')]
    return [file.relative_to(folder).as_posix() for file in folder.rglob('*') if file.is_file() and any(word in file.read_bytes().lower() for word in words)]


def main(archive, trial=False):
    if '.'.join(map(str, sys.version_info[:3])) != PYTHON:
        sys.exit(f'Run this with Python {PYTHON}, the one that goes into the setup file.')
    if not PACKER.exists():
        sys.exit(f'Inno Setup 7 is missing: {PACKER}')
    commit = trial and release.git('stash', 'create') or 'HEAD'   # a commit of the folder as it is, which changes nothing
    if commit == 'HEAD' and not trial and release.git('status', '--porcelain'):
        sys.exit('Something is not committed yet, so it would be missing. Commit it, or build one to try with --trial.')
    out = ROOT / 'releases'
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as place:
        source = Path(place).resolve() / 'program'
        for name, content in release.files_of(commit).items():
            file = source / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(content)
        small_python(Path(archive), source / 'python')
        runtime(source / 'python')
        libraries(source / 'venv', source / 'requirements.txt')
        if found := names_this_computer(source):
            sys.exit(f'These files name this computer or whoever uses it: {", ".join(found[:10])}. Nothing was built.')
        version = re.search(r"^VERSION = '([^']+)'", (source / 'friday' / 'outside' / 'state.py').read_text(encoding='utf-8'), re.MULTILINE)[1]
        numbers = '.'.join([*re.findall(r'\d+', version), '0', '0', '0', '0'][:4])
        subprocess.run([PACKER, '/Qp', f'/DSOURCE={source}', f'/DOUT={out}', f'/DVERSION={version}', f'/DNUMBERS={numbers}', f'/DPYTHON={PYTHON}', ROOT / 'tools' / 'setup' / 'assistant.iss'], check=True)
    made = out / 'voice-assistant-setup.exe'
    print(f'{made}\n{made.stat().st_size / 1e6:.0f} MB, version {version}{", only to try" if trial else ""}\nSHA-256: {hashlib.sha256(made.read_bytes()).hexdigest()}')


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3) or sys.argv[2:] not in ([], ['--trial']):
        sys.exit(__doc__)
    main(sys.argv[1], trial=len(sys.argv) == 3)
