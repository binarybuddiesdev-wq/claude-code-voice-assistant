"""The page of the window with words in it that try to become a part of the page. It runs in Node.js without a browser: what counts here is the text that each page is made of."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_friday import BLOCK   # noqa: F401  it gives every test an empty FRIDAY_HOME, before the assistant is loaded

from friday.outside import state
from friday.logic import desk
from friday.ui import app

UI = Path(__file__).resolve().parent.parent / 'friday' / 'ui'
BAD = '<b id=planted>" onplanted="1" \'${1}`&'
# Everything that a page asks its browser for gives itself back, so the files load as they are.
BROWSER = '''const any = new Proxy(function () {}, {get: (_, name) => name == Symbol.toPrimitive ? () => 0 : name == Symbol.iterator ? [][Symbol.iterator] : name == 'length' ? 0 : any, set: () => true, apply: () => any, construct: () => any});
const document = any, Wall = any, setInterval = () => 0, addEventListener = () => 0, matchMedia = () => ({matches: true}), getComputedStyle = () => any, pywebview = {api: any}; const window = {};
'''
ASK = '''
P = PICTURE; log = [['2026-01-01', '10:00', 'sent', BAD, BAD]];
Object.assign(page_, {reminders: {waiting: [[BAD, BAD, 'day', 5]], last: BAD}, finished: [['2026-01-01', [[BAD, BAD, BAD]]]], missed: [[5, BAD]], refused: [[6, BAD]], check: [[BAD, false, BAD]], report: BAD});
const made = {};
for (const each of ['waiting', 'off']) { mood = each; for (const name in PAGES) made[name + ' ' + each] = PAGES[name](); }
mood = 'off';
for (const [name, update] of Object.entries({ready: {possible: true, version: BAD, news: [BAD], size: 5e6}, done: {possible: true, result: 'updated', version: BAD}, failed: {possible: true, result: 'failed', version: BAD}, git: {git: true}, none: {}})) { P.update = update; made['update ' + name] = PAGES.help(); }
P.talk_key = ''; made['key none'] = PAGES.listening(); P.talk_key = 'F9'; choosing = true; made['key choosing'] = PAGES.listening(); choosing = false; P.key_taken = true; made['key taken'] = PAGES.listening(); P.by_key = false; made['key off'] = PAGES.listening();
made.keys = [{ctrlKey: 1, altKey: 1, keyCode: 84}, {keyCode: 120}, {shiftKey: 1, keyCode: 45}, {keyCode: 13}, {metaKey: 1, keyCode: 75}].map(keyName).join(' ');
P.update = {}; busy = ['update', BAD]; made['update busy'] = PAGES.help(); busy = null;
for (const kind of ['name', 'me']) { busy = [kind, BAD, {step: kind == 'me' ? 'voice' : 'name', phrase: BAD, good: 1, done: 5, of: 20}]; made['lesson ' + kind] = lesson(kind); }
console.log(JSON.stringify(made));
'''


@unittest.skipUnless(shutil.which('node'), 'Node.js is not here; the assistant itself does not need it')
class NothingBecomesAPartOfThePage(unittest.TestCase):
    def made(self, change=lambda text: text):
        picture = {**desk.picture(), 'knows_you': True, 'quiet': True, 'also_called': [BAD], 'names': [BAD, 'b'], **dict.fromkeys(('wake_phrase', 'name', 'version', 'quiet_from', 'quiet_until'), BAD),
                   **{part: [BAD] for part in ('friends', 'style', 'facts')}, 'heard': [[BAD, BAD]], 'own_commands': [[BAD, BAD]], 'by_key': True, 'talk_key': BAD, 'key_suggested': BAD}
        text = change('\n'.join((UI / file).read_text(encoding='utf-8') for file in ('icons.js', 'scene.js', 'window.js')))
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, 'page.js')
            file.write_text(BROWSER + text + f'\nconst BAD = {json.dumps(BAD)};' + ASK.replace('PICTURE', json.dumps(picture)), encoding='utf-8')
            done = subprocess.run([shutil.which('node'), str(file)], capture_output=True, encoding='utf-8', timeout=30, check=False)
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        return json.loads(done.stdout)

    def test_on_no_page(self):
        made = self.made()
        self.assertEqual(sorted(name for name, text in made.items() if '<b id=planted' in text or '" onplanted="' in text), [])
        for name in ('today', 'names', 'people', 'listening', 'history', 'general', 'help'):   # the words are really there, so the line above says something
            self.assertIn('&lt;b id=planted&gt;', made[f'{name} off'], name)
        self.assertIn('Did I not send your message?', made['help waiting'])
        self.assertNotIn('Did I not send your message?', made['help off'])   # then it has nothing any more

    def test_the_help_page_says_how_it_is_with_updates(self):
        made = self.made()
        for name in ('ready', 'done', 'failed', 'busy'):
            self.assertIn('&lt;b id=planted&gt;', made[f'update {name}'], name)
        self.assertEqual([name for name, text in made.items() if 'Update now' in text], ['update ready'])
        self.assertIn('made with Git', made['update git'])
        self.assertNotIn('Check for updates', made['update git'] + made['update none'])

    def test_the_key_is_chosen_only_after_the_switch(self):
        made = self.made()
        for name, words in (('none', 'Press the key you want'), ('choosing', 'Keep the old one'), ('taken', 'Another program uses it now')):
            self.assertIn(words, made[f'key {name}'], name)
        for words in ('Press the key you want', 'makes me listen'):
            self.assertNotIn(words, made['key off'])
        self.assertIn('Also listen when I press a key', made['key off'])
        self.assertEqual(made['keys'], 'Ctrl+Alt+T F9 Shift+Insert Other Win+K')   # as talk_key.py wants them; it refuses the last two

    def test_this_test_would_notice_it(self):
        made = self.made(lambda text: text.replace('const esc = s => String(s)', 'const esc = s => String(s); const unused = s => String(s)'))
        self.assertIn('<b id=planted', made['people off'])


class TheWindowTellsTheTruth(unittest.TestCase):
    def test_a_change_that_was_refused_is_taken_back_on_the_page(self):
        """The page shows a new value at once. It said "your voice never leaves this computer" after private mode had been refused."""
        one = app.App()
        one.running.acquire()   # busy with something else
        for setting, value in (('private', True), ('group', True), ('language', 'hindi'), ('unknown', 1)):
            one.looks = {'something': 1}
            self.assertTrue(one.asked.change(setting, value), setting)
            self.assertIsNone(one.looks, setting)   # the next look sends everything again
        one.looks = {'something': 1}
        with mock.patch.object(state, 'save_config', side_effect=OSError), self.assertRaises(OSError):
            one.asked.change('learn', False)
        self.assertIsNone(one.looks)


if __name__ == '__main__':
    unittest.main()
