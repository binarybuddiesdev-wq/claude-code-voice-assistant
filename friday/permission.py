"""Which permission questions may be answered by voice. Everything not recognised here stays on the keyboard."""
import re
from pathlib import Path

LOOK, OUTSIDE, EDIT, RUN = 'may_look', 'may_look_outside', 'may_edit', 'may_run'   # names of the spoken questions, see languages.py
SECRET = re.compile(r'(^|[\s\\/._-])(env|secrets?|credentials?|passwords?|passwd|tokens?|(api|secret|private)?keys?|id_[a-z0-9]+|npmrc|netrc|pgpass|cookies|wallet|login data)([\s\\/._-]|$)'
                    r'|\.(pem|pfx|p12|key|kdbx)$|[\\/]\.(ssh|aws|azure|gnupg|kube|docker|claude|friday-voice)([\\/]|$)', re.IGNORECASE)
# A change to one of these changes what later runs by itself.
SETS_UP = re.compile(r'(^|[\\/])(\.git|\.gitattributes|\.gitmodules|\.claude|\.cursor|\.envrc|pyproject\.toml|setup\.(py|cfg)|tox\.ini|noxfile\.py|sitecustomize\.py|build\.rs|cargo\.toml|agents\.md|\.github|\.husky|\.vscode|\.idea|\.mcp\.json|package\.json|makefile|conftest\.py|claude\.md)([\\/]|$)'
                     r'|\.(cmd|bat|ps1|psm1|vbs|sh|exe|dll|pyd|pth|reg|lnk|url|scr|[a-z]*proj)$|\.config\.\w+$', re.IGNORECASE)
# Other ways to write a path, which could hide one of the above: PACKAG~1.JSO, package.json::$DATA, 'package.json.'
DISGUISED = re.compile(r'~\d|:.*:|^..+:|[. ]([\\/]|$)')
NETWORK = re.compile(r'(^|[\s=:])[\\/]{2}')   # another computer; opening it hands over your Windows login
PLAIN = re.compile(r'[\w\s./\\:@=+,-]+')   # no quotes, pipes, redirections, variables or second commands
OUT = re.compile(r'\.\.|\s[\\/]|\s~|\w:')   # leaves the project's folder
LOOKING = (
    re.compile(r'git branch|git (status|log|diff|show)( (--(stat|oneline|name-only|cached|staged|short|shortstat|all)|-\d+|[\w./][\w./-]*))*'),
    re.compile(r'(ls|dir|pwd|wc|head|tail|cat|type|du|Get-ChildItem|Get-Content|Get-Location)( [\w./\\:-]+)*'),
)
_ARGUMENTS = r'( (-[vqxs]+|--lf|--ff|(?!-|[\\/]|\S*\.\.)[\w./\\-]+))*'   # only tests of this project, no other settings
RUNNING = (
    re.compile(r'(npm|pnpm|yarn)( run)? (test|lint|build|typecheck|type-check|format:check)'),
    re.compile(r'(python|py) -m (pytest|unittest)' + _ARGUMENTS), re.compile(r'pytest' + _ARGUMENTS),
    re.compile(r'(cargo|go|dotnet) (test|build)'),
)


def _real(path, folder):
    """Where a path leads in the end, through links and short names."""
    try:
        return str(Path(folder, path).resolve())
    except (OSError, ValueError):
        return path


def _inside(path, folder, itself=False):
    try:
        target, home = Path(folder, path).resolve(), Path(folder).resolve()
    except (OSError, ValueError):
        return False
    return (itself and target == home or home in target.parents) and home != Path.home().resolve() and home.parent != home


def question_for(tool, details, folder):
    """The question to ask aloud, or None when this must be answered on the keyboard."""
    path = str(details.get('file_path') or details.get('notebook_path') or details.get('path') or '')
    if tool in ('Read', 'Glob', 'Grep'):
        everything = ' '.join(str(details.get(part, '')) for part in ('pattern', 'glob')) + ' ' + path
        if NETWORK.search(everything) or SECRET.search(everything) or SECRET.search(_real(path, folder)):
            return None
        return LOOK if not path or folder and _inside(path, folder, itself=True) else OUTSIDE
    if tool in ('Edit', 'Write', 'NotebookEdit'):
        if not path or not folder or NETWORK.search(path) or not _inside(path, folder) or DISGUISED.search(path[2:] if path[1:2] == ':' else path):
            return None
        names = path, _real(path, folder)
        return None if any(SECRET.search(name) or SETS_UP.search(name) for name in names) else EDIT
    if tool in ('Bash', 'PowerShell'):
        command = str(details.get('command', '')).strip()
        if not PLAIN.fullmatch(command) or '\n' in command or SECRET.search(command) or NETWORK.search(command) or details.get('dangerouslyDisableSandbox'):
            return None
        if any(way.fullmatch(command) for way in LOOKING):
            return OUTSIDE if OUT.search(command) else LOOK
        if any(way.fullmatch(command) for way in RUNNING):
            return RUN
    return None
