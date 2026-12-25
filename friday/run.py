"""Starts one part of the assistant: run.py <part> [arguments]. Always used with `python -I`: then nothing is loaded from the folder you
happen to be in, so a project that contains, say, its own json.py cannot run code inside the assistant."""
import os
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.argv = sys.argv[1:]
# Before numpy is loaded. Its sums here are small, and shared among all processors they take longer: 48 instead of 27 milliseconds for the end of a sentence, and five times the work.
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
runpy.run_module('friday.__main__' if sys.argv[0] == 'command' else f'friday.{sys.argv[0]}', run_name='__main__')
