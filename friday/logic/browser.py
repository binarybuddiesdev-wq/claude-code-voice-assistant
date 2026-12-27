"""The browser of the app: which tabs there are, which one you see and where it stands, and what the page may ask for. The websites are in outside/web.py; what Claude does there is in web_hand.py."""
import json
import math
import os
import secrets
import threading
import time

from friday.logic import choices, terminals
from friday.logic.channel import Refused
from friday.logic.web_hand import Hand
from friday.outside import aim, ports, programs, state, web, web_door, window
from friday.rules import browsing, shells

LAST = state.HOME / 'browsed.json'   # the last pages, only while you stay signed in
MOST_TABS, MOST_LAST, MOST_HOLES = 30, 8, 12
NOTHING = 'That is not possible.'


class Tab:
    def __init__(self, page=None, by=''):
        self.id, self.page, self.by = secrets.token_hex(4), page, by


class Browser:
    """One for the app. The lock is only for what the page asks; whoever holds it may wait for the window, so nothing in the window's own thread takes it."""

    def __init__(self):
        self.lock, self.news, self.hand = threading.RLock(), threading.Event(), Hand(self)
        self.tabs, self.here, self.pages, self.form, self.keys, self.last, self.said = [], None, None, None, [], [], []
        self.seen, self.clean, self.told, self.door = False, False, None, web_door.Door(self.hand.answer)

    # Beginning and end

    def begin(self, form):
        """The window is there. The engine itself starts with the first page: who never opens one pays nothing."""
        self.form, self.clean = form, False
        self.last = self._kept()
        self.follow()

    def follow(self):
        """Claude can reach the browser only while that is switched on."""
        try:
            if self.form and state.load_config()['browser_claude'] is True:
                self.door.open()
            else:
                self.door.close()
                self.hand.halt()   # what it is doing just now ends, too
        except OSError as error:
            state.log(f'Claude Code cannot reach the browser: {type(error).__name__}')

    def save_memory(self, own, on):
        """`own`: what draws the page of the app itself."""
        web.save_memory(self.form, [own, *(page.view for page in (self.pages.open if self.pages else []))], on)

    def end(self):
        """The window is closed, and all pages with it."""
        self.door.close()
        for number in list(self.hand.questions):
            self.hand._end(number)
        self.tabs, self.here, self.pages, self.form = [], None, None, None
        self.hand.once = set()
        threading.Thread(target=self.tidy, daemon=True).start()

    def tidy(self):
        """Nothing of the websites stays unless you want it."""
        with self.lock:
            if not self.form and not state.load_config()['browser_keep']:
                self.keep_last()
                if web.FOLDER.exists():
                    web.forget_everything()

    def _engine(self):
        with self.lock:
            if not self.form:
                raise Refused('The window is closed.')
            if not self.pages:
                if not state.load_config()['browser_keep']:
                    web.forget_everything()   # after a crash something may be left
                self.pages = web.Pages(self.form, self.heard, self.hand.may)
            return self.pages

    # Tabs

    def _tab(self, which):
        return next((tab for tab in self.tabs if tab.id == which), None) or self._refuse('This tab is closed.')

    @staticmethod
    def _refuse(words):
        raise Refused(words)

    def _add(self, tab, after=None):
        if len(self.tabs) >= MOST_TABS:
            raise Refused(f'{MOST_TABS} pages are open. Close one of them first.')
        self.tabs.insert(self.tabs.index(after) + 1 if after in self.tabs else len(self.tabs), tab)
        return tab

    def new(self):
        self.here = next((tab for tab in self.tabs if not tab.page and not tab.by), None) or self._add(Tab())
        self.news.set()

    def go(self, tab, address):
        """Your own way: every website, no question."""
        with self.lock:
            engine = self._engine()
            if tab.page and not tab.page.dead:
                engine.go(tab.page, address)
            else:
                if tab.page:
                    engine.close(tab.page)
                tab.page = web.Page(tab.by, address)
                engine.add(tab.page)
        self.news.set()

    def open(self, address, fresh=False):
        """`fresh`: beside what is open, such as for an address that you clicked in a terminal. The same page is not opened twice."""
        old = next((tab for tab in self.tabs if fresh and tab.page and not tab.by and tab.page.address.rstrip('/') == address.rstrip('/')), None)
        if old:
            self.here = old
            return self.news.set()
        here = self.here if self.here in self.tabs and not (self.here.by or fresh and self.here.page) else self._add(Tab(), self.here)
        self.here = here
        self.go(here, address)

    def shut(self, tab):
        at = self.tabs.index(tab)
        self.tabs.remove(tab)
        if tab.by and tab.by in self.hand.using(self.busy()):
            self.hand.stop(tab.by)
        if self.here is tab:
            self.here = self.tabs[min(at, len(self.tabs) - 1)] if self.tabs else None
        if tab.page and self.pages:
            self.pages.close(tab.page)
        self.news.set()

    def page_of(self, number):
        """The page of the Claude in this terminal, or None."""
        return next((tab.page for tab in self.tabs if tab.by == number and tab.page), None)

    def show_claude(self, number, address, page):
        """Opens it in the tab of this Claude. You see it at once unless you read a website of your own."""
        tab = next((tab for tab in self.tabs if tab.by == number), None) or self._add(Tab(by=number))
        if not self.seen or not self.here or self.here.by or not self.here.page or browsing.is_here(self.here.page.address):
            self.here = tab
        self.go(tab, address)

    # What is heard from the window's own thread: noted, and told by `watch`

    def heard(self, what, page, more):
        tab = next((tab for tab in list(self.tabs) if tab.page is page), None)
        if what == 'key':
            self.keys.append(more)
        elif what == 'wants':
            opener = next((tab for tab in list(self.tabs) if tab.page is more), None)
            self.tabs.insert(self.tabs.index(opener) + 1 if opener else len(self.tabs), fresh := Tab(page))
            if opener is self.here:
                self.here = fresh
        elif what == 'refused' and not page.by:
            self.said.append('This kind of address cannot be opened here')
        elif what == 'named' and tab and not page.by and not page.busy and browsing.site(page.address):
            one = [browsing.title(page.title, page.address), page.address]
            self.last = [one, *(old for old in self.last if old[1] != one[1])][:MOST_LAST]
        self.news.set()

    def _kept(self):
        if not state.load_config()['browser_keep']:
            return []
        try:
            return [[browsing.title(words, address), address] for words, address in json.loads(LAST.read_text(encoding='utf-8')) if browsing.site(address)][:MOST_LAST]
        except (OSError, ValueError, TypeError):
            return []

    def keep_last(self):
        if state.load_config()['browser_keep']:
            state.write_atomic(LAST, json.dumps(self.last, ensure_ascii=False))
        elif LAST.exists():
            state.remove(LAST)

    def forget(self):
        """Signed out everywhere, and no page is remembered."""
        self.last = []
        self.keep_last()
        if self.pages and any(tab.page for tab in self.tabs):
            self.pages.sign_out()
        elif not web.forget_everything():
            raise Refused('A program still holds these files. Try it again in a moment.')

    # What the page is told

    @staticmethod
    def _terminals():
        return terminals.Asked._terminals.now

    def busy(self):
        return {one['id'] for one in self._terminals() if one['busy'] or one['asks']}

    def home(self, number):
        return next((os.path.normcase(one['home']) for one in self._terminals() if one['id'] == number), number)

    def _called(self, number):
        return next((one['name'] for one in self._terminals() if one['id'] == number), 'a terminal')

    def _about(self, tab):
        page = tab.page
        if not page:
            return {'id': tab.id, 'title': 'New page', 'words': '', 'sign': 'find', 'site': '', 'address': '', 'busy': False, 'back': False, 'on': False, 'dead': False, 'by': tab.by, 'name': self._called(tab.by) if tab.by else ''}
        words, sign = browsing.in_the_field(page.address)
        return {'id': tab.id, 'title': browsing.title(page.title, page.address), 'words': words, 'sign': sign, 'site': browsing.site(page.address), 'address': page.address if browsing.site(page.address) else '',
                'busy': page.busy, 'back': page.back, 'on': page.on, 'dead': page.dead, 'by': tab.by, 'name': self._called(tab.by) if tab.by else ''}

    def picture(self):
        question = next(iter(list(self.hand.questions.values())), None)
        return {'tabs': [self._about(tab) for tab in list(self.tabs)], 'here': self.here.id if self.here else '', 'whole': bool(self.here and self.here.page and self.here.page.whole),
                'using': [{'id': number, 'name': self._called(number)} for number in self.hand.using(self.busy())],
                'asks': {'id': question['id'], 'site': question['site'], 'terminal': question['terminal'], 'name': self._called(question['terminal'])} if question else None}

    def watch(self, tell, there):
        """Tells the page what is new, until there is no window any more. A thread of its own: the window's thread must not wait for the page."""
        kept = None
        while there():
            self.news.wait(1)
            self.news.clear()
            try:
                if self.form:
                    self.follow()   # it may have been switched by a command
                now = self.picture()
                if now != self.told and self.form:
                    self.told = now
                    tell('browser', now)
                while self.keys:
                    tell('browser_key', self.keys.pop(0))
                while self.said:
                    tell('browser_says', self.said.pop(0))
                wanted = state.load_config()['browser_keep'], self.last
                if wanted != kept:   # also when you do not want to stay signed in any more
                    kept = wanted
                    self.keep_last()
            except (OSError, RuntimeError) as error:
                state.log(f'the page could not be told of the browser: {type(error).__name__}')
            time.sleep(0.03)   # several things at once are told together

    def place(self, box, holes, round_):
        self.seen = bool(box)
        if self.pages:
            self.pages.place(self.here.page if box and self.here and self.here.page and not self.here.page.dead else None, box, holes, round_)

    def running(self):
        """[[project, address]]: what the programs in your terminals show at an address of this computer."""
        known, found, open_ = window.processes(), [], ports.listening()
        for one in self._terminals():
            shell = aim._shell(one['id'])
            for port, program in open_ if shell else []:
                if shells.below(known, program, shell) and [one['name'], f'localhost:{port}'] not in found:
                    found.append([one['name'], f'localhost:{port}'])
        return found[:6]


def _box(asked):
    """[left, top, width, height] in whole points of the screen, or Refused. The page counts as untrusted."""
    if not isinstance(asked, list) or len(asked) != 4 or not all(type(one) in (int, float) and math.isfinite(one) and -20_000 < one < 20_000 for one in asked):
        raise Refused(NOTHING)
    return tuple(round(one) for one in asked)


class Asked:
    """The part of the page with the browser."""
    _browser = Browser()

    @terminals.answers
    def browser(self):
        """All of it, when the page is drawn for the first time."""
        if not self._browser.tabs:
            self._browser.new()
        return self._browser.picture()

    @terminals.answers
    def browser_start(self):
        """What stands on a new page."""
        return {'running': self._browser.running(), 'last': self._browser.last}

    @terminals.answers
    def browser_go(self, words, fresh=False):
        """What you typed or clicked: an address, or words to look for."""
        words = str(words)[:browsing.LONGEST]
        address = browsing.link(words) if fresh is True else browsing.address(words, state.load_config()['browser_search'])
        if fresh is True and not address:   # a program wrote it into a terminal. Never a search, which would send it to somebody
            raise Refused('This is not the address of a website.')
        if address:
            self._browser.open(address, fresh is True)

    @terminals.answers
    def browser_tab(self, what, which=''):
        """new, show or shut"""
        browser = self._browser
        if what == 'new':
            browser.new()
        elif what == 'show':
            browser.here = browser._tab(str(which))
            browser.news.set()
        elif what == 'shut':
            browser.shut(browser._tab(str(which)))
        else:
            raise Refused(NOTHING)

    @terminals.answers
    def browser_step(self, way):
        """-1 back, 1 forward, 0 again"""
        tab = self._browser.here
        if way not in (-1, 0, 1) or not tab or not tab.page:
            return
        if tab.page.dead:
            self._browser.go(tab, tab.page.address)
        else:
            self._browser.pages.step(tab.page, way)

    @terminals.answers
    def browser_place(self, box=None, holes=(), round_=0):
        if not isinstance(holes, (list, tuple)) or len(holes) > MOST_HOLES or type(round_) not in (int, float) or not 0 <= round_ < 200:
            raise Refused(NOTHING)
        self._browser.place(_box(box) if box else None, tuple(_box(hole) for hole in holes), round(round_))

    @terminals.answers
    def browser_does(self, what):
        """find, loads, mine (the page in your own browser), focus or clear"""
        browser, page = self._browser, self._browser.here.page if self._browser.here else None
        if what == 'clear':
            browser.forget()
            return
        if not page or page.dead or not browser.pages:
            raise Refused('Open a page first.')
        if what == 'mine':
            if not programs.open_address(page.address):
                raise Refused('This address cannot be opened there.')
        elif what in ('find', 'loads', 'focus'):
            {'find': browser.pages.find, 'loads': browser.pages.downloads, 'focus': browser.pages.focus}[what](page)
        else:
            raise Refused(NOTHING)

    @terminals.answers
    def browser_reply(self, question, answer):
        self._browser.hand.reply(str(question), str(answer))

    @terminals.answers
    def browser_stop(self, number):
        self._browser.hand.stop(str(number))

    @terminals.answers
    def browser_claude(self, on):
        """Whether Claude may use it."""
        choices.browser_claude(on is True)
        self._browser.follow()

    @terminals.answers
    def browser_site(self, site):
        """Claude has to ask for this website again."""
        choices.forget_site(str(site))
        self._browser.hand.always.discard(str(site))
