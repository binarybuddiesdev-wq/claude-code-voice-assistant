"""Projects and their tabs, and what the list of Claudes says about each. Nothing here starts a terminal or opens a window."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_friday  # noqa: F401  it sets the temporary folder before the assistant's code is loaded
from friday.logic import channel, extras, listener, prompts, terminals
from friday.outside import changes, keeper, state, window
from friday.rules import shells

A, B, C, D = (letter * 12 for letter in 'abcd')


def keep(*ones):
    state.write_atomic(terminals.LIST, json.dumps({'terminals': [{'id': number, 'name': name, 'folder': folder, 'shell': 'cmd', **more} for number, name, folder, more in ones]}))


def kept(*what):
    return [tuple(one[each] for each in what) for one in terminals._kept()['terminals']]


class Tabs(unittest.TestCase):
    def setUp(self):
        self.addCleanup(state.remove, terminals.LIST)
        self.all = terminals.Terminals()
        keep((A, 'shop', 'C:\\shop', {'tab': ''}), (B, 'notes', 'C:\\notes', {'tab': ''}), (C, 'shop', 'c:\\SHOP', {'tab': 'Tests'}), (D, 'shop', 'C:\\shop', {'tab': ''}))

    def test_a_list_from_before_there_were_tabs_keeps_the_names_that_you_chose(self):
        keep((A, 'shop', 'C:\\shop', {}), (B, 'shop 2', 'C:\\shop', {}), (C, 'Website', 'C:\\shop', {}), (D, 'my notes', 'C:\\notes', {}))
        self.assertEqual(kept('name', 'tab'), [('shop', ''), ('shop', ''), ('shop', 'Website'), ('my notes', '')])
        terminals._save(terminals._kept())
        self.assertEqual(kept('name', 'tab'), [('shop', ''), ('shop', ''), ('shop', 'Website'), ('my notes', '')], 'the second time nothing changes')

    def test_a_new_name_is_for_the_whole_project_and_for_no_other(self):
        self.all.rename(C, 'My shop')
        self.assertEqual(kept('name'), [('My shop',), ('notes',), ('My shop',), ('My shop',)])
        self.all.rename(B, 'My shop')
        self.assertEqual(kept('name')[1], ('My shop 2',))

    def test_a_tab_has_a_name_of_its_own_until_you_empty_it(self):
        self.all.name_tab(D, 'Tests')
        self.assertEqual(kept('tab'), [('',), ('',), ('Tests',), ('Tests 2',)])
        self.all.name_tab(C, '<b>\u200b')
        self.all.name_tab(D, ' \n')
        self.assertEqual(kept('tab'), [('',), ('',), ('b',), ('',)])

    def test_tabs_change_places_only_inside_their_project(self):
        for held, beside, after, order in ((D, A, False, [D, B, A, C]), (D, C, True, [A, B, C, D]), (C, C, True, [A, B, C, D]), (A, B, True, [A, B, C, D]), (A, 'x', True, [A, B, C, D])):
            self.all.move_tab(held, beside, after)
            self.assertEqual([number for number, in kept('id')], order, (held, beside, after))
        with self.assertRaises(channel.Refused):
            self.all.move_tab('e' * 12, A, True)

    def test_the_project_stays_where_it_is_when_its_first_tab_ends(self):
        with mock.patch.object(keeper, 'ask', side_effect=OSError), mock.patch.object(keeper, 'forget', create=True):
            self.all.end(A)
        self.assertEqual([number for number, in kept('id')], [C, B, D])

    def test_a_click_on_something_finished_finds_its_project_or_says_so(self):
        with mock.patch.object(terminals, 'recent', return_value=[('blog', 'C:\\blog', 'Today'), ('notes', 'D:\\old\\notes', 'Today')]):
            self.assertEqual(self.all.project('shop'), {'id': A})
            self.assertEqual(self.all.project('blog'), {'folder': 'C:\\blog'})
            for name in ('notes', 'nothing', '?', ''):   # two folders with one name: nothing is guessed
                with self.assertRaises(channel.Refused, msg=name):
                    self.all.project(name)

    def test_an_unknown_terminal_changes_nothing(self):
        before = terminals._kept()
        page = terminals.Asked.__new__(terminals.Asked)
        page._terminals = self.all
        with mock.patch.object(self.all, 'look', return_value=[]):
            for strange in ('e' * 12, [], None, 5):
                page.terminal_pin(strange, True)
                page.terminal_seen(strange)
        self.assertEqual(terminals._kept(), before)

    def test_what_the_page_asks_for(self):
        page = terminals.Asked.__new__(terminals.Asked)
        page._terminals = self.all
        with mock.patch.object(self.all, 'look', return_value=[]):
            self.assertEqual([page.terminal_tab(D, 'x' * 500), page.terminal_move(D, A, 'yes'), page.terminal_pin(B, 1), page.terminal_pin(A, True), page.terminal_seen(A)], [{'list': []}] * 4 + [None])
            for refused in (page.terminal_tab('../x', 'a'), page.terminal_move(None, A, True), page.terminal_project({'a': 1})):
                self.assertIn('problem', refused)
        self.assertEqual(kept('id', 'pin'), [(D, False), (B, False), (A, True), (C, False)])   # only true is a yes, for `after` and for the pin
        self.assertLessEqual(max(len(tab) for tab, in kept('tab')), shells.LONGEST_NAME)


class WhatGoesOn(unittest.TestCase):
    def setUp(self):
        self.addCleanup(state.remove, terminals.LIST)
        self.all = terminals.Terminals()

    def follow(self, one, state_, asks=False, busy=False, away=False):
        self.all._follow(one, {'state': state_, 'asks': asks, 'busy': busy}, away)
        return one

    def test_from_the_first_word_to_the_end(self):
        one = {**terminals.NO_NEWS}
        self.follow(one, 'claude')
        self.assertEqual((one['mood'], one['done'], one['fresh']), ('idle', '', False), 'one that was just opened has not finished anything')
        begun = self.follow(one, 'claude', busy=True)['begun']
        self.assertEqual((one['mood'], self.follow(one, 'claude', asks=True, busy=True)['mood'], one['begun']), ('busy', 'wants', begun))
        self.follow(one, 'claude', busy=True)
        self.follow(one, 'claude')
        self.assertRegex(one['done'], r'^\d\d:\d\d$')
        self.assertTrue(one['fresh'] and one['since'])
        self.follow(one, 'claude', busy=True)
        self.assertEqual((one['done'], one['fresh']), ('', False), 'new work begins')
        self.follow(one, 'shell')
        self.assertEqual((one['mood'], one['done']), ('shell', ''))

    def test_what_ended_while_the_app_was_closed_has_no_made_up_time(self):
        one = self.follow({**terminals.NO_NEWS, 'mood': 'busy', 'since': 5, 'begun': 5}, 'claude', away=True)
        self.assertEqual((one['done'], one['since'], one['fresh']), ('while you were away', 0, True))

    def results(self, *ones, lines=()):
        found = [{'id': one['id'], 'result': ''} for one in ones]
        with mock.patch.object(extras, 'ask', return_value=[(time.strftime('%Y-%m-%d'), list(lines))]):
            self.all._results(ones, found)
        return [one['result'] for one in found]

    def test_the_result_stands_only_where_one_claude_alone_can_have_said_it(self):
        now = int(time.time())
        clock = time.strftime('%H:%M', time.localtime(now))
        one = lambda number, folder, **more: {'id': number, 'folder': folder, 'claude': True, 'done': clock, 'since': now, 'begun': now, **more}
        line = f'{clock} [shop] The tests pass. <b>\u202e'
        self.assertEqual(self.results(one(A, 'C:\\shop'), one(B, 'C:\\notes'), lines=[f'{clock} [shop] An earlier one', line]), ['The tests pass. b', ''])
        self.assertEqual(self.results(one(A, 'C:\\shop'), one(B, 'D:\\shop'), lines=[line]), ['', ''], 'two projects of one name')
        self.assertEqual(self.results(one(A, 'C:\\shop', done=''), lines=[line]), [''], 'it still works')
        self.assertEqual(self.results(one(A, 'C:\\shop', since=now - 500, begun=now - 900), lines=[line]), [''], 'much too late')
        self.assertEqual(self.results(one(A, 'C:\\shop', since=0, begun=now - 60), lines=[line]), ['The tests pass. b'], 'while the app was closed')

    def test_what_you_deleted_is_not_kept_here(self):
        keep((A, 'shop', 'C:\\shop', {'done': '10:00', 'result': 'SECRETWORD'}))
        self.assertNotIn('result', terminals._kept()['terminals'][0])
        self.assertEqual(self.results({'id': A, 'folder': 'C:\\shop', 'claude': True, 'done': '10:00', 'since': 0, 'begun': 0}), [''])

    def test_damaged_news_are_no_news(self):
        keep((A, 'shop', 'C:\\shop', {'tab': 7, 'pin': 'yes', 'mood': 5, 'since': '5', 'begun': True, 'done': ['x'], 'fresh': 1}))
        one = terminals._kept()['terminals'][0]
        self.assertEqual({what: one[what] for what in ('pin', 'mood', 'since', 'begun', 'done', 'fresh')}, {'pin': False, **{what: usual for what, usual in terminals.NO_NEWS.items()}})

    def test_the_one_that_just_got_your_message(self):
        self.addCleanup(state.remove, state.NAMED)
        self.all.claudes = {A: 44, B: 0}
        for written, found in (('44', A), ('45', ''), ('0', ''), ('x', ''), ('', '')):
            state.write_atomic(state.NAMED, written)
            self.assertEqual(self.all._just_named(), found, written)
        state.write_atomic(state.NAMED, '44')
        os.utime(state.NAMED, (time.time() - 60,) * 2)
        self.assertEqual(self.all._just_named(), '')

    def test_what_claude_code_says_it_works_on(self):
        self.assertEqual([shells.task(title) for title in ('✳ Fix the total', '⠐ Fix <b>\u202e it', '✳ Claude Code', 'C:\\shop', '', '* x', 'npm test')], ['Fix the total', 'Fix b it', '', '', '', 'x', ''])
        self.assertLessEqual(len(shells.task('✳ ' + 'word ' * 200)), shells.LONGEST_TASK)

    def test_the_branch_is_read_without_git_and_never_guessed(self):
        folder = Path(tempfile.mkdtemp(dir=state.ROOT / 'tests')).resolve()
        head = folder / '.git' / 'HEAD'
        head.parent.mkdir()
        try:
            for name in ('objects', 'refs'):
                (head.parent / name).mkdir()
            for text, found in (('ref: refs/heads/main\n', 'main'), ('ref: refs/heads/a/b', 'a/b'), ('1' * 40, ''), ('ref: refs/heads/a\x1bb', ''), ('', '')):
                head.write_bytes(text.encode())
                self.assertEqual(changes.branch(str(folder)), found, text)
            head.unlink()
            self.assertEqual(changes.branch(str(folder)), '')
        finally:
            for name in ('objects', 'refs'):
                (head.parent / name).rmdir()
            state.remove(head)
            head.parent.rmdir()
            folder.rmdir()


class WhichQuestionIsSmall(unittest.TestCase):
    """The hook decides it, never the page: only for such a question there are a Yes and a No in the list."""
    SMALL, RISKY = {'command': 'npm test'}, {'command': 'git push'}

    def setUp(self):
        self.mark = state.ASKING / 'one'
        self.addCleanup(self.clear)
        for patch in (mock.patch.object(window, 'claude_above', return_value=44), mock.patch.object(prompts, 'alert')):
            patch.start()
            self.addCleanup(patch.stop)

    def clear(self):
        for mark in (self.mark, state.SEVERAL / 'one', state.BUSY / 'one'):
            state.remove(mark)

    def later(self):
        for mark in (self.mark, state.SEVERAL / 'one'):
            if mark.exists():
                os.utime(mark, (time.time() - 60,) * 2)

    def message(self):
        with mock.patch.object(prompts, 'tell'):
            prompts.on_prompt({'session_id': 'one', 'prompt': 'go on'})

    def ask(self, details, tool='Bash'):
        prompts.on_ask({'session_id': 'one', 'tool_name': tool, 'tool_input': details, 'cwd': str(state.ROOT)})
        return state.is_small(self.mark)

    def shown(self, kind='permission_prompt'):
        prompts.on_shown({'session_id': 'one', 'notification_type': kind})
        return state.is_small(self.mark)

    def test_the_same_ones_as_by_voice(self):
        for details, small in ((self.SMALL, True), (self.RISKY, False), ({'command': 'npm test; git push'}, False), ({'command': 'npm test\n────────\ngit push'}, False), ({'command': 'npm test ─────'}, False), ({'command': 'npm test', 'description': 'a\n────────'}, False), ({}, False)):
            self.clear()
            self.assertIs(self.ask(details), small, details)
            self.assertIs(self.shown(), small, details)
            self.assertTrue(self.mark.exists(), 'that something is asked is known in any case')

    def test_not_when_a_second_one_came_before_the_first_was_over(self):
        for first, second in ((self.SMALL, self.RISKY), (self.RISKY, self.SMALL), (self.SMALL, self.SMALL)):
            self.clear()
            self.ask(first)
            self.assertFalse(self.ask(second), (first, second))
            self.assertFalse(self.shown(), (first, second))
            state.remove(self.mark)   # one of them was answered; the other one still stands there
            self.assertFalse(self.ask(self.SMALL), 'a third one')

    def test_only_a_message_of_yours_shows_that_none_is_open(self):
        for end in (lambda: prompts.finish({'session_id': 'one'}), lambda: prompts.on_prompt({'session_id': 'one', 'prompt': f'{state.AUTOMATED[0] if isinstance(state.AUTOMATED, tuple) else state.AUTOMATED} x'})):
            self.clear()
            self.ask(self.RISKY)   # of a helper in the background, which waits also when the work of Claude is over
            with mock.patch.object(prompts, 'tell'):
                end()
                self.assertFalse(self.mark.exists())
                self.assertFalse(self.ask(self.SMALL))
            self.later()
            state.remove(state.BUSY / 'one')
            self.message()
            state.remove(state.BUSY / 'one')
            self.assertTrue(self.ask(self.SMALL))

    def test_a_message_that_waited_in_the_queue_shows_nothing(self):
        self.ask(self.SMALL)
        self.ask(self.RISKY)
        state.remove(self.mark)   # one was answered, the other one is still there
        self.later()
        state.write_atomic(state.BUSY / 'one', 'yours')
        self.message()
        self.assertFalse(self.ask(self.SMALL), 'sent while Claude worked')
        prompts.finish({'session_id': 'one'})
        self.message()
        self.assertFalse(self.ask(self.SMALL), 'it went off just when the work ended')

    def test_nor_does_a_new_start_of_the_assistant(self):
        self.ask(self.RISKY)
        listener.clear_leftovers()
        self.assertFalse(self.mark.exists())
        self.assertFalse(self.ask(self.SMALL))
        state.forget_leftovers({44})
        self.assertTrue((state.SEVERAL / 'one').exists())
        state.forget_leftovers({45})
        self.assertFalse((state.SEVERAL / 'one').exists(), 'its window was closed')

    def test_not_for_another_kind_of_question(self):
        self.assertTrue(self.ask(self.SMALL))
        for kind in ('elicitation_dialog', '', None):
            self.assertFalse(self.shown(kind), kind)
            self.assertFalse(self.shown(), 'and it does not become small again')
        state.remove(self.mark)
        self.assertFalse(self.shown(), 'no hook has looked at this one')

    def test_an_error_while_it_is_looked_at_means_no(self):
        with mock.patch('friday.rules.permission.question_for', side_effect=ValueError), self.assertRaises(ValueError):
            self.ask(self.SMALL)
        self.assertFalse(state.is_small(self.mark))


if __name__ == '__main__':
    unittest.main()
