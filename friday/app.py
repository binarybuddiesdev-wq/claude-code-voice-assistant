"""The widget and the large window. A separate program from the listener: closing it, or a problem in it, never stops the voice part.

The page is treated as untrusted. It is loaded from this folder only, has no way to the internet (see BROWSER and the page's
Content-Security-Policy), and can ask for nothing but the methods of `Asked`, which check every value."""
import base64
import ctypes
import json
import os
import re
import subprocess
import sys
import threading
import time
from ctypes import wintypes

from friday import extras, identity, live, missed, reminders, state
from friday.languages import LANGUAGES

UI = state.ROOT / 'friday' / 'ui'
PAGES = {name: (UI / f'{name}.html').as_uri() for name in ('widget', 'window')}
# No address can be looked up, so nothing on the page could reach the internet, and the browser part sends no reports either.
BROWSER = ('--host-resolver-rules="MAP * ~NOTFOUND" --disable-background-networking --disable-component-update --disable-sync '
           '--disable-domain-reliability --no-pings --autoplay-policy=no-user-gesture-required')
WIDGET = 344, 176
EDGE = 20
COLOURS = {'ultramarine': '#0a128c', 'paper': '#c9ccd6', 'carbon': '#0c0d0f'}
SWITCHES = {'smart_end', 'conversation', 'any_window', 'learn', 'voice_answers', 'updates', 'send_now', 'on_it', 'alerts', 'widget', 'on_top', 'local_voice', 'quiet'}
RECORDINGS = {'name', 'also', 'friend', 'me', 'answers'}
LONGEST_NAME = 40
user32 = ctypes.windll.user32


# What the page shows

def _saved_names():
    try:
        return [name for name in json.loads((state.HOME / 'names' / 'list.json').read_text(encoding='utf-8')).values() if isinstance(name, str)]
    except (OSError, ValueError, AttributeError):
        return []


def picture():
    """Everything the window shows, except what is happening at this moment."""
    from friday import sarvam, startup
    config, has_key = state.load_config(), sarvam.has_key()
    voices = {language: [[name, sarvam.is_one(voice) and not has_key] for name, voice in entry['voices'].items()] for language, entry in LANGUAGES.items()}
    config['voice'] = next((name for name, voice in LANGUAGES[config['language']]['voices'].items() if voice == config['voice']), '')
    return {**config, 'version': state.VERSION, 'limits': state.LIMITS, 'name': identity.app_name(config), 'voices': voices, 'names': list(dict.fromkeys([config['wake_phrase'], *config['also_called'], *_saved_names()])),
            'friends': sorted(file.stem for file in state.FRIENDS.glob('*.npy')), 'knows_you': (state.HOME / 'voiceprint.npy').exists(), 'style': extras.ask('style', 'notes', otherwise=[]), 'facts': [fact for _, fact in extras.ask('memory', 'facts', otherwise=[])], 'lively_ready': all((state.HOME / 'lively-voice' / name).exists() for name in ('vector_estimator.int8.onnx', 'voice.bin')), 'heard': list(extras.ask('heard', 'words', otherwise={}).items()),
            'knows_answers': all((state.HOME / 'answers' / f'{kind}.npz').exists() for kind in ('yes', 'no')),
            'startup': startup.enabled(), 'has_key': has_key,
            'private_ready': all((state.HOME / 'speech-to-text' / name).exists() for name in ('model.int8.onnx', 'tokens.txt'))}


def _voice(who):
    return 'Clearly your voice.' if who in ('', 'me') else f'{who}’s voice.'


EVENTS = (   # (what the log says, kind, title, explanation)
    (r'sent \(likeness [\d.]+(?:, (.*?))?\); ended by .* after \d+ s, (\d+) s of speech', 'sent', 'Sent to Claude',
     lambda found: f'{_voice(found[1] or "")} You spoke for {found[2]} seconds.'),
    (r'answered after (\d+) s', 'answered', 'Answered', lambda found: f'{found[1]} seconds after you spoke.'),
    (r'not certain that it was you, but', 'command', 'Turned off or paused', 'Your voice was not certain, but you had called just before.'),
    (r'that was not a voice I know', 'ignored', 'Not sent', 'The voice did not match anyone I listen to.'),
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
    (r'learned (a little more|from the way)', 'learned', 'Learned a little', 'From a message that was certainly yours.'),
)


def today_counts(lines):
    """How well the name works: [wake-ups, those for nothing, sounds in other voices that were kept out]."""
    today = [line[20:] for line in lines if line.startswith(time.strftime('%Y-%m-%d'))]
    return [sum(line.startswith(start) for line in today) for start in ('woke up (', ('that was not a voice I know', 'you called, but I heard no message'), 'something sounded like my name, but not')]


_kept = None, [], {}   # what the log files looked like, their lines, and the histories made of them: the page asks every three seconds, and mostly nothing is new


def _log():
    """All three together, because the page asks for two things at the same time."""
    global _kept
    files = [file for file in (state.LOG.with_suffix('.old.log'), state.LOG) if file.exists()]
    looks = [(file, file.stat().st_size, file.stat().st_mtime_ns) for file in files]
    kept = _kept
    if kept[0] != looks:
        kept = _kept = looks, [line for file in files for line in file.read_text(encoding='utf-8', errors='replace').splitlines()], {}
    return kept


def history(most=150):
    """Read from the log, which says what was done with each sound, but never the words."""
    found, (_, lines, made) = [], _log()
    if most in made:
        return made[most]
    for line in reversed(lines):
        for pattern, kind, title, words in EVENTS:
            if match := re.match(pattern, line[20:]):
                found.append([line[:10], line[11:16], kind, title, words(match) if callable(words) else words])
                break
        if len(found) == most:
            break
    made[most] = found
    return found


LEARNED = {   # see missed.that_was_me
    'learned': 'Thank you. I know that way of calling me now.', 'known': 'I know this one already. Call a little louder or closer.',
    'too_different': 'It was too different from your recordings. Teach me the name again on the Names page.',
    'too_common': 'Ordinary talk sounds like that, too, so I did not learn it.', 'gone': 'That was too long ago.',
    'off': 'I am off, so I no longer have that sound.', 'failed': 'That did not work.',
}


# What the page may ask for

class Asked:
    """Everything here can be called by the page. Names that start with _ cannot."""

    def __init__(self, app):
        self._app = app

    def start(self):
        return {'picture': picture(), 'live': self._app._live(), 'busy': self._app._busy}

    def change(self, setting, value):
        """Changes one setting. Returns the words to show when that was not possible."""
        if setting in SWITCHES and isinstance(value, bool):
            state.save_config(**{setting: value})
        elif setting in state.OPTIONS and value in state.OPTIONS[setting]:
            if setting == 'listen_to' and value != 'everyone' and not (state.HOME / 'voiceprint.npy').exists():
                return 'I need to learn your voice first.'
            state.save_config(**{setting: value}, **({'widget_place': None} if setting == 'corner' else {}))
        elif setting in state.LIMITS and state.fits(setting, value):
            state.save_config(**{setting: round(value) if setting == 'speed' else value})   # the voices know only whole per cents
        elif setting in ('quiet_from', 'quiet_until') and re.fullmatch(state.CLOCK, str(value)):
            state.save_config(**{setting: value})
        elif setting == 'startup' and isinstance(value, bool):
            from friday import startup
            startup.enable() if value else startup.disable()
        elif setting in ('private', 'group') and isinstance(value, bool):
            return self._app._run(setting, 'on' if value else 'off')
        elif setting == 'language' and value in LANGUAGES or setting == 'voice' and value in LANGUAGES[state.load_config()['language']]['voices']:
            return self._app._run(setting, value)
        else:
            state.log(f'the window asked for something unknown: {str(setting)[:40]!r}')
            return 'That is not possible.'
        self._app._look_again()

    def teach(self, what, name='', again=False):
        """Recordings, guided by voice."""
        name = ' '.join(''.join(letter for letter in str(name) if letter.isprintable()).split())[:LONGEST_NAME]
        if what not in RECORDINGS or (what in ('name', 'also', 'friend') and not name):
            return 'That is not possible.'
        return self._app._run(what, *(['--again'] if again is True and what in ('name', 'also') else []), *(['--', name] if what in ('name', 'also', 'friend') else []))

    def forget(self, what, name):
        if what not in ('not', 'forget'):
            return 'That is not possible.'
        return self._app._run(what, '--', str(name)[:LONGEST_NAME])

    def power(self, on):
        return self._app._run('on' if on is True else 'off')

    def pause(self):
        if state.PAUSED.exists():
            state.PAUSED.unlink(missing_ok=True)
        else:
            state.write_atomic(state.PAUSED, '')

    def hush(self):
        state.write_atomic(state.HUSH, '')

    def repeat(self):
        state.queue_speech(command='repeat')

    def sample(self, language, voice):
        """An example of a voice, as text that the page can play."""
        if language in LANGUAGES and voice in LANGUAGES[language]['voices']:
            from friday.voice import example
            return base64.b64encode(example(language, voice)).decode('ascii')
        return ''

    def sounding(self):
        """Called while an example plays, so that the assistant does not take it for you."""
        state.mark_speaking()

    def history(self):
        return history()

    def save_key(self, key):
        """The key goes one way: it is encrypted at once and never given back to the page."""
        from friday import sarvam
        if not re.fullmatch(r'[\x21-\x7e]{8,200}', str(key).strip()):
            return 'That does not look like a key.'
        sarvam.save_key(str(key))
        self._app._look_again()

    def counts(self):
        return today_counts(_log()[1])

    # The day

    def finished(self, which):
        """[[day, [[time, project, words]]]], the newest first."""
        found = extras.ask('diary', 'finished', which, otherwise=[]) if which in ('today', 'yesterday', 'week') else []
        lines = [(day, [re.fullmatch(r'(\d\d:\d\d) \[(.*?)\] (.*)', line) for line in noted]) for day, noted in found]
        return [[day, [list(line.groups()) for line in reversed(noted) if line]] for day, noted in reversed(lines)]

    def reminders(self):
        return {'waiting': [[time.strftime('%a %d %b, %H:%M', time.localtime(at)), text, every, at] for at, text, every in reminders.waiting()], 'last': reminders.last_said()}

    def remind(self, at, text, every):
        if not re.fullmatch(state.CLOCK, str(at)) or reminders.add(str(at), str(text), str(every)) is None:
            return 'That is not possible. Give a time and a few words.'

    def snooze(self):
        return 'I will say it again in ten minutes.' if reminders.snooze() else 'There is nothing to repeat.'

    def forget_reminder(self, text, at):
        reminders.forget(str(text), at if type(at) in (int, float) else 0)

    # Words

    def remember_word(self, wrong, right):
        if not extras.ask('heard', 'remember', str(wrong), str(right)):
            return 'Give two different words: what is written, and what you say.'
        self._app._look_again()

    def forget_word(self, wrong):
        extras.ask('heard', 'forget', str(wrong))
        self._app._look_again()

    # Help

    def just_missed(self):
        return [[when, time.strftime('%H:%M:%S', time.localtime(when / 1000))] for when in missed.lately()]

    def was_me(self, when):
        return LEARNED.get(missed.that_was_me(when) if type(when) is int and when in missed.lately() else 'gone', LEARNED['failed'])

    def check(self):
        """In a program of its own, because it opens the microphone."""
        try:
            done = subprocess.run(state.python('command', 'check', '--json'), stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8', timeout=60, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
            return json.loads(done.stdout)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            state.log(f'the check failed: {type(error).__name__}')
            return [['The check', False, 'It did not finish. Ask Claude why I am not working.']]

    def backup(self):
        """You choose the folder here and type the password in a terminal of your own, where neither this page nor Claude can see it."""
        import webview
        chosen = self._app.windows['window'].create_file_dialog(webview.FileDialog.FOLDER)
        if chosen:
            folder = chosen if isinstance(chosen, str) else chosen[0]
            subprocess.Popen(state.python('command', 'backup', '--stay', '--', folder), cwd=state.ROOT, close_fds=True, creationflags=subprocess.CREATE_NEW_CONSOLE)
            return 'Type a password in the black window.'

    def forget_note(self, note):
        extras.ask('style', 'forget', str(note))
        self._app._look_again()

    def forget_fact(self, fact):
        extras.ask('memory', 'forget_fact', str(fact))   # with its own words only this one is meant
        self._app._look_again()

    def forget_key(self):
        from friday import sarvam
        sarvam.forget_key()
        config = state.load_config()
        if sarvam.is_one(config['voice']):
            state.save_config(voice=LANGUAGES[config['language']]['backup'])
        self._app._look_again()

    def open(self):
        self._app._open()

    def dropped(self):
        self._app._remember_place()


ALLOWED = {name for name in vars(Asked) if not name.startswith('_')} | {'pywebviewMoveWindow'}   # the last one is for dragging the widget


def only_allowed(answer):
    """pywebview itself would let a page reach every attribute behind the object it is given, such as `_app.work`."""
    def check(window, what, *details):
        if what in ALLOWED:
            answer(window, what, *details)
        else:
            state.log(f'the window asked for something unknown: {str(what)[:40]!r}')
    return check


# The windows

class App:
    def __init__(self):
        self.windows, self.asked, self.reader = {}, Asked(self), live.Reader()
        self._busy, self.running, self.shown, self.looks = None, threading.Lock(), None, None
        self.opening, self.told, self.looked = threading.Lock(), None, 0.0

    def create(self, name):
        import webview
        config = state.load_config()
        colour, details = COLOURS[config['material']], {}
        if name == 'widget':
            details = {'width': WIDGET[0], 'height': WIDGET[1], 'frameless': True, 'easy_drag': False, 'on_top': config['on_top'], 'focus': False,
                       'resizable': False, 'min_size': WIDGET, 'x': -3000, 'y': 0}
        else:
            area = _screen()
            scale = user32.GetDpiForSystem() / 96
            wide, high = (area.right - area.left) / scale, (area.bottom - area.top) / scale
            width, height = int(min(1280, wide * 0.92)), int(min(840, high * 0.94))
            details = {'width': width, 'height': height, 'min_size': (760, 560),   # in the middle, never behind the task bar
                       'x': int(area.left / scale + (wide - width) / 2), 'y': int(area.top / scale + (high - height) / 2)}
        window = webview.create_window(identity.app_name(config), PAGES[name], js_api=self.asked, background_color=colour, **details)
        self.windows[name] = window
        window.events.before_show += lambda: self.guard(name, window)
        window.events.shown += lambda: self.dress(name, window)
        window.events.closed += lambda: self.closed(name)
        return window

    def guard(self, name, window):
        """The window shows this one page and nothing else, whatever is clicked or dropped on it."""
        view = window.native.browser.webview
        view.AllowExternalDrop = False

        def only_our_page(_sender, about):
            if str(about.Uri).split('#')[0].lower() != PAGES[name].lower():
                about.Cancel = True
                state.log('the window refused to open another page')

        def no_permissions(_sender, about):
            from Microsoft.Web.WebView2.Core import CoreWebView2PermissionState
            about.State = CoreWebView2PermissionState.Deny

        def ready(sender, about):
            if about.IsSuccess:
                sender.CoreWebView2.PermissionRequested += no_permissions

        view.NavigationStarting += only_our_page
        view.CoreWebView2InitializationCompleted += ready

    def dress(self, name, window):
        handle = _handle(window)
        self.name(window)
        if name == 'widget':
            user32.SetWindowLongW(wintypes.HWND(handle), -20, user32.GetWindowLongW(wintypes.HWND(handle), -20) | 0x08000000 | 0x80)  # takes no focus, not in the task bar
            _dwm(handle, 33, 2)   # round corners
            self.place()
        self.paint()

    def name(self, window):
        """Title, icon and task bar go by the name you gave."""
        name, handle = identity.app_name(), _handle(window)
        window.set_title(name)
        load = user32.LoadImageW
        load.restype = wintypes.HANDLE
        for size, metric in ((0, 49), (1, 11)):   # the small one in the title, the large one in the task bar
            pixels = user32.GetSystemMetrics(metric) or 32
            user32.SendMessageW(wintypes.HWND(handle), 0x80, size, wintypes.LPARAM(load(None, str(identity.icon(name)), 1, pixels, pixels, 0x10)))
        identity.tell_taskbar(handle, name)

    def paint(self):
        colour = COLOURS[state.load_config()['material']]
        if window := self.windows.get('window'):
            red, green, blue = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
            _dwm(_handle(window), 35, red | green << 8 | blue << 16)
            _dwm(_handle(window), 36, 0x20100D if colour == COLOURS['paper'] else 0xFFFFFF)

    def place(self):
        window, config, area = self.windows.get('widget'), state.load_config(), _screen()
        if not window:
            return
        handle, box = wintypes.HWND(_handle(window)), wintypes.RECT()
        user32.GetWindowRect(handle, ctypes.byref(box))
        width, height, edge = box.right - box.left, box.bottom - box.top, int(EDGE * user32.GetDpiForWindow(handle) / 96)
        x, y = area.left + edge if config['corner'] == 'left' else area.right - width - edge, area.bottom - height - edge
        try:
            saved = [int(number) for number in config.get('widget_place') or ()]
        except (TypeError, ValueError):
            saved = []
        if len(saved) == 2:
            left, top = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)   # all screens together
            x = min(max(saved[0], left), left + user32.GetSystemMetrics(78) - width)
            y = min(max(saved[1], top), top + user32.GetSystemMetrics(79) - height)
        user32.SetWindowPos(handle, wintypes.HWND(-1 if config['on_top'] else -2), x, y, 0, 0, 0x1 | 0x10)

    def _remember_place(self):
        if window := self.windows.get('widget'):
            box = wintypes.RECT()
            user32.GetWindowRect(wintypes.HWND(_handle(window)), ctypes.byref(box))
            state.save_config(widget_place=[box.left, box.top])

    def _open(self):
        with self.opening:
            window = self.windows.get('window') or self.create('window')
        window.events.shown.wait(10)
        handle = wintypes.HWND(_handle(window))
        if user32.IsIconic(handle):
            user32.ShowWindow(handle, 9)
        user32.SetForegroundWindow(handle)

    def closed(self, name):
        self.windows.pop(name, None)

    # News for the pages

    def _live(self):
        mood, level, pitches = self.reader.now()
        return [mood, level, pitches]

    def tell(self, what, *details):
        script = f'friday.{what}({", ".join(json.dumps(detail) for detail in details)})'   # plain ASCII, so nothing in it can end the script
        for window in list(self.windows.values()):
            if window.events.loaded.is_set():
                try:
                    window.run_js(script)
                except Exception as error:   # the window is closing
                    state.log(f'the window did not answer: {type(error).__name__}')

    def _look_again(self):
        self.looks = None

    def watch(self):
        """One failed look must not end it: the window would then show an old picture for ever."""
        failed, mood = None, ''
        while self.windows:
            try:
                mood = self.look()
            except Exception as error:
                if failed != repr(error):
                    failed = repr(error)
                    state.log(f'the window could not look: {failed}')
            time.sleep(0.05 if mood in ('speaking', 'listening') else 0.12)

    def look(self):
        now = self._live()
        if now != self.shown:
            self.shown = now
            self.tell('live', *now)
        self.step_aside()
        if state.SHOW.exists():
            state.remove(state.SHOW)
            self._open()
        if time.monotonic() - self.looked > 0.5 or self.looks is None:
            self.looked = time.monotonic()
            self.follow_settings(now[0])
        return now[0]

    def step_aside(self):
        """The widget shows nothing that the large window does not show, so only one of them is on the screen."""
        widget, window = self.windows.get('widget'), self.windows.get('window')
        if widget and widget.events.shown.is_set():
            handle, seen = wintypes.HWND(_handle(widget)), window is None or not window.events.shown.is_set() or bool(user32.IsIconic(wintypes.HWND(_handle(window))))
            if seen != bool(user32.IsWindowVisible(handle)):
                user32.ShowWindow(handle, 4 if seen else 0)   # 4 = without taking the keyboard
            if widget.events.loaded.is_set() and self.told != (widget, seen):
                self.told = widget, seen
                widget.run_js(f'page.rest({json.dumps(not seen)})')

    def follow_settings(self, mood):
        """Changes made by voice show up here, too."""
        looks = picture()
        if looks != self.looks:
            before, self.looks = self.looks or {}, looks
            self.tell('picture', looks)
            self.paint()
            if before and before.get('name') != looks.get('name'):
                for window in list(self.windows.values()):
                    if window.events.shown.is_set():
                        self.name(window)
            if any(before.get(part) != looks.get(part) for part in ('corner', 'on_top', 'widget_place')):
                self.place()
        wanted, widget = looks['widget'] and mood != 'off', self.windows.get('widget')
        self.off_since = None if wanted else getattr(self, 'off_since', None) or time.monotonic()
        if wanted and not widget:
            self.create('widget')
        elif not wanted and widget and time.monotonic() - self.off_since > (0 if not looks['widget'] else 6):   # it may just be starting
            widget.destroy()

    def _run(self, *command):
        """Runs a `friday` command, the same one you could type, and shows what it says."""
        if not self.running.acquire(blocking=False):
            return 'One moment, I am still busy.'
        self._busy = [command[0], '']
        threading.Thread(target=self.work, args=(command,), daemon=True).start()

    def work(self, command):
        last, line = '', state.python('command', *command)
        try:
            self.tell('busy', self._busy)
            with subprocess.Popen([line[0], '-u', *line[1:]], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  encoding='utf-8', errors='replace', creationflags=subprocess.CREATE_NO_WINDOW) as process:
                for text in process.stdout:
                    if text.strip():
                        last = text.strip()
                        self._busy = [command[0], last]
                        self.tell('busy', self._busy)
            good = process.returncode == 0
        except Exception as error:
            state.log(f'the window could not run {command[0]}: {error!r}')
            good, last = False, 'That did not work.'
        finally:
            self._busy = None
            self.running.release()
        self.looks = None
        self.tell('done', command[0], good, last)


def _handle(window):
    return window.native.Handle.ToInt64()


def _screen():
    area = wintypes.RECT()
    user32.SystemParametersInfoW(0x30, 0, ctypes.byref(area), 0)
    return area


def _dwm(handle, what, value):
    ctypes.windll.dwmapi.DwmSetWindowAttribute(wintypes.HWND(handle), what, ctypes.byref(wintypes.DWORD(value)), 4)


def main():
    wanted = 'open' in sys.argv[1:]
    lock = None
    for _ in range(10):   # the listener looks at this lock for a moment now and then
        lock = lock or state.hold_lock(state.APP_LOCK)
        if lock:
            break
        time.sleep(0.05)
    if not lock:
        if wanted:
            user32.AllowSetForegroundWindow(-1)
            state.write_atomic(state.SHOW, '')
        return
    os.environ['WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS'] = BROWSER
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(identity.taskbar_id(identity.app_name()))
    import webview
    webview.settings['ALLOW_FILE_URLS'] = webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER'] = False
    state.SHOW.unlink(missing_ok=True)
    app = App()
    if wanted:
        app.create('window')
    elif state.load_config()['widget']:
        app.create('widget')
    else:
        return
    from webview.platforms import edgechromium
    edgechromium.js_bridge_call = only_allowed(edgechromium.js_bridge_call)
    try:
        webview.start(app.watch, gui='edgechromium', private_mode=True, http_server=False)
    except Exception as error:
        state.log(f'the window stopped because of an error: {error!r}')
        raise


if __name__ == '__main__':
    main()
