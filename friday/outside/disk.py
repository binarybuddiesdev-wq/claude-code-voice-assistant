"""Where a path really leads, for the rules about what may be allowed by voice (rules/permission.py): they decide, this only looks."""
from pathlib import Path

from friday.outside.state import ROOT

OWN = str(ROOT)   # the assistant's own program


def real(path, folder):
    """Where it leads in the end, through links and short names. An error when that cannot be known."""
    return str(Path(folder, path).resolve())


def inside(path, folder, itself=False):
    """Whether it lies in this folder, which must be one for a project: not a drive, and not one that holds everything of yours."""
    try:
        target, home, yours = Path(folder, path).resolve(), Path(folder).resolve(), Path.home().resolve()
    except (OSError, ValueError):
        return False
    return (itself and target == home or home in target.parents) and home != yours and home not in yours.parents and home.parent != home


def is_real(folder):
    """Whether this is the folder itself, not reached through a link or a short name: only then is it sure where a step back with .. leads."""
    return Path(folder).resolve() == Path(folder)


def is_folder(path):
    return Path(path).is_dir()


def is_file(path, folder):
    return Path(folder, path).is_file()


def joined(path, folder):
    return str(Path(folder, path))
