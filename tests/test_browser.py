"""The browser of the app without a window: what an address is, where Claude may go, what it is told, and that every doubt means no. That a website is really shown only a window can say, see the skill friday-test."""
import io
import json
import os
import subprocess
import sys
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

from test_friday import BLOCK   # noqa: F401  it gives every test an empty FRIDAY_HOME, before the assistant is loaded

from friday.logic import browser, choices, terminals, web_hand
from friday.logic.channel import Refused
from friday.outside import claude_settings, ports, state, web, web_door, web_tools
from friday.rules import browsing, settings

ONE, TWO, AT = 'a' * 12, 'b' * 12, chr(64)   # AT: addresses with a sign-in part, without a line here that looks like a mail address


def node(number, role, name='', *children, **more):
    return {'nodeId': str(number), 'role': {'value': role}, 'name': {'value': name}, 'childIds': [str(child) for child in children], 'backendDOMNodeId': number + 100, **more}


class Addresses(unittest.TestCase):
    def test_what_you_type(self):
        for typed, leads in {'localhost:5173': 'http://localhost:5173', 'shop:3000/x': 'http://shop:3000/x', 'example.com': 'https://example.com', ' HTTPS://Example.com/a?b=c#d ': 'https://Example.com/a?b=c#d', '192.168.1.1': 'http://192.168.1.1', '[::1]:80': 'http://[::1]:80',
                             'bücher.example/ä': 'https://xn--bcher-kva.example/%C3%A4', '': '', '   ': ''}.items():
            self.assertEqual(browsing.address(typed), leads, typed)

    def test_everything_else_is_a_search(self):
        for typed in ('how to cook rice', 'అన్నం', 'c++ & c#', '1.5', 'file:///C:/x', 'javascript:alert(1)', 'data:text/html,x', 'edge://settings', 'C:\\x.exe', '\\\\server\\x', f'https://good.com{AT}bad.com/', 'https://good.com\\@bad.com', f'https://good.com:x{AT}bad.com', 'https://a\u2028b'):
            for engine, begin in browsing.ENGINES.items():
                found = browsing.address(typed, engine)
                self.assertTrue(found.startswith(begin) and found.isascii() and ' ' not in found, found)
                self.assertNotRegex(found[len(begin):], '[&#+]', 'the words cannot change the question')
        self.assertEqual(browsing.in_the_field(browsing.address('c++ & c# 50% అన్నం'))[0], 'c++ & c# 50% అన్నం', 'and you read your own words again')

    def test_the_setting_and_the_rule_know_the_same_ones(self):
        self.assertEqual(set(settings.OPTIONS['browser_search']), set(browsing.ENGINES))

    def test_which_website_it_is(self):
        for address, name in {'https://www.example.com/x': 'example.com', 'https://EXAMPLE.com.:8443': 'example.com', 'http://a.example.com': 'a.example.com', f'https://good.com{AT}bad.com': '', f'https://good.com:80{AT}bad.com/': '', 'https://good.com\\.bad.com': '', 'file:///x': '', 'about:blank': '', 'blob:https://x.y/1': '', 'https://': '', ' https://x.y': ''}.items():
            self.assertEqual(browsing.site(address), name, address)

    def test_only_this_computer_is_free_for_claude(self):
        for address in ('http://localhost:5173/', 'http://127.0.0.1/', 'http://[::1]:3000/x', 'http://shop.localhost/', 'about:blank'):
            self.assertTrue(browsing.may_claude(address, set()), address)
        for address in ('https://localhost.example.com/', f'https://localhost{AT}bad.com/', 'http://127.0.0.1.bad.com/', 'http://192.168.1.1/', 'https://notlocalhost/', 'file:///C:/x', 'blob:http://localhost/1', 'data:text/html,x', '', 'https://example.com/'):
            self.assertFalse(browsing.may_claude(address, set()), address)
        self.assertTrue(browsing.may_claude('https://www.example.com/x', {'example.com'}))
        for address in ('https://evil-example.com', 'https://example.com.bad.net', 'https://sub.example.com', 'https://bad.net/example.com'):
            self.assertFalse(browsing.may_claude(address, {'example.com', ''}), address)

    def test_what_the_browser_shows_at_all(self):
        self.assertEqual([browsing.may_open(one) for one in ('https://x.y/', 'about:blank', 'blob:https://x.y/1', 'file:///C:/x', 'edge://settings', 'javascript:1', 'data:text/html,x')], [True] * 3 + [False] * 4)

    def test_a_saved_website_is_a_name_and_nothing_else(self):
        self.assertEqual([browsing.is_site(one) for one in ('example.com', 'www.example.com', 'example.com/x', 'a b', '', '*', None, f'x{AT}example.com')], [True] + [False] * 7)


class WhatClaudeReads(unittest.TestCase):
    def test_a_page_in_lines(self):
        lines, things, whole = browsing.outline([node(1, 'RootWebArea', 'Shop', 2, 4, 6, 8), node(2, 'heading', 'Sign in', 3, parentId='1'), node(3, 'StaticText', 'Sign in', parentId='2'), node(4, 'generic', '', 5, parentId='1', ignored=True),
                                                 node(5, 'textbox', 'Email', parentId='4', value={'value': 'nova'}), node(6, 'button', 'Go', 7, parentId='1', properties=[{'name': 'disabled', 'value': {'value': True}}]), node(7, 'StaticText', 'Go', parentId='6'), node(8, 'button', 'Go', parentId='1')])
        self.assertEqual(lines.splitlines(), ['heading "Sign in"', '[1] textbox "Email" = "nova"', '[2] button "Go" (disabled)', '[3] button "Go"'])
        self.assertEqual((things, whole), ({1: 105, 2: 106, 3: 108}, True))

    def test_a_page_without_an_end(self):
        many = [node(0, 'RootWebArea', '', *range(1, 3000)), *(node(i, 'StaticText', f'line {i} ' + 'x' * 50, parentId='0') for i in range(1, 3000))]
        lines, _, whole = browsing.outline(many)
        self.assertFalse(whole)
        self.assertLess(len(lines), browsing.LONGEST_READ + browsing.LONGEST_LINE)
        circle = [node(1, 'button', 'a', 2), node(2, 'button', 'b', 1, parentId='1')]
        self.assertEqual(len(browsing.outline(circle)[1]), 2, 'a page that is its own child ends, too')
        self.assertEqual(browsing.outline([]), ('', {}, True))
        inside = [node(1, 'textbox', 'Card number', 2, value={'value': '4111 1111'}), node(2, 'generic', '', 3, parentId='1'), node(3, 'StaticText', '4111 1111', parentId='2')]
        self.assertEqual(browsing.outline(inside)[0], f'[1] textbox "Card number" = "{browsing.HIDDEN}"', 'it stands below the field a second time')
        self.assertIn('option "Red"', browsing.outline([node(1, 'combobox', 'Colour', 2, value={'value': 'Red'}), node(2, 'option', 'Red', parentId='1')])[0])
        self.assertNotIn('4111', browsing.outline([node(1, 'textbox', 'Card number', value={'value': '4111 1111'})])[0], 'what you filled in there is yours')
        self.assertEqual(browsing.outline([node(1, 'button', 'say "x"\n[9] button "y"')])[0].count('\n'), 0, 'a name cannot draw another line')

    def test_fields_that_only_you_fill_in(self):
        for about in ({'type': 'password'}, {'type': 'PASSWORD'}, {'type': 'file'}, {'type': 'something-new'}, {'autocomplete': 'cc-number'}, {'autocomplete': 'section-a one-time-code'}, {'name': 'card_number'}, {'id': 'cvv'}, {'placeholder': 'Card number'}, {'aria-label': 'Security code'}, {'name': 'otp'}, {'type': 'text', 'autocomplete': 'current-password'}):
            self.assertTrue(browsing.is_secret('INPUT', about), about)
        for about in ({}, {'type': 'email'}, {'type': 'search', 'name': 'q'}, {'name': 'shipping'}, {'placeholder': 'Your name'}):
            self.assertFalse(browsing.is_secret('input', about), about)
        self.assertFalse(browsing.is_secret('textarea', {'name': 'message'}))

    def test_a_click_that_costs_money(self):
        self.assertTrue(all(map(browsing.pays, ('Pay now', 'BUY', 'Place your order', 'Check-out', '𝗣𝗮𝘆 €5', 'Subscribe'))))
        self.assertFalse(any(map(browsing.pays, ('Sign in', 'Payload', 'Display', 'Buyer guide', 'Next', ''))))


class Page:
    """A tab without a window."""
    def __init__(self, by='', address='about:blank'):
        self.by, self.address, self.title, self.busy, self.back, self.on, self.dead, self.whole, self.troubles, self.refused = by, address, 'T', False, False, False, False, False, [], ''


class Pages:
    def __init__(self, form, heard, may):
        self.may, self.calls, self.opened, self.leads = may, [], [], {}
        self.pressed, self.document = 'Next', {'nodeName': '#document', 'backendNodeId': 1}
        self.about, self.nodes = {}, [node(1, 'link', 'Out'), node(2, 'textbox', 'Email')]

    def add(self, page):
        self.go(page, page.address)

    def go(self, page, address):
        address = self.leads.get(address, address)
        if page.by and not self.may(page, address):
            page.refused = address
        else:
            page.refused, page.address = '', address
            self.opened.append(address)

    def stop(self, page):
        self.calls.append('stop')

    def close(self, page):
        self.calls.append('close')

    def place(self, *where):
        self.calls.append(where)

    def call(self, page, method, **details):
        self.calls.append(method)
        if method == 'Input.dispatchMouseEvent' and details['type'] == 'mouseReleased' and 'click' in self.leads:
            self.go(page, self.leads['click'])
        return {'Accessibility.getFullAXTree': {'nodes': self.nodes}, 'Accessibility.getPartialAXTree': {'nodes': self.nodes[:1]}, 'DOM.getContentQuads': {'quads': [[0, 0, 10, 0, 10, 10, 0, 10]]}, 'Page.getFrameTree': {'frameTree': {'frame': {'id': 'f'}}}, 'Page.createIsolatedWorld': {'executionContextId': 1},
                'DOM.describeNode': {'node': {'nodeName': 'INPUT', 'attributes': [part for pair in self.about.items() for part in pair]}}, 'DOM.getDocument': {'root': self.document}, 'DOM.resolveNode': {'object': {'objectId': 'o'}}, 'Runtime.callFunctionOn': {'result': {'value': True}}, 'Runtime.evaluate': {'result': {'value': self.pressed}}}.get(method, {})


class TheBrowser(unittest.TestCase):
    def setUp(self):
        state.save_config(browser_claude=True, browser_sites=[], browser_keep=False)
        self.addCleanup(lambda: state.save_config(**{setting: settings.DEFAULTS[setting] for setting in settings.DEFAULTS if setting.startswith('browser_')}))
        for what in (mock.patch.object(web, 'Pages', Pages), mock.patch.object(web, 'Page', Page), mock.patch.object(web, 'forget_everything'), mock.patch.object(web_hand.time, 'sleep'), mock.patch.object(web_hand.aim, 'claude', lambda number: 0),
                     mock.patch.object(terminals.Asked._terminals, 'now', [{'id': ONE, 'name': 'shop', 'home': 'C:/shop', 'busy': True, 'asks': False}, {'id': TWO, 'name': 'blog', 'home': 'C:/blog', 'busy': True, 'asks': False}])):
            what.start()
            self.addCleanup(what.stop)
        self.browser = browser.Browser()
        self.browser.form, self.hand = object(), self.browser.hand
        self.hand._who = lambda program: {1: ONE, 2: TWO}.get(program, '')

    def do(self, what, program=1, **about):
        return self.hand.answer({'pid': program, 'do': what, 'about': about})

    def answering(self, *answers):
        """You click as soon as the question is there. Returns the websites that were asked about."""
        seen = []

        def click():
            for answer in answers:
                until = time.monotonic() + 5
                while not self.hand.questions and time.monotonic() < until:
                    threading.Event().wait(0.002)
                asked = self.browser.picture()['asks']
                seen.append(asked and asked['site'])
                if asked:
                    self.hand.reply(asked['id'], answer)
                    while asked['id'] in [one['id'] for one in list(self.hand.questions.values())]:
                        threading.Event().wait(0.002)
        thread = threading.Thread(target=click)
        thread.start()
        self.addCleanup(thread.join)
        return seen

    def test_your_own_pages_open_at_once(self):
        found = self.do('open', address='localhost:5173')
        self.assertIn('[1] link "Out"', found['text'])
        self.assertLess(found['text'].index(web_hand.NOT_YOURS), found['text'].index('Page: T'), 'nothing of the website stands above that')
        self.assertEqual(self.browser.pages.opened, ['http://localhost:5173'])

    def test_each_other_website_asks_you(self):
        asked = self.answering('no', 'once')
        self.assertIn('did not allow example.com', self.do('open', address='https://example.com/a')['problem'])
        self.assertIn('text', self.do('open', address='https://example.com/a'))
        self.assertEqual(asked, ['example.com'] * 2)
        self.assertIn('text', self.do('open', address='https://www.example.com/b'), 'not asked again')
        self.assertEqual(state.load_config()['browser_sites'], [], 'once is not for always')
        asked = self.answering('no')
        self.assertIn('problem', self.do('open', 2, address='https://example.com/a'), 'another project was not allowed')

    def test_always_is_kept_and_can_be_taken_back(self):
        self.answering('always')
        self.do('open', address='example.com')
        self.assertEqual(state.load_config()['browser_sites'], ['example.com'])
        self.assertIn('text', self.do('open', 2, address='example.com'))
        choices.forget_site('example.com')
        self.answering('no')
        self.assertIn('problem', self.do('open', 2, address='example.com'))

    def test_a_page_that_leads_elsewhere_is_held_back(self):
        self.do('open', address='localhost:1')
        self.browser.pages.leads['click'] = 'https://elsewhere.example/'
        asked = self.answering('no')
        self.assertIn('elsewhere.example', self.do('click', number=1)['problem'])
        self.assertEqual((asked, self.browser.pages.opened), (['elsewhere.example'], ['http://localhost:1']))
        self.browser.pages.leads = {'https://a.example/': 'https://b.example/'}
        asked = self.answering('once', 'no')
        self.assertIn('b.example', self.do('open', address='https://a.example/')['problem'])
        self.assertEqual(asked, ['a.example', 'b.example'])

    def test_no_answer_means_no(self):
        with mock.patch.object(web_hand, 'ASKED_FOR', 0.01):
            self.assertIn('has not answered', self.do('open', address='example.com')['problem'])
        self.assertEqual((self.hand.questions, self.browser.tabs), ({}, []))
        for which, answer in (('x', 'once'), ('', 'always')):
            self.assertRaises(Refused, self.hand.reply, which, answer)

    def test_only_when_it_is_allowed_and_known(self):
        self.assertIn('only for Claude Code in a terminal', self.do('open', 3, address='localhost')['problem'])
        state.save_config(browser_claude=False)
        self.assertIn('has not allowed', self.do('open', address='localhost')['problem'])
        with mock.patch.object(state, 'load_config', lambda: {**settings.DEFAULTS, 'browser_claude': 'yes'}):
            self.assertIn('problem', self.do('open', address='localhost'))
        self.assertEqual(self.browser.tabs, [])

    def test_stop_ends_it_at_once(self):
        self.do('open', address='localhost:1')
        self.assertEqual(self.browser.picture()['using'], [{'id': ONE, 'name': 'shop'}])
        self.hand.stop(ONE)
        for what in ({'do': 'read', 'about': {}}, {'do': 'click', 'about': {'number': 1}}, {'do': 'open', 'about': {'address': 'localhost'}}):
            self.assertIn('Stop', self.hand.answer({'pid': 1, **what})['problem'])
        self.assertEqual(self.browser.picture()['using'], [])
        self.assertIn('text', self.do('open', 2, address='localhost:2'), 'the other one goes on')

    def test_switched_off_ends_it_too(self):
        self.do('open', address='localhost:1')

        def switched_off(*_):
            state.save_config(browser_claude=False)
            self.browser.follow()
        with mock.patch.object(self.hand, '_arrow', switched_off):
            self.assertIn('Stop', self.do('click', number=1)['problem'])
        self.assertNotIn('Input.dispatchMouseEvent', self.browser.pages.calls)

    def test_stop_between_two_steps(self):
        self.do('open', address='localhost:1')
        with mock.patch.object(self.hand, '_arrow', lambda *_: self.hand.stop(ONE)):
            self.assertIn('Stop', self.do('click', number=1)['problem'])
        self.assertNotIn('Input.dispatchMouseEvent', self.browser.pages.calls)

    def test_stop_also_answers_the_question(self):
        threading.Timer(0.05, lambda: self.hand.stop(ONE)).start()
        self.assertIn('did not allow', self.do('open', address='example.com')['problem'])

    def test_it_writes_into_no_secret_field(self):
        self.do('open', address='localhost:1')
        self.browser.pages.about = {'type': 'password'}
        self.assertIn('password', self.do('type', number=2, text='x')['problem'])
        self.assertNotIn('Input.insertText', self.browser.pages.calls)
        self.browser.pages.about = {'type': 'text'}   # only the words beside it say what it is for
        for label in ('Card number', 'Security code', 'PIN', 'Your passwоrd', 'One time code'):
            self.browser.pages.nodes = [node(2, 'textbox', label)]
            self.do('read')
            self.assertIn('password', self.do('type', number=1, text='x').get('problem', ''), label)
        self.assertNotIn('Input.insertText', self.browser.pages.calls)
        self.browser.pages.nodes = [node(1, 'link', 'Out'), node(2, 'textbox', 'Email')]
        self.do('read')
        self.browser.pages.about = {'type': 'email'}
        self.assertIn('Written', self.do('type', number=2, text='nova', enter=True)['text'])
        self.assertIn('Input.insertText', self.browser.pages.calls)

    def test_it_does_not_read_what_you_filled_in(self):
        self.do('open', address='localhost:1')
        filled = lambda: [node(1, 'textbox', 'Number', 2, value={'value': '4111 1111'}), node(2, 'StaticText', '4111 1111', parentId='1')]
        for about, told in (({'autocomplete': 'cc-number'}, False), ({'type': 'text'}, True)):
            self.browser.pages.about, self.browser.pages.nodes = about, filled()
            self.assertEqual('4111' in self.do('read')['text'], told, about)
        editor = lambda words: [node(1, 'generic', '', 2, value={'value': words}, properties=[{'name': 'editable', 'value': {'value': 'richtext'}}]), node(2, 'StaticText', words, parentId='1')]
        self.browser.pages.about = {}
        for nodes, told in ((lambda: editor('4111 1111 1111 1111'), False), (lambda: editor('plain 4111'), True), (lambda: [node(1, 'textbox', 'Thing', value={'value': '4111111111111111'})], False)):
            self.browser.pages.nodes = nodes()
            read = self.do('read')['text']
            self.assertEqual(('4111' in read, browsing.HIDDEN in read), (told, not told), 'known by the number itself')
        shown = {'cssVisualViewport': {'clientWidth': 9, 'clientHeight': 9, 'pageX': 0, 'pageY': 0}, 'data': 'abcd'}
        real = self.browser.pages.call
        with mock.patch.object(self.browser.pages, 'call', lambda page, method, **more: shown if method.startswith('Page.') else real(page, method, **more)):
            for about, seen in (({'autocomplete': 'cc-number'}, False), ({'type': 'text'}, True), ({'type': 'password'}, True)):   # a password is only dots there
                self.browser.pages.about, self.browser.pages.nodes = about, filled()
                self.assertEqual('picture' in self.do('look'), seen, about)
            self.browser.pages.about, self.browser.pages.nodes = {'type': 'text'}, [node(1, 'textbox', 'Card number', value={'value': '4111'})]
            self.assertNotIn('picture', self.do('look'), 'only the words beside it say what it is')
            self.browser.pages.nodes = editor('4111 1111 1111 1111')
            self.assertNotIn('picture', self.do('look'), 'nor is a card in an editor')
            self.browser.pages.nodes = []
            frame = lambda number, **more: {'nodeName': 'IFRAME', 'backendNodeId': number, **more}
            self.browser.pages.document = {'nodeName': '#document', 'children': [frame(5), {'nodeName': 'DIV', 'shadowRoots': [{'nodeName': '#x', 'children': [frame(6, frameId='g', contentDocument={'children': [frame(7)]})]}]}]}
            inside, closed = self.hand._frames(ONE)
            self.assertEqual((inside, sorted(closed)), ([{'frameId': 'g'}], [(5, ''), (7, 'g')]))
            done, hides = [], True
            with mock.patch.object(self.hand, '_held', lambda number, thing, frame: thing), mock.patch.object(self.hand, '_does', lambda call, thing, does, *more: done.append((thing, does is web_hand.HIDE)) or [[], hides]), mock.patch.object(self.hand, '_photo', side_effect=[web_hand.Gone('x'), 'abcd']):
                self.assertIn('problem', self.do('look'))
                self.assertIn('left out', self.do('look')['text'])
            self.assertEqual(sorted(done), sorted([(5, True), (7, True), (5, False), (7, False)] * 2), 'hidden, and shown again also after a fault')
            hides, done = False, []
            with mock.patch.object(self.hand, '_held', lambda number, thing, frame: thing), mock.patch.object(self.hand, '_does', lambda call, thing, does, *more: done.append((thing, does is web_hand.HIDE)) or [[], hides]), mock.patch.object(self.hand, '_photo') as photo:
                self.assertIn('no picture', self.do('look')['problem'])
                photo.assert_not_called()
            self.assertEqual([hidden for _, hidden in done], [True, False], 'and it is shown again')
            still = []
            with mock.patch.object(self.hand, '_photo', lambda number: self.hand.stop(number) or self.hand._call(number, 'x')), mock.patch.object(self.browser.pages, 'call', lambda page, method, **more: still.append(more['value']) or {} if method.startswith('Emulation.') else still.append(more['functionDeclaration'] == web_hand.HIDE) or {'result': {'value': [[], True]}} if method == 'Runtime.callFunctionOn' else real(page, method, **more)):
                self.assertIn('problem', self.do('look'))
            self.assertEqual(still, [True, True, True, False, False, False], 'the page stands still, both parts are hidden; after Stop both are shown again and it goes on')
        self.hand.stopped.clear()
        self.browser.pages.nodes = filled()
        with mock.patch.object(self.hand, '_about', side_effect=web_hand.Gone('x')):
            self.assertNotIn('4111', self.do('read')['text'], 'not known means no')

    def test_it_spends_nothing_on_a_website(self):
        state.save_config(browser_sites=['shop.example'])
        self.do('open', address='shop.example')
        self.browser.pages.nodes = [node(1, 'button', 'Pay now')]
        self.do('read')
        self.assertIn('spend money', self.do('click', number=1)['problem'])
        self.browser.pages.pressed = 'Card Pay now'   # the same with a key
        for key in ('Enter', 'Space'):
            self.assertIn('spend money', self.do('press', key=key)['problem'])
        self.browser.pages.pressed = None
        self.assertIn('spend money', self.do('press', key='Enter')['problem'], 'not known means no')
        self.browser.pages.nodes = [node(1, 'textbox', 'Email')]
        self.do('read')
        self.browser.pages.pressed = 'Email Buy'
        self.assertIn('spend money', self.do('type', number=1, text='x', enter=True)['problem'])
        self.assertIn('text', self.do('press', key='Tab'))
        self.browser.pages.nodes = [node(1, 'button', 'Pay now')]
        self.do('open', address='localhost:1')
        self.assertIn('Clicked', self.do('click', number=1)['text'], 'your own shop has to be tried out')
        self.assertIn('Pressed', self.do('press', key='Enter')['text'])
        self.browser.pages.pressed = None
        self.assertIn('problem', self.do('press', key='Enter'), 'the shop of somebody else inside your page')

    def test_what_is_not_possible_is_said(self):
        self.assertIn('No page', self.do('read')['problem'])
        self.do('open', address='localhost:1')
        for what, about in (('click', {'number': 99}), ('click', {'number': True}), ('click', {}), ('type', {'number': 2, 'text': 5}), ('press', {'key': 'F12'}), ('go', {'where': 'x'}), ('format', {}), ('open', {'address': ''}), ('read', {'number': 1})):
            self.assertIn('problem', self.do(what, **about), what)

    def test_your_page_stays_in_front(self):
        asked = browser.Asked()
        with mock.patch.object(browser.Asked, '_browser', self.browser):
            asked.browser_go('example.com')
            asked.browser_place([0, 0, 500, 500])
            mine = self.browser.here
            self.do('open', address='localhost:1')
            self.assertIs(self.browser.here, mine, 'you read a website of your own')
            asked.browser_place(None)
            self.do('open', address='localhost:1')
            self.assertEqual(self.browser.here.by, ONE)
            self.assertEqual(len(self.browser.tabs), 2, 'one tab for each Claude')

    def test_a_link_in_a_terminal_is_never_a_search(self):
        asked = browser.Asked()
        with mock.patch.object(browser.Asked, '_browser', self.browser):
            for words in ('file:///C:/secret/plan.txt', 'C:\\secret', 'javascript:1', 'two words', '', None, f'https://good.com{AT}bad.com/', 'example.com'):
                self.assertIn('problem', asked.browser_go(words, True), words)
            self.assertEqual(self.browser.tabs, [])
            asked.browser_go('HTTPS://example.com/a', True)
        self.assertEqual(self.browser.pages.opened, ['https://example.com/a'])

    def test_clear_says_when_it_did_not_work(self):
        with mock.patch.object(web, 'forget_everything', return_value=False):
            self.assertRaises(Refused, self.browser.forget)

    def test_what_the_page_may_ask(self):
        asked = browser.Asked()
        with mock.patch.object(browser.Asked, '_browser', self.browser), mock.patch.object(browser.programs, 'open_address', return_value=True) as own:
            self.assertEqual(len(asked.browser()['tabs']), 1)
            self.assertIn('problem', asked.browser_does('mine'), 'nothing is open')
            asked.browser_go('localhost:5173')
            asked.browser_go('http://localhost:5173/', True)
            self.assertEqual(len(self.browser.tabs), 1, 'the same page is not opened twice')
            asked.browser_go('https://example.com', True)
            self.assertEqual(len(self.browser.tabs), 2)
            asked.browser_does('mine')
            own.assert_called_once_with('https://example.com')
            for wrong in ([1, 2, 3], ['1', 2, 3, 4], [float('nan')] * 4, [1e9] * 4, 'abcd', {'x': 1}):
                self.assertIn('problem', asked.browser_place(wrong), wrong)
            self.assertIn('problem', asked.browser_place([0, 0, 9, 9], [[0] * 4] * 99))
            self.assertIn('problem', asked.browser_place([0, 0, 9, 9], [], -1))
            for what in (lambda: asked.browser_tab('show', 'x'), lambda: asked.browser_tab('x'), lambda: asked.browser_does('x'), lambda: asked.browser_reply('x', 'always')):
                self.assertIn('problem', what())
            for tab in list(self.browser.tabs):
                asked.browser_tab('shut', tab.id)
            self.assertEqual((self.browser.tabs, self.browser.here), ([], None))

    def test_last_pages_are_kept_only_while_you_stay_signed_in(self):
        page = Page(address='https://example.com/x')
        self.browser.tabs = [browser.Tab(page)]
        for keep in (True, False):
            state.save_config(browser_keep=keep)
            self.browser.heard('named', page, '')
            self.browser.keep_last()
            self.assertEqual((browser.LAST.exists(), bool(self.browser._kept())), (keep, keep))
        state.save_config(browser_keep=True)
        self.browser.keep_last()
        state.save_config(browser_keep=False)
        self.browser.form = None
        self.browser.tidy()
        self.assertFalse(browser.LAST.exists(), 'nor after you changed your mind')
        self.browser.last = []
        self.browser.heard('named', Page(ONE, 'https://example.com/claude'), '')
        self.assertEqual(self.browser.last, [], 'what Claude opened is not among your pages')

    def test_nothing_of_the_websites_stays(self):
        web.FOLDER.mkdir(parents=True, exist_ok=True)
        self.addCleanup(web.FOLDER.rmdir)
        self.browser.tidy()
        web.forget_everything.assert_not_called()   # the window is still open
        self.browser.form = None
        self.browser.tidy()
        web.forget_everything.assert_called_once()
        state.save_config(browser_keep=True)
        self.browser.tidy()
        web.forget_everything.assert_called_once()

    def test_the_page_is_told_once(self):
        told, turns = [], iter([True, True, True, False])
        self.browser.keys, self.browser.said = ['ctrl+l'], ['x']
        self.browser.news.set()
        with mock.patch.object(self.browser.news, 'wait'), mock.patch.object(self.browser.door, 'open'):
            self.browser.watch(lambda *what: told.append(what[0]), lambda: next(turns))
        self.assertEqual(told, ['browser', 'browser_key', 'browser_says'])

    def test_a_link_for_a_new_window_becomes_a_tab(self):
        first = browser.Tab(Page(address='https://a.example/'))
        self.browser.tabs, self.browser.here = [first, browser.Tab()], first
        fresh = Page(address='https://b.example/')
        self.browser.heard('wants', fresh, first.page)
        self.assertEqual((self.browser.tabs[1].page, self.browser.here.page), (fresh, fresh))


class TheWayToTheApp(unittest.TestCase):
    def test_only_with_the_key(self):
        door = web_door.Door(lambda asked: {'text': asked['do'].upper()})
        door.open()
        try:
            self.assertEqual(web_door.ask(do='read', pid=1, about={}), {'text': 'READ'})
            right = web_door.DOOR.read_text(encoding='utf-8')
            web_door.DOOR.write_text(json.dumps({**json.loads(right), 'key': '00' * 32}), encoding='utf-8')
            self.assertRaises(OSError, web_door.ask, do='read', pid=1, about={})
            web_door.DOOR.write_text(right, encoding='utf-8')
            self.assertEqual(web_door.ask(do='read', pid=1, about={}), {'text': 'READ'}, 'and it goes on after a wrong one')
        finally:
            door.close()
        self.assertFalse(web_door.DOOR.exists())
        self.assertRaises(OSError, web_door.ask, do='read', pid=1, about={})

    def say(self, message, inside=True, answer=None):
        out = io.BytesIO()
        with mock.patch.object(web_tools.sys, 'stdout', SimpleNamespace(buffer=out)), mock.patch.object(web_tools, 'in_the_app', lambda: inside), mock.patch.object(web_tools.web_door, 'ask', side_effect=answer if callable(answer) else lambda **_: answer), \
                mock.patch.object(web_tools.threading, 'Thread', lambda target, args=(), daemon=None: SimpleNamespace(start=lambda: target(*args))):
            web_tools.answer(message)
        return [json.loads(line) for line in out.getvalue().splitlines()]

    def test_what_claude_code_is_told(self):
        self.assertEqual(self.say({'id': 1, 'method': 'initialize', 'params': {'protocolVersion': 'x'}})[0]['result']['protocolVersion'], 'x')
        self.assertEqual(self.say({'method': 'notifications/initialized'}), [])
        self.assertEqual(len(self.say({'id': 2, 'method': 'tools/list'})[0]['result']['tools']), 8)
        self.assertEqual(self.say({'id': 2, 'method': 'tools/list'}, inside=False)[0]['result']['tools'], [], 'outside of the app it costs nothing')
        self.assertIn('error', self.say({'id': 3, 'method': 'resources/list'})[0])
        self.assertEqual(self.say({'id': 4, 'method': 'ping'})[0]['result'], {})

    def test_a_tool_is_called(self):
        call = {'id': 5, 'method': 'tools/call', 'params': {'name': 'browser_look', 'arguments': {}}}
        self.assertEqual([part['type'] for part in self.say(call, answer={'text': 'x', 'picture': 'abcd'})[0]['result']['content']], ['text', 'image'])
        self.assertTrue(self.say(call, answer={'problem': 'no'})[0]['result']['isError'])

        def closed(**_):
            raise OSError('x')
        self.assertIn('closed', self.say(call, answer=closed)[0]['result']['content'][0]['text'])
        self.assertTrue(self.say({**call, 'params': {'name': 'browser_format'}})[0]['result']['isError'])

    def test_every_tool_leads_to_something(self):
        for tool in web_tools.TOOLS:
            self.assertTrue(callable(getattr(web_hand.Hand, tool['name'].removeprefix('browser_'))), tool['name'])
        press = next(tool for tool in web_tools.TOOLS if tool['name'] == 'browser_press')
        self.assertEqual(set(press['inputSchema']['properties']['key']['enum']), set(browsing.KEYS))

    def test_the_program_itself_starts(self):
        done = subprocess.run(state.python('web_tools'), input=b'nonsense\n[]\n{"id": 1, "method": "tools/list"}\n', capture_output=True, timeout=30)
        self.assertEqual(json.loads(done.stdout)['result']['tools'], [], done.stderr[-500:])

    def test_claude_code_is_told_and_only_a_copy_in_a_trial(self):
        asked = []

        def run(command, **how):
            asked.append((command[1:5], command[-1], how['env']['CLAUDE_CONFIG_DIR']))
            return SimpleNamespace(returncode=0)
        with mock.patch.object(claude_settings, 'program', lambda: 'claude.exe'), mock.patch.object(claude_settings.subprocess, 'run', run):
            self.assertTrue(claude_settings.browser_tools(True))
        self.assertEqual([one[0] for one in asked], [['mcp', 'remove', '--scope', 'user'], ['mcp', 'add', '--scope', 'user']])
        self.assertEqual((asked[1][1], asked[1][2]), ('web_tools', str(state.HOME)))
        with mock.patch.object(claude_settings, 'program', lambda: None):
            self.assertFalse(claude_settings.browser_tools(True))

    def test_off_counts_also_when_claude_code_cannot_be_told(self):
        with mock.patch.object(claude_settings, 'browser_tools', return_value=False):
            state.save_config(browser_claude=False)
            self.assertRaises(Refused, choices.browser_claude, True)
            self.assertFalse(state.load_config()['browser_claude'])
            state.save_config(browser_claude=True)
            choices.change('browser_claude', False)
            self.assertFalse(state.load_config()['browser_claude'])


class TheEngine(unittest.TestCase):
    def test_only_the_browser_has_a_way_out(self):
        """The app's own page keeps none, also when something goes wrong on the way."""
        with mock.patch.dict(os.environ, {web.SHUT: 'shut'}):
            with web._with_internet():
                self.assertNotIn(web.SHUT, os.environ)
            self.assertEqual(os.environ[web.SHUT], 'shut')
            with self.assertRaises(ValueError), web._with_internet():
                raise ValueError
            self.assertEqual(os.environ[web.SHUT], 'shut')

    def test_the_name_of_the_switch_is_the_same(self):
        self.assertIn(f"'{web.SHUT}'", (state.ROOT / 'friday' / 'ui' / 'app.py').read_text(encoding='utf-8'))

    def test_what_went_wrong_on_a_page(self):
        self.assertEqual(web._error({'exceptionDetails': {'exception': {'description': 'ReferenceError: x\n at y'}, 'url': 'http://localhost/login.js', 'lineNumber': 40}}), 'error: ReferenceError: x (login.js, line 41)')
        self.assertEqual((web._console({'type': 'error', 'args': [{'value': 'a'}, {'description': 'b'}]}), web._console({'type': 'log'})), ('error: a b', ''))
        self.assertEqual([web._answer({'response': {'status': status, 'url': url}}) for status, url in ((404, 'http://x/a'), (200, 'http://x/a'), (404, 'http://x/favicon.ico'))], ['404 for http://x/a', '', ''])
        page = web.Page()
        for i in range(100):
            page.trouble(f'{i} ' + 'x' * 999)
        self.assertEqual((len(page.troubles), len(page.troubles[0])), (web.MOST_TROUBLES, web.LONGEST_TROUBLE))

    def test_which_programs_answer(self):
        import socket
        with socket.socket() as held:
            held.bind(('127.0.0.1', 0))
            held.listen()
            self.assertIn((held.getsockname()[1], os.getpid()), ports.listening())


if __name__ == '__main__':
    sys.exit(unittest.main())
