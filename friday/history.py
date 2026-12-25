"""What the History page shows: read from the log, which says what was done with each sound, but never the words."""
import re
import time
from functools import lru_cache

from friday import state


def _voice(who):
    return 'Clearly your voice.' if who in ('', 'me') else f'{who[:1].upper()}{who[1:]}’s voice.'   # a name: from before December 2026


EVENTS = (   # (what the log says, kind, title, explanation)
    (r'sent \(likeness [\d.]+(?:, (.*?))?\); ended by .* after \d+ s, (\d+) s of speech', 'sent', 'Sent to Claude',
     lambda found: f'{_voice(found[1] or "")} You spoke for {found[2]} seconds.'),
    (r'answered after (\d+) s', 'answered', 'Answered', lambda found: f'{found[1]} seconds after you spoke.'),
    (r'not certain that it was you, but', 'command', 'Turned off or paused', 'Your voice was not certain, but you had called just before.'),
    (r'you pressed the key to talk', 'command', 'You pressed your key', 'I listened, without the name.'),
    (r'the key to talk is used', 'ignored', 'Your key is taken', 'Another program uses it. Choose another one on the Listening page.'),
    (r'the key to talk (was held|failed)', 'ignored', 'Your key did not work', 'Press it shortly, and let it go.'),
    (r'your words wait in the input box', 'ignored', 'Waiting for your Enter', 'I was not certain of the voice, so your words are in the box. Enter sends them.'),
    (r'said how far the work is', 'answered', 'Told how far it is', 'You asked while Claude was working. The work went on.'),
    (r'told what was finished last', 'answered', 'Good morning', 'What was finished, today’s reminders, and what is still open.'),
    (r'passed your message on', 'sent', 'Passed on', 'You named another project, so its window got the message.'),
    (r'(a project was named that is|your message did not arrive whole|your message could not be passed on|could not write into the other window)', 'ignored', 'Not passed on', 'The window of that project was not clear, or not ready.'),
    (r'that was not a voice I know', 'ignored', 'Not sent', 'The voice did not match anyone I listen to. Was it you? Then tell me on the Help page, within ten minutes.'),
    (r'(\d+) people spoke in this message', 'learned', 'Several people spoke', lambda found: f'I told Claude who said what: {found[1]} people.'),
    (r'voice .+, not known: ([\d.]+) s', 'learned', 'A voice I do not know', lambda found: f'{found[1]} seconds in your message. Were you alone? Then tell Claude.'),
    (r'could not tell who spoke', 'ignored', 'Could not tell who spoke', 'Your message was sent all the same, only without names.'),
    (r'hook failed', 'ignored', 'A fault between me and Claude', 'An answer may not have been spoken. If it was your message, Claude was told that it is not certain who spoke.'),
    (r'almost woke up', 'missed', 'Almost woke up', 'A sound was a little like the name, but not enough.'),
    (r'your answer to the permission question: yes', 'sent', 'You said yes', 'Your voice, and a clear match with the yes you taught.'),
    (r'your answer to the permission question: no;', 'sent', 'You said no', 'I told Claude not to do it.'),
    (r'your answer to the permission question: not heard', 'ignored', 'No answer heard', 'The question stayed on the screen.'),
    (r'the active window changed while', 'ignored', 'Not sent', 'Another window came to the front while you spoke.'),
    (r'a permission question came while', 'ignored', 'Not sent', 'A question came while you spoke. Answer it on the screen first.'),
    (r'you called, but I heard no message', 'ignored', 'I heard only the name', 'No message came after the two tones. Speak after them.'),
    (r'you called again', 'missed', 'You called again', 'I asked you to go on.'),
    (r'the microphone gives no sound', 'ignored', 'The microphone is silent', 'It may be switched off in Windows or on the laptop.'),
    (r'nothing was written: no words', 'ignored', 'Not sent', 'I could not understand any words.'),
    (r'nothing was written', 'ignored', 'Not sent', 'Another window or a question was open.'),
    (r'woke up, but a permission question', 'ignored', 'A question comes first', 'Answer the one on the screen, then call me again.'),
    (r'woke up, but private mode', 'ignored', 'Private mode is not ready', 'I kept your voice here instead of sending it. Switch private mode on again.'),
    (r'(woke up, but the active window|no Claude Code window)', 'ignored', 'No Claude Code window', 'Open Claude Code, then call me again.'),
    (r'microphone problem', 'ignored', 'Microphone problem', 'I tried again after three seconds.'),
    (r'could not speak', 'ignored', 'Could not speak', 'No voice answered.'),
    (r'the (online|Sarvam|lively) voice did not answer', 'ignored', 'Another voice spoke', 'The chosen one did not answer.'),
    (r'something sounded like my name, but not in your voice', 'missed', 'Not your voice', 'It sounded like my name, so I stayed quiet.'),
    (r'you were still talking when I sent it', 'learned', 'Sent too early', 'I will wait a little longer for you from now on.'),
    (r'Claude Code did not record', 'ignored', 'Not sent', 'Something may have been in the input box already. Send it or clear it first.'),
    (r'your message does not count as sent', 'ignored', 'Not sent', 'Claude Code did not take the message.'),
    (r'you cancelled the work', 'sent', 'Cancelled', 'I stopped what Claude was doing.'),
    (r'a reminder was due', 'answered', 'Reminder', 'I said it aloud.'),
    (r'learned from a message that you said', 'learned', 'Learned your voice', 'You told me that it was you.'),
    (r'learned from a call that you said', 'learned', 'Learned your call', 'You told me that it was you.'),
    (r'noted \d+ from what was said', 'learned', 'Took a note', 'Something about you, your words or your way of talking. See People.'),
    (r'answered outside the project', 'answered', 'Answered by myself', 'That was not about your project, so Claude Code did not get it.'),
    (r'the small talk was not ready', 'ignored', 'Sent to Claude Code instead', 'I could not find out in time whether it was just talk.'),
    (r'learned (from you where|that a message)', 'learned', 'Learned what belongs where', 'Next time I know better whether something like that is for your project.'),
    (r'noted a reminder', 'learned', 'Noted a reminder', 'See Today.'),
    (r'(a reminder could not be noted|the small talk failed)', 'ignored', 'That did not work', 'I asked you to say it again.'),
    (r'the part "', 'ignored', 'A fault in one of my parts', 'The others went on. The answer is not affected.'),
    (r'the memory failed', 'ignored', 'A fault in the memory', 'This talk may not be remembered. The answer is not affected.'),
    (r'left out \d+ voice', 'ignored', 'Left out a voice', 'A friend was saved under a name that means you. Teach it again with the real name.'),
    (r'left out a note', 'ignored', 'Left out a note', 'It came from something Claude had read, not from you.'),
    (r'updated to (.+)', 'learned', 'Updated', lambda found: f'You have version {found[1]} now.'),
    (r'the update to (\S+(?: beta)?) (?:did not work|was interrupted)', 'ignored', 'Not updated', lambda found: f'Version {found[1]} could not be put in. The one from before is here again.'),
    (r'learned (a little more|from the way)', 'learned', 'Learned a little', 'From a message that was certainly yours.'),
)


def _files():
    """The log files and what they look like now. Everything below is kept until that changes: the page asks every three seconds, and mostly nothing is new."""
    return tuple((file, file.stat().st_size, file.stat().st_mtime_ns) for file in (state.LOG.with_suffix('.old.log'), state.LOG) if file.exists())


@lru_cache(1)
def _lines(files):
    return [line for file, *_ in files for line in file.read_text(encoding='utf-8', errors='replace').splitlines()]


@lru_cache(2)
def _shown(files, most):
    found = []
    for line in reversed(_lines(files)):
        for pattern, kind, title, words in EVENTS:
            if match := re.match(pattern, line[20:]):
                found.append([line[:10], line[11:16], kind, title, words(match) if callable(words) else words])
                break
        if len(found) == most:
            break
    return found


def shown(most=150):
    """The newest first: [day, time, kind, title, explanation]."""
    return _shown(_files(), most)


def counts():
    """How well the name works: [wake-ups, those for nothing, sounds in other voices that were kept out]."""
    today = [line[20:] for line in _lines(_files()) if line.startswith(time.strftime('%Y-%m-%d'))]
    return [sum(line.startswith(start) for line in today) for start in ('woke up (', ('that was not a voice I know', 'you called, but I heard no message'), 'something sounded like my name, but not')]
