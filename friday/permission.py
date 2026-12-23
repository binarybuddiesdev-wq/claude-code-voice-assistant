"""Which permission questions may be answered by voice. Everything not recognised here stays on the keyboard."""
import re
from pathlib import Path

LOOK, EDIT, RUN = 'may_look', 'may_edit', 'may_run'   # names of the spoken questions, see languages.py
SECRET = re.compile(r'(^|[\s\\/._-])(env|secrets?|credentials?|passwords?|tokens?|keys?|id_rsa|id_ed25519|npmrc|netrc|pgpass)([\s\\/._-]|$)'
                    r'|\.(pem|pfx|p12|key|kdbx)$|[\\/]\.(ssh|aws|azure|gnupg|kube|docker)([\\/]|$)', re.IGNORECASE)
# A change to one of these changes what later runs by itself.
SETS_UP = re.compile(r'(^|[\\/])(\.git|\.claude|\.github|\.husky|\.vscode|\.idea|\.mcp\.json|package\.json|makefile|conftest\.py|claude\.md)([\\/]|$)'
                     r'|\.(cmd|bat|ps1|sh|exe|dll|reg|lnk)$|\.config\.\w+$', re.IGNORECASE)
PLAIN = re.compile(r'[\w\s./\\:@=+,-]+')   # no quotes, pipes, redirections, variables or second commands
LOOKING = (
    re.compile(r'git branch|git (status|log|diff|show)( (--(stat|oneline|name-only|cached|staged|short|shortstat|all)|-\d+|[\w./][\w./-]*))*'),
    re.compile(r'(ls|dir|pwd|wc|head|tail|cat|type|du|Get-ChildItem|Get-Content|Get-Location)( [\w./\\:-]+)*'),
)
RUNNING = (
    re.compile(r'(npm|pnpm|yarn)( run)? (test|lint|build|typecheck|type-check|format:check)'),
    re.compile(r'(python|py) -m (pytest|unittest)( [\w./\\-]+)*'), re.compile(r'pytest( [\w./\\-]+)*'),
    re.compile(r'(cargo|go|dotnet) (test|build)'),
)


def _inside(path, folder):
    try:
        target, home = Path(folder, path).resolve(), Path(folder).resolve()
    except (OSError, ValueError):
        return False
    return target != home and home in target.parents and home != Path.home().resolve() and home.parent != home


def question_for(tool, details, folder):
    """The question to ask aloud, or None when this must be answered on the keyboard."""
    path = str(details.get('file_path') or details.get('notebook_path') or details.get('path') or '')
    if tool in ('Read', 'Glob', 'Grep'):
        everything = ' '.join(str(details.get(part, '')) for part in ('pattern', 'glob')) + ' ' + path
        return None if SECRET.search(path) or SECRET.search(everything) or path.startswith(('\\\\', '//')) else LOOK
    if tool in ('Edit', 'Write', 'NotebookEdit'):
        return EDIT if path and folder and _inside(path, folder) and not SECRET.search(path) and not SETS_UP.search(path) else None
    if tool in ('Bash', 'PowerShell'):
        command = str(details.get('command', '')).strip()
        if not PLAIN.fullmatch(command) or '\n' in command or SECRET.search(command) or details.get('dangerouslyDisableSandbox'):
            return None
        if any(way.fullmatch(command) for way in LOOKING):
            return LOOK
        if any(way.fullmatch(command) for way in RUNNING):
            return RUN
    return None
