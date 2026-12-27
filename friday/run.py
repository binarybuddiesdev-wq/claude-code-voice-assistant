"""Starts one part of the assistant: run.py <part> [arguments]. Always used with `python -I`: then nothing is loaded from the folder you
happen to be in, so a project that contains, say, its own json.py cannot run code inside the assistant."""
import os
import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if (ROOT / '.update' / 'swapping').exists():   # new and old files are mixed: an update is at work for this second, or the computer stopped in the middle of one. swap.py waits for the first and puts the second right
    subprocess.Popen([Path(sys._base_executable).with_name('python.exe'), '-I', '-X', 'utf8', ROOT / '.update' / 'swap.py', ROOT / '.update' / 'job.json', 'back'], cwd=ROOT.parent, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    if sys.argv[1:] in (['command', 'off'], ['command', 'pause']):   # the command cannot start now, but what you want counts
        Path(os.environ.get('FRIDAY_HOME') or Path.home() / '.friday-voice', 'on-after-update').unlink(missing_ok=True)
        sys.exit('An update is being finished. The assistant stays off after it.')
    sys.exit('An update is being finished. Try again in a minute.')
sys.path.insert(0, str(ROOT))
sys.argv = sys.argv[1:]
# Before numpy is loaded. Its sums here are small, and shared among all processors they take longer: 48 instead of 27 milliseconds for the end of a sentence, and five times the work.
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
PARTS = {'command': 'friday.__main__', 'app': 'friday.ui.app', **{part: f'friday.outside.{part}' for part in ('box', 'keeper', 'shim', 'web_tools')}, **{part: f'friday.logic.{part}' for part in ('listener', 'notes', 'projects', 'small_talk', 'updating')}}
runpy.run_module(PARTS[sys.argv[0]], run_name='__main__')
