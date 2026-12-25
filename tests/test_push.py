"""The lock before a push: without a finished security review git refuses it. Tried with a real git in folders of its own."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import reviewed  # noqa: E402  it is in the folder tools

RESOLVED = '[{}] Commit review: 1/1 sha(s) resolved, 3 files\n'
BEGUN = '[2026-12-25 16:00:00.000] Commit review: reflog shows 1 fresh unreviewed commit(s) ({}...)\n'
NOTHING, OVER = '[t] Commit review: no security issues found\n', '[t] Review usage: review=commit session=x\n'


class ThePush(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve()
        for name, value in (('ROOT', self.root), ('LOG', self.root / 'log.txt')):
            patch = mock.patch.object(reviewed, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        quiet = mock.patch.dict(os.environ, {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', **{f'GIT_{who}_{what}': 'x@example.org' for who in ('AUTHOR', 'COMMITTER') for what in ('NAME', 'EMAIL')}})
        quiet.start()
        self.addCleanup(quiet.stop)
        for name in ('GIT_DIR', 'GIT_INDEX_FILE', 'GIT_WORK_TREE'):   # set while a hook runs these tests
            os.environ.pop(name, None)
        reviewed.git('init', '-q', '-b', 'main')
        self.first = self.commit('friday/x.py')

    def commit(self, name, text='x'):
        file = self.root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding='utf-8')
        reviewed.git('add', name)
        reviewed.git('commit', '-q', '-m', name)
        return reviewed.git('rev-parse', 'HEAD')

    def push(self, commit, there='0' * 40, branch='main'):
        with mock.patch('builtins.print'):
            reviewed.before_push(f'refs/heads/{branch} {commit} refs/heads/{branch} {there}\n', 'origin')

    def log(self, text):
        reviewed.LOG.write_text(text, encoding='utf-8')

    def run_it(self, *words):
        with mock.patch('builtins.print'), mock.patch.object(sys, 'stdout'):
            reviewed.main(list(words))

    def test_code_waits_for_its_review(self):
        with self.assertRaises(SystemExit):
            self.push(self.first)
        for log in ('', BEGUN.format(self.first[:12]), NOTHING + OVER, BEGUN.format('0' * 12) + NOTHING + OVER):   # none, still going on, an older one, that of another commit
            self.log(log)
            with self.assertRaises(SystemExit):
                self.run_it()
            with self.assertRaises(SystemExit):
                self.push(self.first)
        self.log(BEGUN.format(self.first[:12]) + NOTHING + OVER)
        self.run_it()
        self.push(self.first)

    def test_the_result_of_another_commit_does_not_count(self):
        mine, other = BEGUN.format(self.first[:12]), BEGUN.format('0' * 12)
        early, late = RESOLVED.format('2026-12-25 15:59:00.000'), RESOLVED.format('2026-12-25 15:00:00.000')
        self.assertEqual(reviewed.result(self.first, mine + other + NOTHING + OVER), reviewed.NOT_YET)
        self.assertEqual(reviewed.result(self.first, early + mine + NOTHING + OVER), reviewed.NOT_YET)   # the one before may still have been going on
        self.assertEqual(reviewed.result(self.first, early + early + OVER + mine + NOTHING + OVER), reviewed.NOT_YET)   # one of two
        self.assertEqual(reviewed.result(self.first, early + NOTHING + OVER + mine + NOTHING + OVER), reviewed.CLEAN)
        self.assertEqual(reviewed.result(self.first, late + mine + NOTHING + OVER), reviewed.CLEAN)      # that one broke off long ago

    def test_what_another_place_has_was_not_reviewed_for_this_one(self):
        reviewed.git('update-ref', 'refs/remotes/somebody/main', self.first)
        with self.assertRaises(SystemExit):
            self.push(self.first)
        reviewed.git('update-ref', 'refs/remotes/origin/main', self.first)
        self.run_it('--green', '51818795254')
        self.push(self.first)

    def test_findings_need_an_answer_in_words(self):
        self.log(BEGUN.format(self.first[:12]) + OVER)
        for words in ((), ('--answered',), ('--answered', 'yes'), ('--by-hand', 'I looked at all of it myself')):
            with self.assertRaises(SystemExit):
                self.run_it(*words)
        with self.assertRaises(SystemExit):
            self.push(self.first)
        self.run_it('--answered', 'all three fixed in this commit')
        self.push(self.first)

    def test_without_the_plugin_it_goes_by_hand(self):
        self.run_it('--by-hand', 'the whole skill, nothing was found')
        self.push(self.first)

    def test_a_changed_commit_needs_a_new_review(self):
        self.run_it('--by-hand', 'the whole skill, nothing was found')
        with self.assertRaises(SystemExit):
            self.push(self.commit('friday/x.py', 'other'))

    def test_guides_go_without_but_not_what_tells_claude_what_to_do(self):
        self.run_it('--by-hand', 'the whole skill, nothing was found')
        self.push(self.commit('docs/USAGE.md'))
        self.push('0' * 40)   # a branch is deleted
        for name in ('.claude/skills/x/SKILL.md', 'CLAUDE.md', 'docs/CLAUDE.md', 'x/claude.local.md', 'AGENTS.md', 'x/.claude/y.md', 'requirements.txt', 'tools/requirements.txt', '.githooks/pre-push', 'install.cmd', 'unknown', 'docs/INSTALL.md', 'docs/x.md', '.a-b/README.md'):
            with self.subTest(name), self.assertRaises(SystemExit):
                self.push(self.commit(name))

    def test_code_that_becomes_a_guide_is_still_code(self):
        self.run_it('--by-hand', 'the whole skill, nothing was found')
        reviewed.git('mv', 'friday/x.py', 'README.md')
        reviewed.git('commit', '-q', '-m', 'moved')
        with self.assertRaises(SystemExit):
            self.push(reviewed.git('rev-parse', 'HEAD'))

    def test_no_push_before_the_last_run_on_github_was_seen(self):
        self.run_it('--by-hand', 'the whole skill, nothing was found')
        reviewed.git('update-ref', 'refs/remotes/origin/main', self.first)
        after = self.commit('docs/USAGE.md')                               # guides, too: a run is a run
        for there, branch in ((self.first, 'main'), ('0' * 40, 'new')):    # a new branch or a version begins at what is on main
            with self.assertRaises(SystemExit) as stopped:
                self.push(after, there, branch)
            self.assertIn('NOT PUSHED', str(stopped.exception))
        for words in (('--green',), ('--green', 'yes'), ('--green', 'it was all good I think'), ('--red', '51818795254'), ('--red', 'red')):
            with self.assertRaises(SystemExit):
                self.run_it(*words)
        self.run_it('--green', 'https://github.com/x/y/actions/runs/51818795254')
        self.push(after, self.first)
        self.push(after, branch='new')
        reviewed.git('update-ref', 'refs/remotes/origin/main', after)      # pushed: its own run has to be seen before the next one
        with self.assertRaises(SystemExit):
            self.push(self.commit('docs/USAGE.md', 'more'), after)

    def test_over_a_red_run_goes_only_a_push_that_names_the_fault(self):
        self.run_it('--by-hand', 'the whole skill, nothing was found')
        reviewed.git('update-ref', 'refs/remotes/origin/main', self.first)
        self.run_it('--red', 'test_a_real_console fails, repaired in this commit')
        self.push(self.commit('docs/USAGE.md'), self.first)

    def test_a_note_about_a_run_is_no_security_review(self):
        reviewed.git('update-ref', 'refs/remotes/origin/main', self.first)
        code = self.commit('friday/x.py', 'other')
        self.run_it('--green', '51818795254')
        with self.assertRaises(SystemExit) as stopped:
            self.push(code, self.first)
        self.assertIn('security review', str(stopped.exception))

    def test_git_really_stops(self):
        """A real push to a folder, through the real hook file."""
        there = tempfile.mkdtemp()
        reviewed.git('init', '-q', '--bare', there)
        (self.root / 'tools').mkdir()
        (self.root / 'tools' / 'reviewed.py').write_bytes((ROOT / 'tools' / 'reviewed.py').read_bytes())
        hook = (ROOT / '.githooks' / 'pre-push').read_text(encoding='utf-8')
        self.assertIn('exec venv/Scripts/python tools/reviewed.py --before-push "$@"', hook)
        (self.root / 'hooks').mkdir()
        (self.root / 'hooks' / 'pre-push').write_text(hook.replace('venv/Scripts/python', f'"{Path(sys.executable).as_posix()}"'), encoding='utf-8', newline='\n')
        reviewed.git('config', 'core.hooksPath', 'hooks')
        with self.assertRaises(subprocess.CalledProcessError) as stopped:
            reviewed.git('push', '-q', there, 'main')
        self.assertIn('NOT PUSHED', stopped.exception.stderr)
        self.run_it('--by-hand', 'the whole skill, nothing was found')
        reviewed.git('push', '-q', there, 'main')
        self.commit('docs/USAGE.md')
        with self.assertRaises(subprocess.CalledProcessError) as stopped:   # git itself says what is there by now
            reviewed.git('push', '-q', there, 'main')
        self.assertIn('GitHub', stopped.exception.stderr)
