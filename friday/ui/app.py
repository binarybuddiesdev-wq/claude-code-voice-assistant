"""The widget and the large window. A separate program from the listener: closing it, or a problem in it, never stops the voice part.

The page is treated as untrusted. It is loaded from this folder only, has no way to the internet (see BROWSER and the page's
Content-Security-Policy), and can ask for nothing but the methods of `Asked`; those in logic/desk.py check every value."""
import ctypes
import json
import os
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

from friday.logic import browser, desk, terminals

UI = Path(__file__).resolve().parent
PAGES = {name: (UI / f'{name}.html').as_uri() for name in ('widget', 'window')}
# No address can be looked up, so nothing on the page could reach the internet, and the browser part sends no reports either. The websites of the built-in browser have an engine of their own, see outside/web.py.
BROWSER = ('--host-resolver-rules="MAP * ~NOTFOUND" --disable-background-networking --disable-component-update --disable-sync '
           '--disable-domain-reliability --no-pings --autoplay-policy=no-user-gesture-required')
WIDGET = 344, 176
EDGE = 20
SKY = {'off': '#16181d', 'waiting': '#081b45', 'listening': '#4a0a2c', 'thinking': '#101c58', 'speaking': '#04323c', 'asking': '#42260a', 'paused': '#141c30'}   # the title bar goes on from the page, see MOODS in scene.js
user32 = ctypes.windll.user32


class Asked(desk.Asked, terminals.Asked, browser.Asked):
    """Everything that the page can call. These need the windows themselves."""

    def backup(self):
        """You choose the folder here and type the password in a terminal of your own, where neither this page nor Claude can see it."""
        if folder := self._folder():
            desk.begin_backup(folder)
            return 'Type a password in the black window.'

    def _folder(self):
        import webview
        chosen = self._work.windows['window'].create_file_dialog(webview.FileDialog.FOLDER)
        return chosen if isinstance(chosen, str) else chosen[0] if chosen else ''

    def terminal_browse(self):
        """Windows' own window for choosing a folder."""
        return self._folder()

    def terminal_dropped(self, number):
        """The page is told only the names of files that you let fall on it. Where they are goes from the browser part straight to pywebview."""
        from webview.dom import _dnd_state
        paths = [str(path) for _, path in _dnd_state['paths']]
        _dnd_state['paths'].clear()
        return self._written(number, paths)

    @terminals.answers
    def _written(self, number, paths):
        self._terminals.drop(str(number), paths)

    def full_screen(self, on):
        window = self._work.windows.get('window')
        if window and on is not self._work.full:
            self._work.full = on is True
            window.toggle_fullscreen()

    def colour(self, mood):
        """The page has another colour than the assistant alone would give it: the terminal you see asks you something, or works."""
        if str(mood) in SKY:
            self._work.paint(str(mood))

    def open(self):
        self._work._open()

    def dropped(self):
        self._work._remember_place()


ALLOWED = {name for part in (desk.Asked, terminals.Asked, browser.Asked, Asked) for name in vars(part) if not name.startswith('_')} | {'pywebviewMoveWindow'}   # the last one is for dragging the widget


def only_allowed(answer):
    """pywebview itself would let a page reach every attribute behind the object it is given, such as `_app.work`."""
    def check(window, what, *details):
        if what in ALLOWED:
            answer(window, what, *details)
        else:
            desk.note(f'the window asked for something unknown: {str(what)[:40]!r}')
    return check


# The windows

class App(desk.Work):
    def __init__(self):
        super().__init__()
        self.windows, self.asked, self.shown, self.full = {}, Asked(self), None, False
        self.opening, self.told, self.looked_at, self.small = threading.Lock(), None, 0.0, (None, False)

    def create(self, name):
        import webview
        config = desk.seen_as()
        colour, details = SKY[self._live()[0]], {}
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
        window = webview.create_window(desk.app_name(config), PAGES[name], js_api=self.asked, background_color=colour, **details)
        self.windows[name] = window
        window.events.before_show += lambda: self.guard(name, window)
        window.events.shown += lambda: self.dress(name, window)
        window.events.closed += lambda: self.closed(name)
        if name == 'window':
            window.events.shown += lambda: self.asked._browser.begin(window.native)
        return window

    def guard(self, name, window):
        """The window shows this one page and nothing else, whatever is clicked or dropped on it."""
        view = window.native.browser.webview
        view.AllowExternalDrop = name == 'window'   # a file can be let fall on a terminal; the page itself never becomes another one
        if name == 'window':
            from webview.dom import _dnd_state
            _dnd_state['num_listeners'] += 1   # else pywebview does not note where the files are, see terminal_dropped

        def only_our_page(_sender, about):
            if str(about.Uri).split('#')[0].lower() != PAGES[name].lower():
                about.Cancel = True
                desk.note('the window refused to open another page')

        def no_permissions(_sender, about):
            from Microsoft.Web.WebView2.Core import CoreWebView2PermissionKind, CoreWebView2PermissionState
            paste = name == 'window' and about.PermissionKind == CoreWebView2PermissionKind.ClipboardRead and str(about.Uri).lower().startswith('file:')
            about.State = CoreWebView2PermissionState.Allow if paste else CoreWebView2PermissionState.Deny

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
        self.paint(self._live()[0])

    def name(self, window):
        """Title, icon and task bar go by the name you gave."""
        name, handle = desk.app_name(), _handle(window)
        window.set_title(name)
        load = user32.LoadImageW
        load.restype = wintypes.HANDLE
        for size, metric in ((0, 49), (1, 11)):   # the small one in the title, the large one in the task bar
            pixels = user32.GetSystemMetrics(metric) or 32
            user32.SendMessageW(wintypes.HWND(handle), 0x80, size, wintypes.LPARAM(load(None, str(desk.icon(name)), 1, pixels, pixels, 0x10)))
        desk.tell_taskbar(handle, name)

    def paint(self, mood):
        if window := self.windows.get('window'):
            red, green, blue = (int(SKY[mood][i:i + 2], 16) for i in (1, 3, 5))
            _dwm(_handle(window), 35, red | green << 8 | blue << 16)
            _dwm(_handle(window), 36, 0xFFFFFF)

    def place(self):
        window, config, area = self.windows.get('widget'), desk.seen_as(), _screen()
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
            desk.remember_place(box.left, box.top)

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
        if name == 'window':
            self.full = False
            self.asked._browser.end()
            self.asked.terminal_shown('', False)

    def tell(self, what, *details):
        script = f'friday.{what}({", ".join(json.dumps(detail) for detail in details)})'   # plain ASCII, so nothing in it can end the script
        for window in list(self.windows.values()):
            if window.events.loaded.is_set():
                try:
                    window.run_js(script)
                except Exception as error:   # the window is closing
                    desk.note(f'the window did not answer: {type(error).__name__}')

    def watch_terminals(self):
        """Beside the rest: a look at them takes longer than the picture of your voice may wait."""
        known, failed = self.asked._terminals, ''
        while self.windows:
            try:
                if 'window' in self.windows and (news := known.news()):
                    self.tell('terminals', *news)
            except Exception as error:
                if failed != repr(error):
                    failed = repr(error)
                    desk.note(f'the window could not look at the terminals: {failed}')
            time.sleep(terminals.EVERY if known.seen else terminals.SELDOM)

    def watch(self):
        """One failed look must not end it: the window would then show an old picture for ever."""
        threading.Thread(target=self.watch_terminals, daemon=True).start()
        threading.Thread(target=self.asked._browser.watch, args=(self.tell, lambda: self.windows), daemon=True).start()
        failed, mood = None, ''
        while self.windows:
            try:
                mood = self.look()
            except Exception as error:
                if failed != repr(error):
                    failed = repr(error)
                    desk.note(f'the window could not look: {failed}')
            time.sleep(0.05 if mood in ('speaking', 'listening') else 0.12)

    def look(self):
        now = self._live()
        if now != self.shown:
            if self.shown and now[0] != self.shown[0]:
                self.paint(now[0])
            self.shown = now
            self.tell('live', *now)
        self.step_aside()
        wish = desk.wished()
        if wish == 'open':
            self._open()
        elif wish == 'close':
            for window in list(self.windows.values()):
                window.destroy()
            return now[0]
        if time.monotonic() - self.looked_at > 0.5 or self.looks is None:
            self.looked_at = time.monotonic()
            self.follow_settings(now[0])
            self.save_memory()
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

    def save_memory(self):
        """While the window is minimised, nothing is drawn and little is kept ready."""
        window = self.windows.get('window')
        if not window or not window.events.loaded.is_set():
            return
        small = window, bool(user32.IsIconic(wintypes.HWND(_handle(window))))
        if small != self.small and (small[1] or self.small[0] is window):
            self.tell('small', small[1])
            self.asked._browser.save_memory(window.native.browser.webview, small[1])
        self.small = small

    def follow_settings(self, mood):
        looks, changed, before = self.looked()
        if changed:
            self.tell('picture', looks)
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
        lock = lock or desk.only_window()
        if lock:
            break
        time.sleep(0.05)
    if not lock:
        if wanted:
            user32.AllowSetForegroundWindow(-1)
            desk.ask_to_open()
        return
    os.environ['WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS'] = BROWSER
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(desk.taskbar_id(desk.app_name()))
    import webview
    webview.settings['ALLOW_FILE_URLS'] = webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER'] = False
    desk.forget_wishes()
    app = App()
    if wanted:
        app.create('window')
    elif desk.seen_as()['widget']:
        app.create('widget')
    else:
        return
    from webview.platforms import edgechromium
    edgechromium.js_bridge_call = only_allowed(edgechromium.js_bridge_call)
    try:
        webview.start(app.watch, gui='edgechromium', private_mode=True, http_server=False)
    except Exception as error:
        desk.note(f'the window stopped because of an error: {error!r}')
        raise
    finally:
        app.asked._browser.tidy()   # what websites kept, unless you stay signed in


if __name__ == '__main__':
    main()
