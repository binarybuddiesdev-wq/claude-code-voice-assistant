"""Which version is newer, and what an offer must look like."""
import re


NEEDED = {'friday/update.pub', 'friday/run.py', 'friday/outside/swap.py', 'friday/logic/updating.py', 'friday/outside/state.py', 'requirements.txt'}


def number(version):
    """For comparing, or None: 0.9 beta < 0.9.1 beta < 1.0 beta < 1.0."""
    found = re.fullmatch(r'([0-9]{1,3})\.([0-9]{1,3})(?:\.([0-9]{1,3}))?( beta)?', version) if isinstance(version, str) else None
    return found and (int(found[1]), int(found[2]), int(found[3] or 0), not found[4])


def fits(offer):
    try:
        files, archives = offer['files'], offer['archives']
        return bool(number(offer['version'])) and all(isinstance(line, str) for line in offer['news']) and all(type(part) is int for part in offer['python']) \
            and set(archives) == {'program', 'models'} and all(_print(one['sha256']) and type(one['size']) is int for one in archives.values()) \
            and NEEDED <= set(files) and len({name.lower() for name in files}) == len(files) and all(inside(name) and _print(files[name]) for name in files)
    except (KeyError, TypeError, AttributeError):
        return False


def _print(value):
    return isinstance(value, str) and bool(re.fullmatch('[0-9a-f]{64}', value))


def inside(name):
    """Whether this is a file of the program, in this folder, and not in a part of it that is yours."""
    parts = name.split('/')
    if not all(re.fullmatch(r'[A-Za-z0-9_.-]*[A-Za-z0-9_-]', part) and not re.match(r'(con|prn|aux|nul|com[0-9]|lpt[0-9])(\.|$)', part, re.IGNORECASE) for part in parts):
        return False
    return parts[0].lower() not in ('venv', 'python', '.git', '.update') and not (parts[0].lower() == '.claude' and parts[1:2] != ['skills'] and name != '.claude/claude-security-guidance.md')
