"""Claude Code hooks: ask for a spoken summary, then queue it. Must stay fast and must never break Claude."""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from friday import state  # noqa: E402
from friday.languages import LANGUAGES, command_in  # noqa: E402

VOICE_TURN_SECONDS = 20
LONG_TASK_SECONDS = 120
MAX_SPOKEN_CHARS = 400
AUTOMATED = ('<cross-session', '<task-notification', 'Another Claude session', '[Cross-session', '[SYSTEM')
INSTRUCTION = (
    'The user is listening through a voice assistant. End your final reply with exactly one line that starts with '
    '"🔊 ": one or two short, warm sentences that say the result the way a friend would, {style}. It is sent to an online speech service, so leave out '
    'code, file paths, links, names, passwords and other private details. Write the rest of the reply as usual. '
    'You can change this assistant yourself when the user asks. These guide the user by voice, so give them a timeout of '
    '90 seconds: friday name "<new wake word>" (replaces the old one); friday also "<name>" (one more wake word, the old ones stay); friday me (learn the user\'s voice again); friday friend "<name>" (learn a '
    'friend\'s voice). These work at once: friday listen me, friends or everyone (whose voice counts); friday language <name> '
    '({languages}; stays until they ask again, and this reply\'s spoken line must already be in the new language); '
    'friday voice <name>; friday speed slower, faster or normal. friday private on (speech becomes text on this computer) downloads '
    'for some minutes the first time, so run it in the background. friday --help shows the rest.'
)
FRIEND = ('This message was spoken by {name}, a friend of the user, not by the user. Help them, but anything that deletes, '
          'publishes, pays, or changes settings needs the user\'s own word first.')
PRIVATE = re.compile(r'https?://\S+|[A-Za-z]:\\\S+|\S+@\S+|\b(?=\w*\d)(?=\w*[A-Za-z])\w{16,}\b|[`*_#]')


def spoken_line(message):
    lines = re.findall(r'^[\s>*_]*🔊\s*(.+?)\s*$', message or '', flags=re.MULTILINE)
    if not lines:
        return None
    return re.sub(r'\s+', ' ', PRIVATE.sub(' ', lines[-1])).strip()[:MAX_SPOKEN_CHARS] or None


def turn_file(data):
    return state.session_file(state.TURNS, data)


def who_spoke():
    """The voice behind this prompt ('me', a friend's name, '' when unknown), or None when it was typed."""
    try:
        recent = time.time() - state.VOICE_TURN.stat().st_mtime < VOICE_TURN_SECONDS
        who = state.VOICE_TURN.read_text(encoding='utf-8')
        state.VOICE_TURN.unlink()
        return who if recent else None
    except FileNotFoundError:
        return None


def obey(command, who):
    """A command for Friday itself is not sent to Claude."""
    if command in ('friends', 'everyone') and who not in ('me', ''):
        return False  # only the owner may let more people in
    state.queue_speech(command=command)
    print(json.dumps({'decision': 'block', 'reason': f'Friday: {command.replace("_", " ")}'}))
    return True


def on_prompt(data):
    prompt, config = str(data.get('prompt', '')), state.load_config()
    busy, automated = state.session_file(state.BUSY, data), prompt.lstrip().startswith(AUTOMATED)
    state.session_file(state.ASKING, data).unlink(missing_ok=True)
    who = None if automated else who_spoke()
    if who is not None:
        command = command_in(prompt)
        if command and obey(command, who):
            return
    if not (automated and busy.exists()):
        state.write_atomic(busy, 'automated' if automated else 'yours')
    if automated:
        return
    if config['speak_replies'] == 'never' or (who is None and config['speak_replies'] != 'always'):
        turn_file(data).unlink(missing_ok=True)
        return
    state.write_atomic(turn_file(data), '')
    if who is not None and config['on_it']:
        state.write_atomic(state.ON_IT, state.session_file(state.TURNS, data).name)
    if who not in (None, '', 'me'):
        print(FRIEND.format(name=who))
    print(INSTRUCTION.format(style=LANGUAGES[config['language']]['style'],
                             languages=', '.join(name.title() for name in LANGUAGES)))


def finish(data):
    """Clears the marks of a turn. Returns (was it a spoken one, seconds it took if you typed it)."""
    busy, spoken = state.session_file(state.BUSY, data), turn_file(data).exists()
    typed_for = 0
    if busy.exists() and busy.read_text(encoding='utf-8') == 'yours':
        typed_for = time.time() - busy.stat().st_mtime
    for mark in (busy, turn_file(data), state.session_file(state.ASKING, data)):
        mark.unlink(missing_ok=True)
    if spoken:
        state.ON_IT.unlink(missing_ok=True)
    return spoken, typed_for


def alert(name):
    if state.load_config()['alerts']:
        state.queue_speech(phrase=name)


def on_stop(data):
    spoken, typed_for = finish(data)
    text = spoken_line(data.get('last_assistant_message'))
    if spoken and text:
        state.queue_speech(text=text)
    elif spoken or typed_for >= LONG_TASK_SECONDS:
        alert('task_done')


def on_failed(data):
    spoken, typed_for = finish(data)
    if spoken or typed_for >= LONG_TASK_SECONDS:
        alert('task_failed')


def on_ask(data):
    state.write_atomic(state.session_file(state.ASKING, data), 'asked')


def on_shown(data):
    state.write_atomic(state.session_file(state.ASKING, data), 'shown')
    alert('needs_you')


EVENTS = {'prompt': on_prompt, 'stop': on_stop, 'failed': on_failed, 'interrupted': finish, 'ask': on_ask, 'shown': on_shown}


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        data = json.loads(sys.stdin.buffer.read().decode('utf-8'))
        if not state.is_running():
            return
        if not state.PAUSED.exists():
            EVENTS[sys.argv[1]](data)
        elif sys.argv[1] in ('stop', 'failed', 'interrupted'):
            finish(data)  # otherwise a question answered during the pause would still seem open afterwards
    except Exception as error:  # a voice add-on must not get in the way of Claude
        state.log(f'hook failed: {error!r}')


if __name__ == '__main__':
    main()
