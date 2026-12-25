"""With several Claude Code windows open: "tell the shop project to run the tests" goes to the window of that project, wherever you say it. Standard library only.

The wrong window is the danger here, so nothing is guessed. A project counts only by its folder's whole name with the word "project" behind it, only when exactly one window has it open, and only for
what was certainly yours. Its text window is found by the number of its Claude Code program, not by what is in front. The words are written there only into an empty box, Enter is pressed only when
the box shows exactly these words, and otherwise they are taken away again and you hear that it did not work."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from friday import state
from friday.private import project_name
from friday.words import skeleton

FOLDER = state.HOME / 'open-projects'   # one file for each Claude Code window that you used while the assistant was on
AGAIN = 300               # seconds until the number of its program is looked up once more
OLD = 7 * 24 * 3600
LONGEST = 1500            # letters
WAIT, PAUSE = 4, 0.08     # seconds until the words must be seen in the box
PROBE = 'x'               # one letter to see that the box is empty: Claude Code shows grey words in an empty one, which look like yours from here
FIRST = frozenset('hey please okay ok now so and tell ask in for to at on inside the my our open'.split())   # what may stand before the name
_MORE = r'[\w\u0900-\u0d7f\u200c]*'   # endings: "projectలో", "ప్రాజెక్ట్‌కి"
PROJECT = re.compile('|'.join(rf'{begins}{_MORE}' for begins in ('project(?!or|ion|ile)', 'window', 'ప్రాజెక్ట', 'విండో', 'प्रोजेक्ट', 'प्रॉजेक्ट', 'विंडो', 'ப்ராஜெக்ட', 'பிராஜெக்ட', 'புராஜெக்ட', 'விண்டோ', 'ಪ್ರಾಜೆಕ್ಟ', 'ವಿಂಡೋ')))
NOT_A_NAME = frozenset('this that the my our your his her their a an new old same whole other another current next last first second every each which what both all me us them him it about how why when where if is are to with for and or of'.split())
GOES_ON = frozenset('to that it if whether about how what why when where'.split())   # "tell the shop project to ..."
HERE = frozenset('here this same like did was were had ఇక్కడ ఇందులో ఇలా यहाँ यहां इसमें இங்கே இங்க இதுல ಇಲ್ಲಿ ಇದರಲ್ಲಿ'.split())   # "in the shop project we did it like this, do the same here" is for the window you are in
_WORD = re.compile(r"[^\W_]+(?:[\u0900-\u0d7f\u200c]+[^\W_]*)*|[\u0900-\u0d7f][\w\u200c]*")


# Which windows there are

def _words(text):
    return _WORD.findall(re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', text).lower())


def note(session, folder, claude, born):
    state.write_atomic(FOLDER / session, json.dumps({'folder': folder, 'claude': claude, 'born': born}, ensure_ascii=False))


def open_now(programs, born):
    """{session: (folder, number of its program, when that was started)} for each window that is still there. `born`: window.born. The newest session of a program counts: `/clear` begins another one in the same window."""
    found = {}
    for file in FOLDER.glob('*'):
        try:
            at, one = file.stat().st_mtime, json.loads(state.patiently(file.read_text, encoding='utf-8'))
            folder, claude, begun = str(one['folder']), int(one['claude']), int(one['born'])
        except (OSError, ValueError, KeyError, TypeError):   # gone, or damaged: then it is not known
            continue
        if programs.get(claude, (0, ''))[1] != 'claude.exe' or time.time() - at > OLD or not begun or born(claude) != begun:   # another program can have its number now
            state.remove(file)
        elif claude not in found or found[claude][0] < at:
            found[claude] = at, file.name, folder, begun
    return {session: (folder, claude, begun) for claude, (_, session, folder, begun) in found.items()}


# Which one is meant

def _same(said, name):
    """Word for word; in the other script by its sound."""
    return len(said) == len(name) and all(one == other or one.isascii() != other.isascii() and len(sound := skeleton(one)) > 1 and sound == skeleton(other) for one, other in zip(said, name, strict=True))


def named(text):
    """The words that stand for a project at the beginning of this message, or None: "in the shop project ..." has ['shop'], what stands before them, and whether it surely speaks to that project: "tell the shop project to ..."."""
    said, begin = (text if isinstance(text, list) else _words(text))[:14], 0
    while begin < len(said) and said[begin] in FIRST:
        begin += 1
    for place in range(begin + 1, min(len(said), begin + 7)):
        if PROJECT.fullmatch(said[place]):
            name = said[begin:place]
            return None if set(name) & NOT_A_NAME else (name, said[:begin], bool({'tell', 'ask'} & set(said[:begin])) and said[place + 1:place + 2] != [] and said[place + 1] in GOES_ON)
    return None


def meant(text, windows, called=()):
    """The sessions whose project is named at the beginning of this message, None when none is named, [] when it is one that is not open. `called`: what you call the assistant, which may still stand before it."""
    said, sure = _words(text), False
    names = {word for one in called for word in _words(one)}
    call = next((place for place, word in enumerate(said) if word not in names | {'hey', 'okay', 'ok'}), 0)   # so many words are only the call: "Hey Nova, tell the ..."
    for words in (said, said[call:]):   # as it is first: a project may be called like that, too
        if not (found := named(words)):
            continue
        name, before, surely = found
        if not surely and HERE & set(words):
            continue
        fitting = [session for session, (folder, *_) in windows.items() if len(whole := _words(Path(folder).name)) >= len(name) and _same([*before, *name][-len(whole):], whole)]   # "my web app" can be a name, too
        if fitting:
            return fitting
        sure = sure or surely
    return [] if sure else None   # "in the login project ..." may be about something else, so Claude gets it


# The program that writes the words into that window

def _until(terminal, wanted, sleep):
    """Waits until the box holds what is wanted."""
    from friday import box
    until = time.monotonic() + WAIT
    while time.monotonic() < until:
        if (now := box.written(terminal.lines())) is not None and wanted(now):
            return True
        sleep(PAUSE)
    return False


def hand_over(terminal, text, question_open, sleep=time.sleep):
    """Returns whether Claude Code got these words, whole and alone."""
    from friday import box
    before = box.written(terminal.lines())
    if before is None or question_open():   # there is no box, or a key would answer something
        return False
    terminal.write(PROBE)
    if not _until(terminal, lambda now: now != before, sleep):
        return False
    alone = box.written(terminal.lines()) == box.pieces(PROBE)
    terminal.press_backspace()
    if not alone or not _until(terminal, lambda now: now != box.pieces(PROBE), sleep):   # you have written something there
        return False
    terminal.write(text)
    complete = _until(terminal, lambda now: box.is_all_of(now, text), sleep)
    if complete and not question_open():
        terminal.press_enter()
        return True
    box.empty(terminal, text)
    return False


def question_open(claude):
    return any(state.question_owner(mark) in (0, claude) for mark in state.open_questions())


def main():
    from friday import box, window
    session, claude, begun = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    text = sys.stdin.buffer.read().decode('utf-8', 'replace')
    mark, given = state.HANDED / session, False
    try:
        state.write_atomic(mark, json.dumps({'text': text, 'at': time.time()}, ensure_ascii=False))   # before Enter: its hook looks for it, see hook.handed_over
        terminal = box.Terminal(claude)
        given = begun != 0 and window.born(claude) == begun and hand_over(terminal, text, lambda: question_open(claude))
    except Exception as error:
        state.log(f'could not write into the other window: {type(error).__name__}')
    if not given:
        state.remove(mark)
        state.queue_speech(phrase='not_handed_over')
    elif state.load_config()['speak_replies'] != 'never':
        state.queue_speech(phrase='handed_over')
    state.log('passed your message on to another project' if given else 'your message could not be passed on to the other project')


def _start(session, claude, begun, text):
    helper = subprocess.Popen(state.python('projects', session, str(claude), str(begun), window=True), cwd=state.ROOT, close_fds=True, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    helper.stdin.write(text.encode())
    helper.stdin.close()


# For the plug board, see extras.py

def plug_begin(moment, _going_on):
    """Remembers where this project is open."""
    if moment.by_program or not moment.project:
        return
    file = FOLDER / moment.session
    try:
        if time.time() - file.stat().st_mtime < AGAIN:
            return
    except OSError:
        pass
    import os

    from friday import window
    if claude := window.claude_above(os.getppid()):
        note(moment.session, moment.project, claude, window.born(claude))


def plug_clearly_work(moment):
    return moment.handed


def plug_take(moment):
    text = ' '.join(''.join(letter if letter.isprintable() else ' ' for letter in moment.prompt).replace('@', ' at ').split())   # @ would open a list of files there, and Enter would choose from it
    if not moment.yours or moment.handed or not text or len(text) > LONGEST or not text[0].isalnum() or not named(text):
        return None
    from friday import window
    windows = open_now(window.processes(), window.born)
    fitting = meant(text, {**windows, moment.session: (moment.project, 0, 0)}, [moment.config['wake_phrase'], *moment.config['also_called']])
    if fitting is None or moment.session in fitting:   # none, or this one
        return None
    if len(fitting) != 1:
        state.queue_speech(phrase='project_twice' if fitting else 'project_not_open')
        state.log('a project was named that is open in several windows; nothing was sent' if fitting else 'a project was named that is not open; nothing was sent')
        return 'That project is open in several windows' if fitting else 'I do not know where that project is open'
    folder, claude, begun = windows[fitting[0]]
    _start(fitting[0], claude, begun, text)
    return f'Passed on to {project_name(folder)}'


if __name__ == '__main__':
    main()
