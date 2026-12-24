"""Starts one part of the assistant: run.py <part> [arguments]. Always used with `python -I`: then nothing is loaded from the folder you
happen to be in, so a project that contains, say, its own json.py cannot run code inside the assistant."""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.argv = sys.argv[1:]
runpy.run_module('friday.__main__' if sys.argv[0] == 'command' else f'friday.{sys.argv[0]}', run_name='__main__')
