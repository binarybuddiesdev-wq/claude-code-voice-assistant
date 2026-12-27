"""The websites in the browser of the app: each tab is one page of Edge's engine (WebView2), laid over the app's own page where that leaves room for it. An engine of its own: the app's page still has no way to the internet.
Which tabs there are, and what Claude may do in them, is decided in logic/browser.py. A handler here runs in the window's own thread, so it only notes something and never waits for another one."""
import json
import os
import shutil
import threading
import time
from contextlib import contextmanager

from friday.outside import state
from friday.rules import browsing

FOLDER = state.HOME / 'browser'   # cookies and the like. Taken away at each beginning and end unless you stay signed in
SHUT = 'WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS'   # set in ui/app.py for all of the program: no internet. Only what is begun here is without it, so a mistake leaves something shut, never open
OPEN = '--disable-sync --disable-domain-reliability --no-pings'
PATIENCE, LOADING = 10, 20      # seconds for one request to a page, and for a page to come
MOST_TROUBLES, LONGEST_TROUBLE = 60, 400
WAITING = 1100, 780             # points of a page of Claude's that nobody looks at
OURS = {'ctrl+l', 'ctrl+k', 'ctrl+t', 'ctrl+w', 'ctrl+tab', 'ctrl+shift+tab', 'alt+b', 'f11'}   # keys that belong to the app, also while a website has the keyboard


class Gone(OSError):
    """The page is closed, or does not answer."""


@contextmanager
def _with_internet():
    shut = os.environ.pop(SHUT, None)
    try:
        yield
    finally:
        if shut is not None:
            os.environ[SHUT] = shut


def forget_everything():
    """What websites kept here. The engine lets go of its files a moment after its last page is closed."""
    for _ in range(30):
        shutil.rmtree(FOLDER, ignore_errors=True)
        if not FOLDER.exists():
            return True
        time.sleep(0.1)
    state.log('what websites kept could not be taken away; it is tried again at the next beginning')
    return False


class Page:
    """One tab. `by`: the terminal whose Claude opened it, or '' for yours. Claude's have cookies of their own, which are never written down: it does not have your sign-ins."""

    def __init__(self, by='', address=browsing.BLANK):
        self.by, self.address, self.title = by, address, ''
        self.busy, self.back, self.on, self.dead, self.whole = False, False, False, False, False
        self.troubles, self.refused, self.view, self.ready = [], '', None, threading.Event()

    def trouble(self, words):
        self.troubles = [*self.troubles, ' '.join(str(words).split())[:LONGEST_TROUBLE]][-MOST_TROUBLES:]


def save_memory(form, views, on):
    """The window is minimised, or back again: Windows may put away what these pages do not need meanwhile. They go on all the same."""
    from Microsoft.Web.WebView2.Core import CoreWebView2MemoryUsageTargetLevel as Level
    from System import Action

    def tell():
        for view in views:
            if view and view.CoreWebView2:
                view.CoreWebView2.MemoryUsageTargetLevel = Level.Low if on else Level.Normal
    form.Invoke(Action(tell))


class Pages:
    """All of them in one window. `heard(what, page, more)` is told what happens: moved, named, whole, key, wants (a new tab), refused. `may(page, address)`: whether a page of Claude's may go there."""

    def __init__(self, form, heard, may):
        self.form, self.heard, self.may, self.open = form, heard, may, []
        self.placed = None

    def _there(self, work):
        """Does something in the thread of the window and brings back what came out."""
        from System import Action
        answer = []

        def do():
            try:
                answer.append((work(), None))
            except Exception as error:   # it goes on to whoever asked
                answer.append((None, error))
        try:
            self.form.Invoke(Action(do))
        except Exception as error:
            raise Gone(f'the window is closed: {type(error).__name__}') from None
        result, error = answer[0]
        if error:
            raise Gone(f'{type(error).__name__}: {error}') from error
        return result

    # A new page

    def add(self, page):
        self._there(lambda: self._make(page))
        if not page.ready.wait(LOADING) or page.dead:
            raise Gone('the browser did not start')
        return page

    def _make(self, page, done=None):
        from Microsoft.Web.WebView2.WinForms import CoreWebView2CreationProperties, WebView2
        from System.Drawing import Color, Rectangle
        view, how = WebView2(), CoreWebView2CreationProperties()
        how.UserDataFolder, how.AdditionalBrowserArguments, how.ProfileName = str(FOLDER), OPEN, 'claude' if page.by else 'you'
        how.IsInPrivateModeEnabled = bool(page.by)
        view.CreationProperties, view.DefaultBackgroundColor = how, Color.White
        page.view = view
        self._listen(page, done)
        scale = self.form.DeviceDpi / 96
        view.Bounds = Rectangle(0, 0, int(WAITING[0] * scale), int(WAITING[1] * scale))
        self.form.Controls.Add(view)
        view.SendToBack()
        self.open.append(page)
        with _with_internet():
            view.EnsureCoreWebView2Async(None)

    def _listen(self, page, done):
        view = page.view

        def ready(_sender, about):
            page.dead = not about.IsSuccess
            if page.dead:
                state.log(f'the browser did not start: {type(about.InitializationException).__name__}')
            else:
                self._begin(page)
            if done:
                done()
            elif not page.dead and page.address != browsing.BLANK:
                view.CoreWebView2.Navigate(page.address)
            page.ready.set()

        def key(_sender, about):
            name = '+'.join([part for part, on in (('ctrl', about.Control), ('alt', about.Alt), ('shift', about.Shift)) if on] + [str(about.KeyCode).lower()])
            if name in OURS:
                about.Handled = True
                self.form.browser.webview.Focus()
                self.heard('key', page, name)

        view.CoreWebView2InitializationCompleted += ready
        view.KeyDown += key

    def _begin(self, page):
        """A website gets nothing of the app, of Windows and of this computer."""
        core, sets = page.view.CoreWebView2, page.view.CoreWebView2.Settings
        sets.IsWebMessageEnabled = sets.AreHostObjectsAllowed = sets.IsPasswordAutosaveEnabled = sets.IsGeneralAutofillEnabled = False
        sets.AreDefaultScriptDialogsEnabled = sets.AreDevToolsEnabled = not page.by

        def starting(_sender, about):
            about.Cancel = True   # first: an error below must not let it through
            address = str(about.Uri)
            page.refused = ''
            if not browsing.may_open(address) or page.by and not self.may(page, address):
                page.refused = address
                self.heard('refused', page, address)
            else:
                about.Cancel = False
                page.busy = True
                self.heard('moved', page, '')

        def arrived(sender, about):
            page.busy = False
            if not about.IsSuccess and not page.refused:
                page.trouble(f'the page did not load: {about.WebErrorStatus}')
            self._note(page)

        def broken(_sender, _about):
            page.dead, page.busy = True, False
            self.heard('moved', page, '')

        def whole(sender, _about):
            page.whole = bool(sender.ContainsFullScreenElement) and not page.by
            self.heard('whole', page, page.whole)

        core.NavigationStarting += starting
        core.NavigationCompleted += arrived
        core.SourceChanged += lambda _sender, _about: self._note(page)
        core.HistoryChanged += lambda _sender, _about: self._note(page)
        core.DocumentTitleChanged += lambda _sender, _about: self._note(page)
        core.ProcessFailed += broken
        core.ContainsFullScreenElementChanged += whole
        core.NewWindowRequested += lambda _sender, about: self._another(page, about)
        self._refuse(page)
        if page.by:
            self._watch(page)

    @staticmethod
    def _refuse(page):
        """What a website could ask for beside being shown, such as the microphone."""
        core = page.view.CoreWebView2

        def permission(_sender, about):
            from Microsoft.Web.WebView2.Core import CoreWebView2PermissionState
            about.State, about.Handled = CoreWebView2PermissionState.Deny, True

        def dialog(_sender, about):   # only of Claude's pages: you answer your own
            page.trouble(f'the page showed a message, which was closed: {about.Message}')

        def outside(_sender, about):
            about.Cancel = bool(page.by)   # an address for another program, such as mailto:. You are asked, Claude cannot

        def download(_sender, about):
            if page.by:
                about.Cancel = True
                page.trouble('a download was refused: only the user downloads files')

        core.PermissionRequested += permission
        core.ScriptDialogOpening += dialog
        core.LaunchingExternalUriScheme += outside
        core.DownloadStarting += download

    def _note(self, page):
        core = page.view.CoreWebView2
        if core:
            page.address, page.title, page.back, page.on = str(core.Source), str(core.DocumentTitle), bool(core.CanGoBack), bool(core.CanGoForward)
            self.heard('named', page, '')

    def _another(self, page, about):
        """A link for a new window becomes a tab. It keeps its tie to the page it came from, or signing in with another account would not come back. One that nobody clicked for does not open."""
        about.Handled = True
        if not about.IsUserInitiated:
            return
        if page.by:   # Claude has one tab
            page.view.CoreWebView2.Navigate(str(about.Uri))
            return
        wait, fresh = about.GetDeferral(), Page(address=str(about.Uri))

        def done():
            if not fresh.dead:
                about.NewWindow = fresh.view.CoreWebView2
            wait.Complete()
        self._make(fresh, done)
        self.heard('wants', fresh, page)

    def _watch(self, page):
        """What went wrong on a page of Claude's: it asks for that when it tries something out."""
        core = page.view.CoreWebView2

        def follow(event, words):
            def came(_sender, about):
                try:
                    if said := words(json.loads(about.ParameterObjectAsJson)):
                        page.trouble(said)
                except (ValueError, KeyError, TypeError, AttributeError) as error:
                    state.log(f'a message of a page could not be read: {type(error).__name__}')
            core.GetDevToolsProtocolEventReceiver(event).DevToolsProtocolEventReceived += came
        follow('Runtime.exceptionThrown', _error)
        follow('Runtime.consoleAPICalled', _console)
        follow('Network.responseReceived', _answer)
        for part in ('Runtime', 'Network', 'Page', 'DOM', 'Accessibility'):
            core.CallDevToolsProtocolMethodAsync(f'{part}.enable', '{}')

    # What is done with them

    def go(self, page, address):
        page.address, page.busy, page.troubles, page.refused = address, True, [], ''
        self._there(lambda: page.view.CoreWebView2.Navigate(address))

    def step(self, page, way):
        core = lambda: page.view.CoreWebView2
        self._there(lambda: core().GoBack() if way < 0 else core().GoForward() if way > 0 else core().Reload())

    def stop(self, page):
        self._there(lambda: page.view.CoreWebView2.Stop())

    def close(self, page):
        if page in self.open:
            self.open.remove(page)
        self._there(lambda: page.view and page.view.Dispose())

    def find(self, page):
        """Edge's own box for words on a page."""
        def begin():
            core = page.view.CoreWebView2
            options = core.Environment.CreateFindOptions()
            options.FindTerm = ''
            core.Find.StartAsync(options)
        self._there(begin)

    def downloads(self, page):
        self._there(lambda: page.view.CoreWebView2.OpenDefaultDownloadDialog())

    def focus(self, page):
        self._there(lambda: page.view.Focus())

    def sign_out(self):
        """Everything that websites kept, of yours and of Claude's. Only an open page leads to what its kind has kept, so yours gets one for this moment when only Claude has one."""
        kinds, extra = {bool(page.by): page for page in self.open if not page.dead}, None
        if False not in kinds:
            kinds[False] = extra = self.add(Page())
        try:
            for page in kinds.values():
                self._wait(self._there(lambda page=page: page.view.CoreWebView2.Profile.ClearBrowsingDataAsync()), PATIENCE)
        finally:
            if extra:
                self.close(extra)

    # Where they stand

    def place(self, shown, box, holes=(), round_=0):
        """`box`: [left, top, width, height] in points of the window where the page `shown` stands, or None for nowhere. `holes`: such boxes that stay free, for a menu of the app above it. `round_`: the lower corners."""
        wanted = shown, box, holes, round_, shown and shown.whole
        if wanted != self.placed:
            self.placed = wanted
            self._there(lambda: self._place(shown, box, holes, round_))

    def _place(self, shown, box, holes, round_):
        from System.Drawing import Rectangle
        for page in [page for page in self.open if page is not shown or not box]:
            page.view.SendToBack()
            page.view.Visible = bool(page.by)   # Claude goes on working in one that nobody sees
        if not shown or not box or not shown.view:
            return
        area = self.form.ClientSize
        left, top, wide, high = (0, 0, area.Width, area.Height) if shown.whole else box
        view = shown.view
        view.Bounds = Rectangle(left, top, max(1, wide), max(1, high))
        view.Region = None if shown.whole else _shape(left, top, wide, high, holes, round_)
        view.Visible = True
        view.BringToFront()

    # What Claude does

    def call(self, page, method, patience=PATIENCE, **details):
        """One request to the engine itself, as its own tools for developers send them."""
        if page.dead or page not in self.open:
            raise Gone('this page is closed')
        return json.loads(str(self._wait(self._there(lambda: page.view.CoreWebView2.CallDevToolsProtocolMethodAsync(method, json.dumps(details))), patience)) or '{}')

    @staticmethod
    def _wait(task, patience):
        until = time.monotonic() + patience
        while not task.IsCompleted:
            if time.monotonic() > until:
                raise Gone('the page does not answer')
            time.sleep(0.004)
        if task.IsFaulted or task.IsCanceled:
            raise Gone('the page could not do that')
        return getattr(task, 'Result', None)


def _shape(left, top, wide, high, holes, round_):
    from System.Drawing import Rectangle, Region
    from System.Drawing.Drawing2D import GraphicsPath
    path, size = GraphicsPath(), max(0, min(round_, high // 2)) * 2
    if size:
        path.AddLine(0, 0, wide, 0)
        path.AddArc(wide - size, high - size, size, size, 0, 90)
        path.AddArc(0, high - size, size, size, 90, 90)
        path.CloseFigure()
    else:
        path.AddRectangle(Rectangle(0, 0, wide, high))
    region = Region(path)
    for x, y, w, h in holes:
        region.Exclude(Rectangle(x - left, y - top, w, h))
    return region


def _error(told):
    about = told['exceptionDetails']
    said = (about.get('exception') or {}).get('description') or about.get('text', '')
    return f'error: {said.splitlines()[0] if said else "unknown"} ({about.get("url", "").rpartition("/")[2]}, line {about.get("lineNumber", 0) + 1})'


def _console(told):
    if told.get('type') in ('error', 'warning', 'assert'):
        return f'{told["type"]}: ' + ' '.join(str(one.get('value', one.get('description', ''))) for one in told.get('args', []))
    return ''


def _answer(told):
    answer = told['response']
    return f'{answer["status"]} for {answer["url"][:200]}' if answer.get('status', 0) >= 400 and not answer['url'].endswith('/favicon.ico') else ''   # that one the browser asks for by itself
