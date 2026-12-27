"""What Claude Code gets for the browser of the app: a few tools, in the way it talks to all such programs (MCP: one line of JSON for each message). Claude Code starts it with `run.py web_tools`, see claude_settings.py.
It decides nothing. Everything goes to the app, which asks you where that is needed. In a window that is not a terminal of the app it offers nothing."""
import json
import os
import sys
import threading

from friday.outside import aim, keeper, state, web_door

NUMBER = {'type': 'integer', 'description': 'The number in [ ] before it in the last browser_read'}


def _tool(name, about, looks=False, needs=(), **what):
    return {'name': name, 'description': about, 'inputSchema': {'type': 'object', 'properties': what, 'required': list(needs), 'additionalProperties': False}, 'annotations': {'readOnlyHint': looks, 'openWorldHint': True}}


TOOLS = [
    _tool('browser_open', "Open a page in the browser that is built into the user's terminal app, where the user can watch. Use it to try out what you built. Pages of this computer (localhost) open at once; the user is asked for each other website. Returns the page as text.",
          needs=['address'], address={'type': 'string', 'description': 'Such as localhost:5173 or https://example.com/page'}),
    _tool('browser_read', 'Read the open page again as text. Everything that can be clicked or filled in has a number in [ ].', looks=True),
    _tool('browser_click', 'Click something on the page. Returns the page afterwards.', needs=['number'], number=NUMBER),
    _tool('browser_type', 'Write into a field; what was in it is replaced. Fields for passwords, codes and payments are refused: ask the user to fill them in.', needs=['number', 'text'], number=NUMBER, text={'type': 'string'}, enter={'type': 'boolean', 'description': 'Press Enter afterwards'}),
    _tool('browser_press', 'Press one key, for example PageDown to scroll.', needs=['key'], key={'type': 'string', 'enum': ['Enter', 'Tab', 'Escape', 'Backspace', 'Delete', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'PageUp', 'PageDown', 'Home', 'End', 'Space']}),
    _tool('browser_look', 'Take a picture of what is visible, to check how it looks. browser_read is quicker for words.', looks=True),
    _tool('browser_problems', 'Errors and warnings of the console and failed requests since the page was opened.', looks=True),
    _tool('browser_go', 'Go back, forward, or load the page again, for example after you changed a file.', needs=['where'], where={'type': 'string', 'enum': ['back', 'forward', 'reload']}),
]
CLOSED = "The user's terminal app is closed, and the browser with it. Ask the user to open the app."
_writing = threading.Lock()


def in_the_app():
    """Whether this Claude Code runs in a terminal of the app."""
    try:
        return any(keeper.NUMBER.fullmatch(door.stem) and aim.belongs_to(door.stem, os.getpid()) for door in keeper.FOLDER.glob('*.door'))
    except OSError:
        return False


def write(message):
    with _writing:
        sys.stdout.buffer.write(json.dumps({'jsonrpc': '2.0', **message}).encode() + b'\n')
        sys.stdout.buffer.flush()


def call(number, about):
    """One tool. An error is told to Claude in words, so that it can do something else."""
    try:
        name = str(about['name'])
        if name not in {tool['name'] for tool in TOOLS}:
            raise KeyError(name)
        answer = web_door.ask(do=name.removeprefix('browser_'), pid=os.getpid(), about=about.get('arguments') or {})
    except OSError:
        answer = {'problem': CLOSED}
    except (KeyError, TypeError, AttributeError):
        answer = {'problem': 'There is no such tool.'}
    content = [{'type': 'text', 'text': str(answer.get('problem') or answer.get('text') or 'Done.')}]
    if answer.get('picture'):
        content.append({'type': 'image', 'data': answer['picture'], 'mimeType': 'image/jpeg'})
    write({'id': number, 'result': {'content': content, 'isError': 'problem' in answer}})


def cancelled():
    try:
        web_door.ask(do='cancelled', pid=os.getpid(), about={})
    except OSError:   # the app is closed, so nothing goes on there
        pass


def answer(message):
    what, number, about = message.get('method'), message.get('id'), message.get('params') or {}
    if what == 'notifications/cancelled':
        threading.Thread(target=cancelled, daemon=True).start()
    if number is None:   # only told, nothing is asked
        return
    if what == 'initialize':
        write({'id': number, 'result': {'protocolVersion': about.get('protocolVersion', '2025-06-18'), 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'browser', 'version': state.VERSION}}})
    elif what == 'tools/list':
        write({'id': number, 'result': {'tools': TOOLS if in_the_app() else []}})
    elif what == 'tools/call':
        threading.Thread(target=call, args=(number, about), daemon=True).start()   # you may be asked meanwhile, and Claude Code may give up
    elif what == 'ping':
        write({'id': number, 'result': {}})
    else:
        write({'id': number, 'error': {'code': -32601, 'message': 'not known here'}})


def main():
    for line in sys.stdin.buffer:
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if isinstance(message, dict):
            answer(message)


if __name__ == '__main__':
    main()
