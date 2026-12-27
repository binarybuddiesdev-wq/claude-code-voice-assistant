"""Which permission questions may be answered by voice. Everything not recognised here stays on the keyboard.

It only decides. Where a path leads in the end tells `disk`, see outside/disk.py."""
import re

LOOK, OUTSIDE, SEARCH, EDIT, RUN = 'may_look', 'may_look_outside', 'may_search', 'may_edit', 'may_run'   # names of the spoken questions, see languages.py
SECRET = re.compile(r'(^|[\s\\/._-])(env|secrets?|credentials?|creds?|kubeconfig|passwords?|passwd|tokens?|(api|secret|private|access)?keys?|key4|logins|mnemonic|seed[_-]?phrase|(2fa|otp|totp)([_-]?(codes?|backup))?|id_[a-z0-9]+|npmrc|pypirc|netrc|pgpass|htpasswd|tfstate|tfvars|'
                    r'[a-z]*_history|service[_-]?account\w*|cookies|wallet|(login|web) data|local state|firebase-adminsdk[\w-]*|google-services|(1password|bitwarden|lastpass|keepass)\w*|envrc|[a-z]*api_?keys?|vault[_-]?pass|s3cfg|boto|yarnrc|bearer|(recovery|backup)[_-]?codes?)\d*([\s\\/.:_~-]|$)'
                    r'|(^|[\s\\/])(\.git[\\/]config|\.my\.cnf|auth\.json|wp-config\.php)|(^|[\s\\/])(\.(dev\.vars|databrickscfg|docker(cfg|configjson)|terraformrc|mylogin\.cnf)|(rclone|wg\d*|pip)\.conf|pip\.ini|nuget\.config|(local|production)_settings\.py|appsettings(\.\w+)*\.json|application(-\w+)?\.(properties|ya?ml)|\.m2[\\/]settings\.xml|gradle\.properties|profiles\.ya?ml)([.~]|$)'
                    r'|(^|[\s\\/])(\.(sentryclirc|psqlrc|wgetrc|curlrc|condarc|flyrc|ftpconfig|remote-sync\.json|esmtprc|msmtprc|fetchmailrc|muttrc|mongorc\.js|gitcredentials)|(web(\.\w+)*|connectionstrings)\.config|(local\.settings|connectionstrings|ormconfig|oauth2?|sftp|ftpconfig|sftp-config|robomongo)\.json|'
                    r'(sentry|keystore|signing)\.properties|(database|ngrok)\.ya?ml|localsettings\.php|config\.inc\.php|msal\w*cache\.\w+|(filezilla|sitemanager|recentservers|webservers|datasources(\.local)?)\.xml|(jwt|pass|private)\.txt)([.~]|$)'
                    r'|\.(pem|pfx|p12|pkcs12|p8|key|keytab|keychain(-db)?|kdbx|jks|keystore|ppk|ovpn|gpg|asc)((\.(bak|old|orig|save|copy|\d+))|~)?$|[\\/](\.(ssh|aws|azure|gnupg|kube|docker|claude|codex|gemini|friday-voice|envs|password-store|snowflake|dbt|netlify|dbeaver|ngrok2)|gcloud|github cli|\.config[\\/](gh|op|rclone))([\\/]|$)', re.IGNORECASE)
# A change to one of these changes what later runs by itself.
SETS_UP = re.compile(r'(^|[\\/])(\.git|\.gitattributes|\.gitmodules|\.gitconfig|\.claude|\.cursor|\.windsurf|\.[a-z]+rules|\.[a-z]+rc(\.\w+)*|\.(bash_)?profile|pyproject\.toml|setup\.(py|cfg)|tox\.ini|pytest\.ini|'
                     r'noxfile\.py|(site|user)customize\.py|conftest\.py|build\.rs|cargo\.toml|\.cargo|(agents?|gemini|claude|skill|warp|qwen|crush|codex|jules)(\.\w+)?\.md|copilot-instructions\.md|[^\\/]*\.instructions\.md|(manage|tasks|fabfile|dodo|build|wsgi|asgi)\.py|[^\\/]*(requirements|constraints)[^\\/]*\.txt|(requirements|constraints)[\\/].*\.txt|(hatch_build|conanfile|sconstruct|sconscript|wscript|pavement)\.py|(rake|gem|fast|brew|pod|cap)file\.rb|extconf\.rb|((pre|post)?install|setup)\.[cm]?[jt]s|vitest\.workspace\.\w+|(setup-?tests?|(test|global)-?(setup|teardown))\.[cm]?[jt]sx?|dangerfile(\.\w+)+|(gunicorn(_?conf\w*)?|celeryconfig|locustfile)\.py|(conventions|copilot|rules)\.md|(commands|agents|hooks)[\\/].*\.md|hooks[\\/][^\\/]*\.py|package\.swift|mix\.exs|(knexfile|webpack[^\\/]*)\.\w+|\.github|\.circleci|\.gitlab-ci\.yml|jenkinsfile|\.husky|'
                     r'\.pre-commit-config\.ya?ml|\.vscode|\.idea|\.devcontainer|\.mcp\.json|package\.json|\.pnpmfile\.cjs|pnpm-workspace\.yaml|(gnu)?makefile|justfile|taskfile\.ya?ml|rakefile|gemfile|'
                     r'(gulp|grunt|jake)file(\.\w+)+|conf\.py|build\.zig|vagrantfile|dockerfile(\.\w+)?|(docker-)?compose(\.\w+)*\.ya?ml|gradlew|pom\.xml|cmakelists\.txt)([\\/]|$)'
                     r'|\.(cmd|bat|ps1|psm1|vbs|vbe|jse|wsf|wsh|hta|sh|exe|com|msi|dll|pyd|pyw|pth|reg|lnk|url|scr|[a-z]*proj|props|targets|gradle(\.kts)?|mk|cmake)$|\.(config|conf|setup)(\.\w+)+$', re.IGNORECASE)
# Only what is written to be read or worked on. Everything else, such as .yml, .toml, .json, .jar or no ending at all, may be a setting of a tool or a program.
SOURCE = re.compile(r'\.(py|[cm]?[jt]sx?|css|s[ac]ss|less|html?|vue|svelte|astro|mdx?|rst|txt|tex|csv|tsv|sql|graphql|proto|java|kt|scala|groovy|go|rs|c|h|cc|cpp|hpp|cs|fs|vb|swift|m|mm|rb|php|pl|lua|r|jl|'
                    r'dart|exs?|erl|hs|clj|elm|zig|nim|sol)$', re.IGNORECASE)
# Outside the project nothing is known about the files, and no list of secret names is complete. So only what people write to be read or looked at, and nothing out of the folders in which programs keep their own.
FOR_READING = re.compile(SOURCE.pattern + r'|\.(log|pdf|png|jpe?g|gif|webp|bmp|docx?|xlsx?|pptx?)$', re.IGNORECASE)
OF_PROGRAMS = re.compile(r'[\\/](\.|AppData([\\/](?!Local[\\/]Temp([\\/]|$))|$)|ProgramData([\\/]|$))', re.IGNORECASE)
HIDDEN = re.compile(r'(^|[\\/])\.')   # settings of tools: .vscode, .travis.yml, .zshenv
ELSEWHERE = re.compile(r'\.\.|(^|[{,])[\\/~]|[A-Za-z]:')   # a search pattern that leaves the project
# Other ways to write a path, which could hide one of the above: PACKAG~1.JSO, package.json::$DATA, 'package.json.'
DISGUISED = re.compile(r'~\d|:.*:|^..+:|[. ]([\\/]|$)')
NETWORK = re.compile(r'(^|[\s=:])[\\/]{2}')   # another computer; opening it hands over your Windows login
PLAIN = re.compile(r'[\w\s./\\:@=+,-]+')   # no quotes, pipes, redirections, variables or second commands
DRIVE = re.compile(r'(?<!\S)[A-Za-z]:(?=[\\/])')   # the only good use of a colon; env: and HKCU: are not folders, and x.txt:y is a hidden part of a file
# Where Bash on Windows opens another file than the one that was looked at here: it drops each backslash (.e\nv is .env), /c/x is its own way to write C:/x, and out of a linked folder .. leads to the other side of the link.
ONLY_BASH = re.compile(r'\\|(^|\s)/|(^|\s)(\.{1,2}/+)*(?!\.{1,2}(/|\s|$))[^\s/]\S*/\.\.(/|\s|$)')
OUT = re.compile(r'\.\.|\s[\\/]|\s~|\w:')   # leaves the project's folder
LOOKING = (
    re.compile(r'git branch|git (status|log)( (--(stat|oneline|name-only|cached|staged|short|shortstat|all)|-\d+|[\w./][\w./-]*))*'),
    # Only the names of the changed files. Without that, and with `git show` always, it prints lines out of any file in git, a secret one included.
    re.compile(r'git diff(?=.* --(stat|shortstat|name-only)( |$))( (--(stat|shortstat|name-only|cached|staged)|[\w./][\w./-]*))*'),
    re.compile(r'(ls|dir|pwd|wc|head|tail|cat|type|du|Get-ChildItem|Get-Content|Get-Location)( [\w./\\:-]+)*'),
)
_ARGUMENTS = r'( (-[vqxs]+|--lf|--ff|(?!-|[\\/]|\S*\.\.)[\w./\\-]+))*'   # only tests of this project, no other settings
RUNNING = (
    re.compile(r'(npm|pnpm|yarn)( run)? (test|lint|build|typecheck|type-check|format:check)'),
    re.compile(r'(python|py) -m (pytest|unittest)' + _ARGUMENTS), re.compile(r'pytest' + _ARGUMENTS),
    re.compile(r'(cargo|go|dotnet) (test|build)'),
)


def _search(tool, details, path, folder, disk):
    """Names of files, or lines of one file. Lines out of a whole folder could show anything in it, so they stay on the keyboard, and so does every place outside."""
    if not folder or not disk.inside(path or '.', folder, itself=True) or ELSEWHERE.search(str(details.get('glob', ''))) or tool == 'Glob' and ELSEWHERE.search(str(details.get('pattern', ''))):
        return None
    if tool == 'Grep' and path and disk.is_file(path, folder):
        return LOOK
    return SEARCH if tool == 'Glob' or details.get('output_mode', 'files_with_matches') in ('files_with_matches', 'count') else None


def _change(path, folder, disk):
    """A file of this project that is only source or text."""
    names = path, disk.real(path, folder)
    if any(SECRET.search(name) or SETS_UP.search(name) or not SOURCE.search(name) for name in names):
        return None
    return None if HIDDEN.search(names[1][len(disk.real('.', folder)):]) else EDIT


def _outside(real, disk):
    """OUTSIDE for a folder, or a file that is written to be read; None for the rest."""
    return OUTSIDE if not OF_PROGRAMS.search(real) and (disk.is_folder(real) or FOR_READING.search(real)) else None


def _look(command, folder, disk):
    """A command that only shows something: where every part of it leads in the end counts, not only how it is written."""
    outside = bool(OUT.search(command))
    for word in command.split()[1:]:
        if not word.startswith('-'):
            inside, real = disk.inside(word, folder, itself=True), disk.real(word, folder)
            shown = real[len(disk.real('.', folder)):] if inside else real   # the project's own folder may have any name
            if SECRET.search(shown) or NETWORK.search(shown):
                return None
            if not inside and not _outside(real, disk):
                return None
            outside |= not inside
    return OUTSIDE if outside else LOOK


def _reading(tool, details, folder, disk):
    path = _path(details)
    everything = ' '.join(str(details.get(part, '')) for part in ('pattern', 'glob')) + ' ' + path
    if NETWORK.search(everything) or SECRET.search(everything) or ':' in path[2:]:
        return None
    real = disk.real(path, folder)
    if SECRET.search(real) or NETWORK.search(real):
        return None
    if tool != 'Read':
        return _search(tool, details, path, folder, disk)
    if not path:
        return None
    return LOOK if folder and disk.inside(path, folder, itself=True) else _outside(real, disk)


def _changing(_tool, details, folder, disk):
    path = _path(details)
    if not path or not folder or NETWORK.search(path) or not disk.inside(path, folder) or DISGUISED.search(path[2:] if path[1:2] == ':' else path):
        return None
    if disk.inside(disk.joined(path, folder), disk.OWN):   # the assistant's own program: a spoken yes must not change what a spoken yes may do
        return None
    return _change(path, folder, disk)


def _running(tool, details, folder, disk):
    command = str(details.get('command', '')).strip()
    if tool == 'Bash' and (ONLY_BASH.search(command) or '..' in command and not disk.is_real(folder)):
        return None
    if not PLAIN.fullmatch(command) or '\n' in command or SECRET.search(command) or NETWORK.search(command) or details.get('dangerouslyDisableSandbox'):
        return None
    if any(way.fullmatch(command) for way in LOOKING):
        return None if ':' in DRIVE.sub('', command) else _look(command, folder, disk)
    return RUN if any(way.fullmatch(command) for way in RUNNING) else None


def _path(details):
    return str(details.get('file_path') or details.get('notebook_path') or details.get('path') or '')


# A tool that is not here is never asked about aloud.
RULES = {**dict.fromkeys(('Read', 'Glob', 'Grep'), _reading), **dict.fromkeys(('Edit', 'Write', 'NotebookEdit'), _changing), **dict.fromkeys(('Bash', 'PowerShell'), _running)}


def question_for(tool, details, folder, disk):
    """The question to ask aloud, or None when this must be answered on the keyboard."""
    try:
        return RULES[tool](tool, details, folder, disk) if tool in RULES else None
    except (OSError, ValueError):   # nobody knows where this path leads
        return None
