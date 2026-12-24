"""What was finished each day: the spoken lines of Claude's answers, so that you can ask "what did we finish today?".
Kept on this computer for a week. Standard library only: the hook writes it."""
import re
from datetime import date, timedelta
from pathlib import Path

from friday.heard import clean
from friday.state import HOME, patiently

FOLDER = HOME / 'days'
KEEP, LONGEST = 7, 400


def note(text, project, clock):
    """`clock` is a time.localtime()."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    today = date(*clock[:3])
    line = f'{clock.tm_hour:02}:{clock.tm_min:02} [{clean(Path(project).name) or "?"}] {clean(text, LONGEST)}\n'

    def write():
        with (FOLDER / f'{today}.txt').open('a', encoding='utf-8') as file:
            file.write(line)
    patiently(write)
    for old in _files():
        if old.stem <= str(today - timedelta(days=KEEP)):
            patiently(old.unlink, missing_ok=True)


def _files():
    return sorted(file for file in FOLDER.glob('*.txt') if re.fullmatch(r'\d{4}-\d\d-\d\d', file.stem))


def finished(which='today', today=None):
    """[(day, lines)] for 'today', 'yesterday' or 'week'."""
    today = today or date.today()
    wanted = {'today': [today], 'yesterday': [today - timedelta(days=1)], 'week': [today - timedelta(days=ago) for ago in range(KEEP)]}[which]
    days = {str(day) for day in wanted}
    return [(file.stem, file.read_text(encoding='utf-8', errors='replace').splitlines()) for file in _files() if file.stem in days]


def forget():
    for file in _files():
        patiently(file.unlink, missing_ok=True)
