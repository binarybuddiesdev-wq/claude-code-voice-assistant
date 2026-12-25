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

from friday import extras, history, identity, live, missed, reminders, state, talk_key, updating
from friday.languages import LANGUAGES

UI = state.ROOT / 'friday' / 'ui'
PAGES = {name: (UI / f'{name}.html').as_uri() for name in ('widget', 'window')}
# No address can be looked up, so nothing on the page could reach the internet, and the browser part sends no reports either.
BROWSER = ('--host-resolver-rules="MAP * ~NOTFOUND" --disable-background-networking --disable-component-update --disable-sync '
           '--disable-domain-reliability --no-pings --autoplay-policy=no-user-gesture-required')
WIDGET = 344, 176
EDGE = 20
COLOURS = {'ultramarine': '#0a128c', 'paper': '#c9ccd6', 'carbon': '#0c0d0f'}
SWITCHES = {'by_key', 'smart_end', 'conversation', 'any_window', 'learn', 'voice_answers', 'updates', 'send_now', 'on_it', 'alerts', 'widget', 'on_top', 'local_voice', 'quiet', 'update_check'}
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
            'own_commands': list(extras.ask('own_commands', 'commands', otherwise={}).items()), 'key_suggested': talk_key.SUGGESTED, 'key_taken': state.KEY_TAKEN.exists(), 'update': updating.known(), 'startup': startup.enabled(), 'has_key': has_key,
            'private_ready': all((state.HOME / 'speech-to-text' / name).exists() for name in ('model.int8.onnx', 'tokens.txt'))}


LEARNED = {   # see missed.that_was_me
    'learned': 'Thank you. I know that way of calling me now.', 'known': 'I know this one already. Call a little louder or closer.',
    'too_different': 'It was too different from your recordings. Teach me the name again on the Names page.',
    'too_common': 'Ordinary talk sounds like that, too, so I did not learn it.', 'gone': 'That was too long ago.',
    'off': 'I am off, so I no longer have that sound.', 'failed': 'That did not work.',
}

VOICE_LEARNED = {**LEARNED, 'learned': 'Thank you. I know that way of talking now. Say your message once more.', 'too_different': 'It was too different from your voice. Teach me your voice again on the People page.'}


# What the page may ask for

class Asked:
    """Everything here can be called by the page. Names that start with _ cannot."""

    def __init__(self, app):
        self._app = app

    def start(self):
        return {'picture': picture(), 'live': self._app._live(), 'busy': self._app._busy}

    def change(self, setting, value):
        """Changes one setting. Returns the words to show when that was not possible."""
        try:
            return self._change(setting, value)
        finally:   # also when nothing was changed: the page shows the new value already, and must not go on saying "private" when it is not
            self._app._look_again()

    def _change(self, setting, value):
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
        return None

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
            state.pause()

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
        return history.shown()

    def save_key(self, key):
        """The key goes one way: it is encrypted at once and never given back to the page."""
        from friday import sarvam
        if not re.fullmatch(r'[\x21-\x7e]{8,200}', str(key).strip()):
            return 'That does not look like a key.'
        sarvam.save_key(str(key))
        self._app._look_again()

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

    def choose_key(self, keys):
        """The key that makes it listen; the page noticed which one you pressed."""
        problem = talk_key.choose(str(keys)[:60])
        self._app._look_again()
        return problem

    def add_command(self, said, meaning):
        problem = extras.ask('own_commands', 'add', str(said), str(meaning), otherwise='This part was taken out of the assistant.')
        self._app._look_again()
        return problem

    def forget_command(self, said):
        extras.ask('own_commands', 'forget', str(said))
        self._app._look_again()

    # Help

    def report(self):
        """Only for you to read: the page has no way out of this computer."""
        from friday import report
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
            done = subprocess.run(state.python('command', 'check', '--json'), stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8', timeout=60, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
            return json.loads(done.stdout)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            state.log(f'the check failed: {type(error).__name__}')
            return [['The check', False, 'It did not finish. Ask Claude why I am not working.']]

    def look_for_update(self):
        try:
            offer = updating.look()
        except updating.Wrong as problem:
            return str(problem)
        finally:
            self._app._look_again()
        return f'Version {offer["version"]} is ready.' if offer else 'You have the newest version.'

    def update(self):
        return self._app._run('update', '--window')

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
        if state.CLOSE.exists():   # an update waits until this program has ended
            state.remove(state.CLOSE)
            for window in list(self.windows.values()):
                window.destroy()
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

    def look_for_update(self):
        try:
            updating.look()
        except updating.Wrong as problem:   # nobody asked just now, so it is only written down; the next try is tomorrow
            state.log(f'could not look for a newer version: {problem}')

    def follow_settings(self, mood):
        """Changes made by voice show up here, too."""
        looks = picture()
        if updating.due(looks):
            updating.put_off()
            threading.Thread(target=self.look_for_update, daemon=True).start()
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
    state.CLOSE.unlink(missing_ok=True)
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
