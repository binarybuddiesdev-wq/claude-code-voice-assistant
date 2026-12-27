"""What happens with each prompt, answer and question of Claude Code: it asks for a spoken line, then has it spoken. Must stay fast and must never break Claude. Standard library only.

friday/hook.py is what Claude Code starts, and hands everything on to `answer`. What is told here (`tell`) goes to Claude."""
import json
import os
import re
import time

from friday.logic import extras, telling
from friday.logic.channel import tell
from friday.logic.telling import MOST_CHARS, VOICE_TURN_SECONDS
from friday.outside import state
from friday.rules import settings
from friday.rules.languages import command_in
from friday.rules.spoken import spoken_line
from friday.rules.whose import certainly_you, FRIEND, FROM_ELSEWHERE, is_answered_aloud, NOT_KNOWN, person, several

LONG_TASK_SECONDS = 120
LOST_SECONDS = 60     # a spoken message that Claude Code took too late looks like a typed one
ANSWER_SECONDS = 25   # for asking aloud and for your answer; less than the time limit in claude_settings.py
HANDED_SECONDS = 600   # from another window until it is here; it waits there while Claude works
NOT_WHOLE = 'Your words from the other window did not arrive whole, so they were not used'
WAIT_FOR_WHO = 5   # seconds


def who_said_what(patience=WAIT_FOR_WHO):
    """What group.py found out about this message: {'group': ..., 'turns': [...]}, or {}. Without `turns` it is not known who spoke: the result is late or damaged."""
    until = time.monotonic() + patience
    try:
        while 'turns' not in (found := json.loads(state.patiently(state.WHO_SAID.read_text, encoding='utf-8'))) and time.monotonic() < until:
            time.sleep(0.03)
        state.remove(state.WHO_SAID)
        return found
    except FileNotFoundError:   # nothing was looked at
        return {}
    except (OSError, ValueError):
        return {'damaged': True}


def turn_file(data):
    return state.session_file(state.TURNS, data)


def who_spoke():
    """The voice behind this prompt ('me', a friend's name, '' when unknown), or None when it was typed."""
    try:
        recent = time.time() - state.VOICE_TURN.stat().st_mtime < VOICE_TURN_SECONDS
        who = state.patiently(state.VOICE_TURN.read_text, encoding='utf-8')
        state.remove(state.VOICE_TURN)
    except FileNotFoundError:
        return None
    if not recent:
        state.write_atomic(state.VOICE_LOST, '')
    return who if recent else None


def handed_over(data):
    """Whether you said this in another window, and projects.py wrote it here. Its mark names this conversation and the very words, so nothing else can take it. None: these are the words, but some are missing.
    A text window can lose Telugu letters, and projects.py cannot see whether only its picture did; a \"don't\" may be among them."""
    mark = state.session_file(state.HANDED, data)
    try:
        given = json.loads(state.patiently(mark.read_text, encoding='utf-8'))
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        given = None
    if not isinstance(given, dict) or not isinstance(given.get('at'), (int, float)) or not isinstance(given.get('text'), str) or not 0 <= time.time() - given['at'] < HANDED_SECONDS:
        return False
    came = ' '.join(str(data.get('prompt', '')).split())
    if came != given['text']:
        from friday.outside import box
        if not box.is_all_of(box.pieces(came), given['text']):   # something else came first; the mark waits for its own message
            return False
    state.remove(mark)
    return True if came == given['text'] else None


def perhaps_spoken():
    """Whether a spoken message got lost just before. Then this one may be it, and it is not known whose words it has."""
    try:
        return time.time() - state.VOICE_LOST.stat().st_mtime < LOST_SECONDS
    except FileNotFoundError:
        return False


def keep_from_claude(why, prompt):
    """This message does not reach Claude Code, and its work goes on. It would put the text back into its input box, so that is emptied."""
    from friday.outside import box, window   # what only some events need is loaded there: it would cost every prompt some milliseconds
    name = state.load_config()['wake_phrase']
    tell(json.dumps({'decision': 'block', 'reason': f'{name}: {why}', 'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'suppressOriginalPrompt': True}}, ensure_ascii=False))
    try:
        box.clean_up(window.claude_above(os.getppid()), prompt)
    except Exception as error:   # one more word after the answer above would make it unreadable, and Claude Code would get the message after all
        state.log(f'could not empty the input box: {error!r}')


def obey(command, who, data):
    """A command for the assistant itself is not sent to Claude."""
    if command in ('friends', 'everyone', 'group', 'off', 'cancel') and who not in ('me', ''):
        return False  # only the owner may let more people in, switch it off or stop the work
    if command == 'cancel':
        working = state.session_file(state.BUSY, data).exists()
        finish(data)   # no spoken answer will follow
        state.queue_speech(command=command, working=working)
    else:
        state.queue_speech(command=command)
    keep_from_claude(command.replace('_', ' '), str(data.get('prompt', '')))
    return True


def started(data):
    """Where the conversation file stood when this turn began, for the news during long work."""
    path = str(data.get('transcript_path') or '')
    try:
        return {'transcript': path, 'size': os.path.getsize(path), 'at': time.time()}
    except OSError:
        return {}


def from_a_program():
    """A program has started this Claude, such as `claude -p` in a script. You speak only to a window."""
    return os.environ.get('CLAUDE_CODE_ENTRYPOINT', '').startswith('sdk')


def answered_here(data, moment):
    """What you said to the assistant itself, or what one of its parts answers. The rest is for Claude Code."""
    command = command_in(moment.prompt, [moment.config['wake_phrase'], *moment.config['also_called']])
    doubtful = command == 'cancel' and extras.first('was_last', moment)   # "never mind" may be meant for the small talk, and must not stop Claude's work then
    if command and not doubtful:
        return obey(command, moment.who, data)
    if answered := extras.first('take', moment):
        keep_from_claude(answered, moment.prompt)
        return True
    return bool(doubtful) and obey(command, moment.who, data)


def understood(data, automated):
    """(this message with all that is known about it, the words for Claude when somebody else may have spoken in it)"""
    began, prompt, config = time.monotonic(), str(data.get('prompt', '')), state.load_config()
    not_spoken = automated or from_a_program()   # it must not take the mark of what you or a friend said to another window at this moment
    handed = not not_spoken and handed_over(data)
    who = None if not_spoken else 'me' if handed else who_spoke()
    found = {'group': config['group'], **who_said_what()} if who is not None and not handed else {}
    others = several(found) or (NOT_KNOWN if 'turns' not in found and len(found) > 1 else '')   # late or damaged: somebody else may have spoken, too
    if others and found.get('group'):
        who = 'a group'   # nobody's word counts as yours
    moment = telling.Moment(prompt, state.session_file(state.TURNS, data).name, config, who, bool(handed) or certainly_you(who, others, config['group'], from_a_program(), (state.HOME / 'voiceprint.npy').exists()) and not perhaps_spoken(), str(data.get('cwd') or ''),
                            '' if not_spoken else telling.signs_of_the_moment(), began)
    moment.transcript, moment.by_program, moment.handed, moment.damaged = str(data.get('transcript_path') or ''), not_spoken, bool(handed), handed is None
    if handed:
        moment.add.append(FROM_ELSEWHERE)
    moment.beside = bool(others) and not found['group'] and who == 'me' and not perhaps_spoken()
    return moment, others


def mark_work(busy, spoken, automated, config):
    """Claude Code has this message now. Returns whether it was still at work on another one."""
    going_on = busy.exists()
    if going_on and spoken and config['send_now']:
        state.write_atomic(state.SEND_NOW, '')
    if not (automated and going_on):
        state.write_atomic(busy, 'automated' if automated else 'yours')
    return going_on


def tell_who(who, others):
    """Also when nothing is spoken: whose word it is always counts."""
    if others:
        tell(others)
    elif who not in (None, '', 'me'):
        tell(FRIEND.format(name=person(who)))


def on_prompt(data):
    automated = str(data.get('prompt', '')).lstrip().startswith(state.AUTOMATED)
    at_work = state.session_file(state.BUSY, data).exists()   # then it waited in the queue, or goes into the work
    (state.lose_question if automated or at_work else state.no_question)(state.session_file(state.ASKING, data))
    moment, others = understood(data, automated)
    who, config, turn = moment.who, moment.config, turn_file(data)
    if moment.damaged:
        state.queue_speech(phrase='not_handed_over')
        state.log('your message did not arrive whole in the other project; it was not used')
        keep_from_claude(NOT_WHOLE, moment.prompt)
        return
    if who is not None and answered_here(data, moment):
        return
    going_on = mark_work(state.session_file(state.BUSY, data), who is not None, automated, config)
    if automated:
        return
    joined_in = going_on and turn.exists()
    extras.each('begin', moment, going_on)
    tell_who(who, others)
    for text in moment.add:
        tell(text)
    if not is_answered_aloud(who, config):
        if not joined_in:  # typed while a spoken request is still being answered: that answer is still spoken
            state.remove(turn)
        return
    state.write_atomic(turn, json.dumps(started(data)))
    if who is not None and config['on_it']:
        state.write_atomic(state.ON_IT, turn.name)
    tell(telling.texts_for(moment, MOST_CHARS - len(others) - sum(map(len, moment.add))))


def finish(data, answered=False):
    """Clears the marks of a turn, and what you asked when no answer came. Returns (was it a spoken one, seconds it took if you typed it)."""
    busy, spoken = state.session_file(state.BUSY, data), turn_file(data).exists()
    typed_for = 0
    try:
        if state.patiently(busy.read_text, encoding='utf-8') == 'yours':
            typed_for = time.time() - busy.stat().st_mtime
    except FileNotFoundError:   # no work was going on, or it was tidied up at this moment
        pass
    for mark in (busy, turn_file(data)):
        state.remove(mark)
    state.lose_question(state.session_file(state.ASKING, data))
    if spoken:
        state.remove(state.ON_IT)
    if not answered:
        state.remove(state.session_file(state.TALKS, data))
    return spoken, typed_for


def alert(name, you_wait=False):
    """In your quiet hours only when you are waiting for it, because you spoke."""
    config = state.load_config()
    if config['alerts'] and (you_wait or not settings.is_quiet(config)):
        state.queue_speech(phrase=name)


def on_stop(data):
    spoken, typed_for = finish(data, answered=True)
    text = spoken_line(data.get('last_assistant_message'))
    if spoken and text:   # first of all: you are waiting for it
        state.queue_speech(text=text)
    elif spoken or typed_for >= LONG_TASK_SECONDS:
        alert('task_done', spoken)
    extras.each('end', data, text, bool(spoken))


def on_failed(data):
    spoken, typed_for = finish(data)
    if spoken or typed_for >= LONG_TASK_SECONDS:
        alert('task_failed', spoken)


LINES = re.compile('[\u2500-\u257f]')   # with them a text could look like the frame of the question, and what stands above it would not be seen in the app


def on_ask(data):
    """Also answers a small question for you when you say yes or no. Without an answer the question stays on the screen."""
    from friday.outside import disk, window
    from friday.rules import permission
    mark = state.session_file(state.ASKING, data)
    claude = window.claude_above(os.getppid())
    alone = state.new_question(mark, claude)
    question = permission.question_for(str(data.get('tool_name')), data.get('tool_input') or {}, str(data.get('cwd') or ''), disk)
    if question and alone and not LINES.search(json.dumps(data.get('tool_input'), ensure_ascii=False)):
        state.call_small(mark, claude)
    ready = all((state.HOME / 'answers' / f'{kind}.npz').exists() for kind in ('yes', 'no'))
    if not (question and ready and state.load_config()['voice_answers'] and turn_file(data).exists()):
        return
    state.mark_question(mark, 'voice', claude, 'small' if state.is_small(mark) else 'several')
    reply = state.ANSWERS / f'{time.time_ns()}'
    state.queue_speech(question=question, reply=reply.name)
    answer, until = None, time.monotonic() + ANSWER_SECONDS
    while answer is None and time.monotonic() < until and mark.exists():   # the mark goes away when you use the keyboard
        time.sleep(0.1)
        if reply.exists():
            answer = state.patiently(reply.read_text, encoding='utf-8')
            state.remove(reply)
    if answer not in ('yes', 'no'):
        if mark.exists():
            state.mark_question(mark, 'shown', claude, 'small' if state.is_small(mark) else 'several')
            alert('needs_you', True)
        return
    state.remove(mark)
    decision = {'behavior': 'allow'} if answer == 'yes' else {'behavior': 'deny', 'message': 'The user said no.'}
    tell(json.dumps({'hookSpecificOutput': {'hookEventName': 'PermissionRequest', 'decision': decision}}))


def on_shown(data):
    from friday.outside import window
    mark = state.session_file(state.ASKING, data)
    if state.question_kind(mark) == 'voice':
        return  # it is being asked aloud right now
    claude = window.claude_above(os.getppid())
    small = data.get('notification_type') == 'permission_prompt' and state.is_small(mark) and state.question_owner(mark) == claude   # on_ask looked at this one a moment ago
    state.mark_question(mark, 'shown', claude, 'small' if small else '')
    alert('needs_you', turn_file(data).exists())


EVENTS = {'prompt': on_prompt, 'stop': on_stop, 'failed': on_failed, 'interrupted': finish, 'ask': on_ask, 'shown': on_shown}


def writable(value):
    """Half of a sign such as a smiley, left over where a text was cut, can be written to no file, and the whole message would fail."""
    return value.encode('utf-8', 'replace').decode('utf-8') if isinstance(value, str) else value


def answer(event, written):
    """`written`: what Claude Code gives its hooks, as bytes."""
    try:
        data = {name: writable(value) for name, value in json.loads(written.decode('utf-8', 'replace')).items()}
        if not state.is_running():
            if state.WANTED.exists() and event == 'prompt':   # it stopped by accident
                from friday.outside import programs
                state.log('was not running any more; started again')
                programs.begin('listener', 'signin')   # `signin`: it ends by itself when you turn it off before it has started
            return
        if not state.PAUSED.exists():
            EVENTS[event](data)
        elif event in ('stop', 'failed', 'interrupted'):
            finish(data)  # otherwise a question answered during the pause would still seem open afterwards
    except Exception as error:  # a voice add-on must not get in the way of Claude
        state.log(f'hook failed: {error!r}')
        if event == 'prompt':   # without a word Claude would take it for typed, so for the user's own
            tell(NOT_KNOWN)
