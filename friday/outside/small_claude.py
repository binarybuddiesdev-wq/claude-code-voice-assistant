"""Asks a small, quick Claude something: the program of Claude Code that you have, once, without your settings, and without tools unless they are named."""
import json
import os
import queue
import re
import subprocess
import threading
import time
from pathlib import Path

MODEL = 'sonnet'   # measured with 70 messages in three languages: nothing to the wrong place, as quick as the smaller one, and better company


def claude():
    """The program that Claude Code itself runs as, or None."""
    given = os.environ.get('CLAUDE_CODE_EXECPATH')
    program = Path(given) if given else Path.home() / '.local' / 'bin' / 'claude.exe'
    return program if program.name.lower() == 'claude.exe' and program.is_absolute() and program.is_file() else None


def environment():
    """As if you had started it yourself, not a part of the window it was called from."""
    ours = re.compile(r'CLAUDECODE|CLAUDE_(PID|EFFORT|PROJECT_DIR|ENV_FILE)|CLAUDE_CODE_(ENTRYPOINT|EXECPATH|CHILD_\w+|MESSAGING_\w+|SESSION_\w+|STARTER_\w+|SSE_PORT)')
    return {name: value for name, value in os.environ.items() if not ours.fullmatch(name)}


def ask(program, rules, text, seconds, folder, tools=''):
    """Gives the answer piece by piece. Raises when none comes in time or Claude reports a fault, such as a used-up plan."""
    folder.mkdir(parents=True, exist_ok=True)
    asked = subprocess.Popen([program, '-p', '--model', MODEL, '--effort', 'low', '--tools', tools, *(['--allowedTools', tools] if tools else []), '--permission-mode', 'dontAsk', '--strict-mcp-config', '--setting-sources', '',
                              '--no-session-persistence', '--output-format', 'stream-json', '--verbose', '--include-partial-messages', '--system-prompt', rules],
                             cwd=folder, env=environment(), encoding='utf-8', errors='replace', stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    lines = queue.Queue()

    def read():
        with asked.stdout:
            for line in asked.stdout:
                lines.put(line)
        lines.put(None)
    threading.Thread(target=read, daemon=True).start()
    until = time.monotonic() + seconds
    try:
        asked.stdin.write(text)
        asked.stdin.close()
        while (line := lines.get(timeout=max(0.01, until - time.monotonic()))) is not None:
            try:
                item = json.loads(line)
            except ValueError:
                continue
            if item.get('type') == 'stream_event':
                yield str(((item.get('event') or {}).get('delta') or {}).get('text') or '')
            elif item.get('type') == 'result':
                if item.get('is_error'):
                    raise OSError(f'Claude said {str(item.get("subtype"))[:40]}')
                return
        raise OSError('Claude ended without an answer')
    except queue.Empty:
        raise TimeoutError('no answer in time') from None
    finally:
        asked.kill()
        asked.wait()
