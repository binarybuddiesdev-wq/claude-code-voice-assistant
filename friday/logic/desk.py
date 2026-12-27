"""What the window can show and ask for, without knowing how it looks. ui/app.py draws it, and could be replaced by something else without a change here.

The page is treated as untrusted: it can ask for nothing but the methods of `Asked`, which check every value."""
import base64
import json
import re
import threading
import time

from friday.logic import choices, extras, history, missed, reminders, updating
from friday.logic.channel import Refused
from friday.outside import live, programs, state, talk_key, window
from friday.outside.identity import app_name, icon, taskbar_id, tell_taskbar
from friday.rules import settings
from friday.rules.languages import about_voice, LANGUAGES

__all__ = 'app_name', 'Asked', 'icon', 'picture', 'taskbar_id', 'tell_taskbar', 'Work'
RECORDINGS = {'name', 'also', 'friend', 'me', 'answers'}
LONGEST_NAME = 40
LONGEST_LINE, JUST_SAID = 400, 20   # letters; seconds between writing a line and its first sound, a slow voice service included


# What the page shows

def _saved_names():
    try:
        return [name for name in json.loads((state.HOME / 'names' / 'list.json').read_text(encoding='utf-8')).values() if isinstance(name, str)]
    except (OSError, ValueError, AttributeError):
        return []


def picture():
    """Everything the window shows, except what is happening at this moment."""
    from friday.outside import lively, sarvam, startup
    config, has_key = state.load_config(), sarvam.has_key()
    voices = {language: [{'name': name, 'locked': sarvam.is_one(voice) and not has_key, 'paid': sarvam.is_one(voice), 'lively': lively.is_one(voice), 'about': about_voice(name, language)} for name, voice in entry['voices'].items()] for language, entry in LANGUAGES.items()}
    config['voice'] = next((name for name, voice in LANGUAGES[config['language']]['voices'].items() if voice == config['voice']), '')
    return {**config, 'version': state.VERSION, 'limits': settings.LIMITS, 'name': app_name(config), 'voices': voices, 'names': list(dict.fromkeys([config['wake_phrase'], *config['also_called'], *_saved_names()])),
            'friends': sorted(file.stem for file in state.FRIENDS.glob('*.npy')), 'knows_you': (state.HOME / 'voiceprint.npy').exists(), 'style': extras.ask('style', 'notes', otherwise=[]), 'facts': [fact for _, fact in extras.ask('memory', 'facts', otherwise=[])], 'lively_ready': all((state.HOME / 'lively-voice' / name).exists() for name in ('vector_estimator.int8.onnx', 'voice.bin')), 'heard': list(extras.ask('heard', 'words', otherwise={}).items()),
            'knows_answers': all((state.HOME / 'answers' / f'{kind}.npz').exists() for kind in ('yes', 'no')),
            'own_commands': list(extras.ask('own_commands', 'commands', otherwise={}).items()), 'key_suggested': talk_key.SUGGESTED, 'key_taken': state.KEY_TAKEN.exists(), 'update': updating.known(), 'startup': startup.enabled(), 'has_key': has_key,
            'private_ready': all((state.HOME / 'speech-to-text' / name).exists() for name in ('model.int8.onnx', 'tokens.txt'))}


LEARNED = {   # see missed.that_was_me
    'learned': 'Thank you. I know that way of calling me now.', 'known': 'I know this one already. Call a little louder or closer.',
    'too_different': 'It was too different from your recordings. Teach me the name again in the settings, under Listening.',
    'too_common': 'Ordinary talk sounds like that, too, so I did not learn it.', 'gone': 'That was too long ago.',
    'off': 'I am off, so I no longer have that sound.', 'failed': 'That did not work.',
}

VOICE_LEARNED = {**LEARNED, 'learned': 'Thank you. I know that way of talking now. Say your message once more.', 'too_different': 'It was too different from your voice. Teach me your voice again on the People page.'}


LITTLE, HARDLY_ANY = 8.5, 1.5   # gigabytes: a computer with 8 of them, and one that has only so much left just now


def little_memory():
    """Whether the window should draw its ring with fewer points. Nobody has to choose that."""
    found = window.memory()
    return bool(found) and (found[0] <= LITTLE or found[1] < HARDLY_ANY)


# What the page may ask for

class Asked:
    """Everything here can be called by the page. Names that start with _ cannot."""

    def __init__(self, work):
        self._work = work

    def start(self):
        return {'picture': picture(), 'live': self._work._live(), 'busy': self._work._busy, 'little_memory': little_memory()}

    def change(self, setting, value):
        """Changes one setting. Returns the words to show when that was not possible."""
        try:
            return self._change(setting, value)
        finally:   # also when nothing was changed: the page shows the new value already, and must not go on saying "private" when it is not
            self._work._look_again()

    def _change(self, setting, value):
        if setting in ('private', 'group') and isinstance(value, bool):
            return self._work._run(setting, 'on' if value else 'off')
        if setting == 'language' and value in LANGUAGES or setting == 'voice' and value in LANGUAGES[state.load_config()['language']]['voices']:
            return self._work._run(setting, value)
        try:
            choices.change(setting, value)
        except Refused as problem:
            if not problem.why:
                state.log(f'the window asked for something that is not possible: {str(setting)[:40]!r}')
            return str(problem) if problem.why else 'That is not possible.'
        return None

    def teach(self, what, name='', again=False):
        """Recordings, guided by voice."""
        name = ' '.join(''.join(letter for letter in str(name) if letter.isprintable()).split())[:LONGEST_NAME]
        if what not in RECORDINGS or (what in ('name', 'also', 'friend') and not name):
            return 'That is not possible.'
        return self._work._run(what, *(['--again'] if again is True and what in ('name', 'also') else []), *(['--', name] if what in ('name', 'also', 'friend') else []))

    def forget(self, what, name):
        if what not in ('not', 'forget'):
            return 'That is not possible.'
        return self._work._run(what, '--', str(name)[:LONGEST_NAME])

    def power(self, on):
        return self._work._run('on' if on is True else 'off')

    def pause(self):
        if state.PAUSED.exists():
            state.PAUSED.unlink(missing_ok=True)
        else:
            state.pause()

    def hush(self):
        state.write_atomic(state.HUSH, '')

    def repeat(self):
        state.queue_speech(command='repeat')

    def said(self):
        """The line that is being spoken, or '' when what is spoken is not an answer. The same words that you hear, so nothing that was held back."""
        try:
            return state.LAST.read_text(encoding='utf-8')[:LONGEST_LINE] if time.time() - state.LAST.stat().st_mtime < JUST_SAID else ''
        except (OSError, ValueError):
            return ''

    def sample(self, language, voice):
        """An example of a voice, as text that the page can play."""
        if language in LANGUAGES and voice in LANGUAGES[language]['voices']:
            from friday.outside.voice import example
            return base64.b64encode(example(language, voice)).decode('ascii')
        return ''

    def sounding(self):
        """Called while an example plays, so that the assistant does not take it for you."""
        state.mark_speaking()

    def history(self):
        return history.shown()

    def save_key(self, key):
        """The key goes one way: it is encrypted at once and never given back to the page."""
        from friday.outside import sarvam
        if not re.fullmatch(r'[\x21-\x7e]{8,200}', str(key).strip()):
            return 'That does not look like a key.'
        sarvam.save_key(str(key))
        self._work._look_again()

    def counts(self):
        return history.counts()

    # The day

    def finished(self, which):
        """[[day, [[time, project, words]]]], the newest first."""
        found = extras.ask('diary', 'finished', which, otherwise=[]) if which in ('today', 'yesterday', 'week') else []
        lines = [(day, [re.fullmatch(r'(\d\d:\d\d) \[(.*?)\] (.*)', line) for line in noted]) for day, noted in found]
        return [[day, [list(line.groups()) for line in reversed(noted) if line]] for day, noted in reversed(lines)]

    def reminders(self):
        return {'waiting': [[time.strftime('%a %d %b, %H:%M', time.localtime(at)), text, every, at] for at, text, every in reminders.waiting()], 'last': reminders.last_said()}

    def remind(self, at, text, every):
        if not settings.is_clock(at) or reminders.add(str(at), str(text), str(every)) is None:
            return 'That is not possible. Give a time and a few words.'

    def snooze(self):
        return 'I will say it again in ten minutes.' if reminders.snooze() else 'There is nothing to repeat.'

    def forget_reminder(self, text, at):
        reminders.forget(str(text), at if type(at) in (int, float) else 0)

    # Words

    def remember_word(self, wrong, right):
        if not extras.ask('heard', 'remember', str(wrong), str(right)):
            return 'Give two different words: what is written, and what you say.'
        self._work._look_again()

    def forget_word(self, wrong):
        extras.ask('heard', 'forget', str(wrong))
        self._work._look_again()

    def choose_key(self, keys):
        """The key that makes it listen; the page noticed which one you pressed."""
        problem = talk_key.choose(str(keys)[:60])
        self._work._look_again()
        return problem

    def add_command(self, said, meaning):
        problem = extras.ask('own_commands', 'add', str(said), str(meaning), otherwise='This part was taken out of the assistant.')
        self._work._look_again()
        return problem

    def forget_command(self, said):
        extras.ask('own_commands', 'forget', str(said))
        self._work._look_again()

    # Help

    def report(self):
        """Only for you to read: the page has no way out of this computer."""
        from friday.logic import report
        return report.text()

    def just_missed(self):
        return [[when, time.strftime('%H:%M:%S', time.localtime(when / 1000))] for when in missed.lately()]

    def just_refused(self):
        return [[when, time.strftime('%H:%M:%S', time.localtime(when / 1000))] for when in missed.lately(state.REFUSED)]

    def was_me(self, when):
        if type(when) is int and when in missed.lately(state.REFUSED):
            return VOICE_LEARNED.get(missed.that_was_me(when), LEARNED['failed'])
        return LEARNED.get(missed.that_was_me(when) if type(when) is int and when in missed.lately() else 'gone', LEARNED['failed'])

    def check(self):
        """In a program of its own, because it opens the microphone."""
        try:
            return json.loads(programs.answer_of('check', '--json', seconds=60))
        except (OSError, ValueError) as error:
            state.log(f'the check failed: {type(error).__name__}')
            return [['The check', False, 'It did not finish. Ask Claude why I am not working.']]

    def look_for_update(self):
        try:
            offer = updating.look()
        except updating.Wrong as problem:
            return str(problem)
        finally:
            self._work._look_again()
        return f'Version {offer["version"]} is ready.' if offer else 'You have the newest version.'

    def update(self):
        return self._work._run('update', '--window')

    def forget_note(self, note):
        extras.ask('style', 'forget', str(note))
        self._work._look_again()

    def forget_fact(self, fact):
        extras.ask('memory', 'forget_fact', str(fact))   # with its own words only this one is meant
        self._work._look_again()

    def forget_key(self):
        choices.forget_sarvam_key()
        self._work._look_again()


class Work:
    """What goes on behind the window: the commands it started, and what it was told last. Whoever draws it gives it a `tell(what, *details)`."""

    def __init__(self):
        self.reader, self._busy, self.running, self.looks = live.Reader(), None, threading.Lock(), None

    def tell(self, what, *details):
        raise NotImplementedError

    def _live(self):
        mood, level, pitches = self.reader.now()
        return [mood, level, pitches]

    def _look_again(self):
        self.looks = None

    def looked(self):
        """The settings as they are now, and whether they changed. Changes made by voice show up here, too."""
        looks = picture()
        if updating.due(looks):
            updating.put_off()
            threading.Thread(target=self.look_for_update, daemon=True).start()
        before, self.looks = self.looks, looks
        return looks, looks != before, before or {}

    def look_for_update(self):
        try:
            updating.look()
        except updating.Wrong as problem:   # nobody asked just now, so it is only written down; the next try is tomorrow
            state.log(f'could not look for a newer version: {problem}')

    def _run(self, *command):
        """Runs a `friday` command, the same one you could type, and shows what it says."""
        if not self.running.acquire(blocking=False):
            return 'One moment, I am still busy.'
        self._busy = [command[0], '', {}]
        threading.Thread(target=self.work, args=(command,), daemon=True).start()

    def work(self, command):
        good = False
        try:
            self.tell('busy', self._busy)
            good = programs.follow(command, lambda line: self._heard(command[0], line))
        except Exception as error:
            state.log(f'the window could not run {command[0]}: {error!r}')
            good, self._busy = False, [command[0], 'That did not work.', {}]
        finally:
            last = self._busy[1]
            self._busy = None
            self.running.release()
        self.looks = None
        self.tell('done', command[0], good, last)

    def _heard(self, command, line):
        """One line of the command: what it tells, with its facts, or a plain text such as the reason why it gave up."""
        try:
            facts = json.loads(line)
        except ValueError:
            facts = None
        facts = facts if isinstance(facts, dict) and 'words' in facts else {'words': line}
        if words := str(facts.pop('words')).strip():
            self._busy = [command, words, facts]
            self.tell('busy', self._busy)


# What the windows themselves need to know

def seen_as():
    """How the windows look and where they stand."""
    return state.load_config()


def remember_place(left, top):
    state.save_config(widget_place=[left, top])


def note(words):
    state.log(words)


def only_window():
    """Holds for the life of the program, or None: there is one already."""
    return state.hold_lock(state.APP_LOCK)


def ask_to_open():
    """The program that runs already opens its window then."""
    state.write_atomic(state.SHOW, '')


def forget_wishes():
    state.remove(state.SHOW)
    state.remove(state.CLOSE)


def wished():
    """'open' when somebody wants to see the window, 'close' when an update waits until this program has ended, or ''."""
    for mark, wish in ((state.SHOW, 'open'), (state.CLOSE, 'close')):
        if mark.exists():
            state.remove(mark)
            return wish
    return ''


def begin_backup(folder):
    """You type the password in a terminal of your own, where neither the page nor Claude can see it."""
    programs.begin_in_terminal('backup', '--stay', '--', folder)
