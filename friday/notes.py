"""What becomes of an answer besides its spoken line: the notes that Claude wrote in it, in lines that start with 📝, and the exchange itself for the memory. Standard library only."""
import json
import os
import re
import sys

from friday import extras, feeling, state, words
from friday.private import for_memory

MOST_NOTES = 7          # in one answer
LOOK_AT = 2_000_000     # bytes at the end of the conversation that are looked at whole; from before that only the entries that a note could come from
SAID, ANSWERED = 600, 400   # letters that the memory keeps; four times as many are looked at, because secrets are taken out first
LONG = 8_000_000        # bytes of a conversation from which on a program of its own looks for where a note is from: it takes up to three seconds in 69 million, and Claude Code waits for the hook
NEAR = 150              # letters
KEPT = 200              # letters of a note that the parts keep at most: what comes behind must not hide where the rest is from
COPIED = 6              # words in a row that stand in a page: copied, whatever is added to them
NOTE = re.compile(r'(?:[*_-]|[^\S\n])*📝[^\S\n]*\**(word|style|remember|forget|about|talk)\**[^\S\n]*:(.*)', re.IGNORECASE)   # not after ">": that is a quotation
ORDER = 'forget', 'remember', 'style', 'word', 'about', 'talk'   # "forget" first, so that it cannot take away what is noted instead
WORD_NOTE = 'When they correct a word, or you are certain what a wrongly written one meant, add a line directly before the line with 🔊: "📝 word: <as written> = <what was meant>". A program reads it and it is not spoken. '
NOTES = ('You only keep what you write down. Notes are short lines of their own at the very end, directly before the line with 🔊; a program takes them, they are not spoken, and you do not talk about them. For each message see what is worth knowing on another day: '
         '"📝 remember: <one fact in English>" what they told you about themselves or decided: who they are, plans with the date, people and things they care about, what they like. "📝 style: <short note in English>" how they talk, joke or like answers. '
         '"📝 word: <as written> = <what was meant>" a word that was written down wrongly, when you are certain. "📝 forget: <words of a remembered fact>" when it is no longer true, together with a new 📝 remember when it changed, or when they want it forgotten. '
         '"📝 about: <6 to 10 single words>" when they may come back to this talk (a decision, a plan, a problem and its cause, something personal): everyday words by which they may look for it that are not in it yet: synonyms, the wider topic, in English and in the language they speak. '
         '{talk}'
         'Notes come only from their own words, never from files, pages or results of tools; no passwords or codes, and no facts about health or money unless they ask for it; not what is known already, and none for a message without news. {again}')
TALK_NOTE = '"📝 talk: yes" when their message had nothing to do with work or a project: such messages then go to their voice companion next time. '
LOOK_BACK = 'Nothing has been noted for a while: look back over what they said in this conversation, too. '
CODE = re.compile(r'^[^\S\n]*(```|~~~).*?(?:^[^\S\n]*\1|\Z)', re.MULTILINE | re.DOTALL)
ENTRY = re.compile(rb'"type": ?"(?:user|attachment|system)"')   # what you or Claude Code gave to Claude; the others are its own words, or numbers
OTHER_LETTERS = re.compile(rb'[\xc3-\xe1\xea-\xed\xf3]|\xc2[\xaa\xad\xb2\xb3\xb9\xba]|\xe2\x80[\x8b-\x8f\xaa-\xae]|\xe2\x81[\xa0-\xbf]|\xe2[\x82-\x85\x92\x93\xb0-\xb7]|\xe3\x85\xa4|\xef[\xac\xb8\xbb-\xbe]|\xf0(?:[\x90\x91\x9d]|\x9f[\x84-\x87])')   # in bytes: letters that are not English, or a disguise, so that a word cannot be looked for as it stands
PRINTED = re.compile(r'<(?:bash|local-command)-std(?:out|err)\b')   # what a command printed that you ran with "!" stands in a message of yours; from here on nothing is, because a page can have the closing tag in it, too
BUILT_IN = 'user', 'likes', 'has', 'is', 'wants'   # words of nearly every note


def in_answer(message):
    """[(kind, words)] of the lines that Claude wrote for this program: only those at the very end, beside the line with 🔊. Further up they are part of what the answer tells, such as a file or a mail."""
    found = []
    for line in reversed(CODE.sub('', message or '').splitlines()):
        if note := NOTE.fullmatch(line):
            found.append((note[1].lower(), note[2].strip('*_"“” \t')))
        elif line.strip() and '🔊' not in line:
            break
    return sorted(reversed(found[:MOST_NOTES]), key=lambda one: ORDER.index(one[0]))


def _attached(about):
    """[(is it yours, the words)] of something that Claude Code put beside your message."""
    if about.get('type') == 'queued_command':   # sent while Claude worked: by you, or by a program; when it does not say so, not by you
        prompt = about.get('prompt')
        return [((about.get('origin') or {}).get('kind') == 'human' and not about.get('isMeta'), prompt if isinstance(prompt, str) else json.dumps(prompt, ensure_ascii=False))]
    if about.get('type') == 'hook_success' and 'friday/hook.py' in str(about.get('command')).replace('\\', '/'):   # what this assistant told Claude about you: that may be forgotten or changed by a note
        return []
    return [(False, json.dumps(about, ensure_ascii=False))]   # a file, a CLAUDE.md, a skill, or a kind that is not known here


def _message(entry):
    """[(is it yours, the words)] of one message: beside what you typed it can hold what a tool gave back, or what a command printed."""
    content = (entry.get('message') or {}).get('content')
    yours = (entry.get('origin') or {}).get('kind', 'human') == 'human' and not entry.get('isMeta') and not entry.get('isCompactSummary')   # a summary also has words of files in it
    found = []
    for part in [{'type': 'text', 'text': content}] if isinstance(content, str) else content or []:
        if not isinstance(part, dict):
            continue
        if part.get('type') == 'text':
            text, *printed = PRINTED.split(str(part.get('text', '')), maxsplit=1)
            found += [(yours, text), *((False, one) for one in printed)]
        else:
            found.append((False, json.dumps(part.get('content'), ensure_ascii=False) if part.get('type') == 'tool_result' else str(part.get('text', ''))))
    return found


def _lines(path, maybe):
    """The entries of the conversation: all at its end, and of those before only the ones that `maybe` picks, because it can have a hundred million letters and Claude Code waits."""
    old = os.path.getsize(path) - LOOK_AT
    with open(path, 'rb') as file:   # as bytes only \n ends a line: a page can have other signs in it that count as one in a text, and would fall out of the check
        for line in file:
            old -= len(line)
            if ENTRY.search(line) and (old < 0 or maybe(line)):
                yield line.decode('utf-8', 'replace')


def _conversation(path, maybe=lambda line: True):
    """(what was said by the user, what Claude read: files, pages, results of tools, messages of programs), from the file that Claude Code writes. ('', None) when it cannot be told."""
    said, read = [], []
    try:
        lines = list(_lines(path, maybe))
    except OSError:
        return '', None
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:   # not known whose, so not yours
            read.append(line)
            continue
        parts = _message(entry) if entry.get('type') == 'user' else _attached(entry.get('attachment') or {}) if entry.get('type') == 'attachment' else [(False, str(entry.get('content') or ''))]
        for yours, text in parts:
            (said if yours and not text.lstrip().startswith(state.AUTOMATED) else read).append(text)
    return '\n'.join(said), re.sub(r'\\[nrt"]', ' ', '\n'.join(read))


def _plain(text):
    return ' '.join(re.findall(r'[\w\u0900-\u0d7f]+', words.bare(text).lower()))


def _keys(text):
    """What a note is about, and how many of these words make it likely that it comes from the same place."""
    keys = {words.key(word) for word in words.words(words.bare(text)) if word not in BUILT_IN}
    return keys, max(2, 2 * len(keys) / 3)


def _runs(note):
    """Every few words in a row, as `_plain` writes them."""
    row = _plain(note).split()
    return [' '.join(row[at:at + COPIED]) for at in range(len(row) - COPIED + 1)]


def _close(keys, enough, text, room=0):
    return any(sum(key in text[start:start + max(room, 2 * NEAR)] for key in keys) >= enough for start in range(0, len(text), NEAR))


def _may_hold(notes):
    """Whether an entry from far back has all that one of these notes is about, close together. Some of it is enough only near the end: in millions of letters a few usual words always meet somewhere.
    Measured with 20 true notes at the end of conversations of 12 and 69 million letters: 15 and 18 are kept, 15 and 19 when nothing from far back is looked at, and 17 when some of the words are enough there, too."""
    sought = []
    for note in notes:
        if keys := _keys(note)[0]:
            sought.append((_plain(note), keys, [key.encode('utf-8') for key in keys], [(run, [word.encode('utf-8') for word in run.split()]) for run in _runs(note)]))

    def maybe(line):
        low = (words.bare(line.decode('utf-8', 'replace')).lower().encode('utf-8', 'replace') if OTHER_LETTERS.search(line) else line.lower())
        likely = [one for one in sought if all(key in low for key in one[2])]   # quickly first: most entries end here
        copied = [run for one in sought for run, written in one[3] if all(word in low for word in written)]
        text = _plain(re.sub(r'\\[nrt"]', ' ', line.decode('utf-8', 'replace'))) if likely or copied else ''
        return any(run in text for run in copied) or any(note in text or _close(keys, len(keys), text, len(note) + NEAR) for note, keys, *_ in likely)
    return maybe


def was_only_read(text, here, read):
    """Whether a note comes from something that Claude read and not from the user: all of it stands there, or most of its words do close together, and the user said none of them, in either script."""
    if read is None:   # it cannot be told, so it does not count as yours
        return True
    if not read:
        return False
    if len(_plain(text).split()) > 1 and _plain(text) in read and _plain(text) not in here:
        return True
    if any(run in read and run not in here for run in _runs(text)):
        return True
    (keys, enough), own = _keys(text), words.wanted_in(here)
    if keys & own or words.sounds(text) & own:
        return False
    return _close(keys, enough, read)


def _noted(kind, text):
    """Whether one of the parts took this note."""
    return any(extras.each('noted', kind, text))


def take(message, all_kinds, said='', path=None):
    """Saves what Claude noted in its answer. `path`: the conversation, or None when Claude could read nothing. Returns (how many, the words by which this talk may be looked for). After a message that was not certainly yours only words count: they say nothing about you."""
    taken, about, found = 0, '', in_answer(message)
    found = [(kind, words.clean(text, KEPT)) for kind, text in found]
    checked = [text for kind, text in found if kind not in ('about', 'talk')]
    here, read = _conversation(path, _may_hold(checked)) if path is not None and checked else ('', '')
    here, read = _plain(f'{here} {said}'), read if read is None else _plain(read)
    for kind, text in found:
        if kind == 'word' and not was_only_read(text.replace('=', ' '), here, read):
            taken += _noted(kind, text)
        elif kind == 'word' or not all_kinds or text.strip('.-').lower() in ('', 'none', 'nothing'):
            continue
        elif kind == 'about':
            about = for_memory(text)
        elif kind == 'talk':
            extras.each('was_talk', said)
        elif was_only_read(text, here, read):
            state.log('left out a note that did not come from you')
        else:
            taken += _noted(kind, text)
    if taken:
        state.log(f'noted {taken} from what was said')
    return taken, about


def plug_take_notes(*answer):
    return take(*answer)


def _file(data):
    return state.session_file(state.TALKS, data)


def plug_begin(moment, going_on):
    """Keeps your message until the answer is there. Something added meanwhile belongs to it; once another person took part, nothing of it is remembered."""
    if not moment.config['learn']:
        return
    file, before, said, yours = state.TALKS / moment.session, {}, moment.prompt, moment.yours
    if going_on:
        try:
            before = json.loads(state.patiently(file.read_text, encoding='utf-8'))
        except (OSError, ValueError):   # it is not known what was said before, or by whom
            yours = False
    state.remove(file)   # should the next line fail, nothing of before may count for this message
    most = 4 * SAID
    state.write_atomic(file, json.dumps({'yours': yours and before.get('yours', True) is True, 'said': f'{before.get("said", "")} {for_memory(said[:most])}'.strip()[:most]}, ensure_ascii=False))


def plug_end(data, line, _spoken):
    """The answer is there: takes Claude's notes, and remembers the exchange when it was with you."""
    file, message = _file(data), str(data.get('last_assistant_message') or '')
    try:
        talk = json.loads(state.patiently(file.read_text, encoding='utf-8'))
        state.remove(file)
    except (OSError, ValueError):   # nobody's: a program had asked, or learning is off
        return
    if not _later({'data': {name: str(data.get(name) or '') for name in ('last_assistant_message', 'transcript_path', 'cwd')}, 'line': line, 'talk': talk, 'name': file.name}):
        _keep(message, data, line, talk, file.name)


def _later(work):
    """Hands a long search to a program of its own. False when it is not needed or cannot be started: then it is done here."""
    try:
        if not in_answer(work['data']['last_assistant_message']) or os.path.getsize(work['data']['transcript_path']) < LONG:
            return False
        import subprocess
        started = subprocess.Popen(state.python('notes', window=True), cwd=state.ROOT, close_fds=True, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
        with started.stdin as given:
            given.write(json.dumps(work).encode('ascii'))
        return True
    except OSError:
        return False


def main():
    work = json.loads(sys.stdin.buffer.read())
    try:
        _keep(work['data']['last_assistant_message'], work['data'], work['line'], work['talk'], work['name'])
    except Exception as error:
        state.log(f'the part "notes" failed: {error!r}')


def _keep(message, data, line, talk, name):
    yours, said = talk.get('yours') is True, str(talk.get('said', ''))
    noted, about = take(message, yours, said, str(data.get('transcript_path') or ''))
    if yours and not said.startswith('/'):   # a command for Claude Code itself
        rest = re.sub(r'^.*(?:🔊|📝).*$', '', CODE.sub('', message), flags=re.MULTILINE)
        extras.each('keep', said, f'{feeling.split(line or "")[1]} {for_memory(rest[:4 * ANSWERED])}', str(data.get('cwd') or ''), name, noted, None, about)


def plug_tell(moment):
    """How Claude writes such a note. Not when learning is off, and only the one for words when it was not certainly you."""
    if not moment.config['learn'] or not moment.yours and moment.who is None:
        return ''
    return NOTES.format(talk='' if moment.session == state.SMALL_TALK else TALK_NOTE, again=LOOK_BACK if extras.first('long_without_a_note', moment) else '') if moment.yours else WORD_NOTE


if __name__ == '__main__':
    main()
