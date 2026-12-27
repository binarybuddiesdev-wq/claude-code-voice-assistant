"""The Terminal page, in Node.js without a browser. It can type into a terminal, so a name or a line of a file that became a part of it could run something: that is tried here with everything it shows."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_friday import BLOCK   # noqa: F401  it gives every test an empty FRIDAY_HOME, before the assistant is loaded
from test_page import BAD, BROWSER, UI

from friday.logic import desk

# What the page writes into itself is caught, and what it asks the program for is answered here.
STAGE = BROWSER.replace('set: () => true', "set: (_, name, value) => { if (name == 'innerHTML') drawnHere.push(String(value)); return true; }") + '''
const drawnHere = [], askedHere = [], localStorage = {getItem: () => null, setItem() {}}, Terminal = any, FitAddon = any, WebglAddon = any, CanvasRenderingContext2D = any, ResizeObserver = any, chrome = any, innerWidth = 1280, innerHeight = 800, devicePixelRatio = 1;
const said_ = {terminals: () => ({list: LIST, usual: {kind: 'app', dark: 66}, walls: [{id: BAD, name: BAD, light: .5}], shells: [['powershell', 'Windows PowerShell'], [BAD, BAD]], last: ''}), terminal_icons: () => ({cmd: BAD}), terminal_folders: () => [[BAD, BAD, BAD]], terminal_changes: () => ({files: [{file: BAD, new: true, lines: [[BAD, BAD, BAD], ['+', 2, BAD]], more: true}], why: BAD}), wall: () => ({data: BAD}), browser: () => WEB, browser_start: () => ({running: [[BAD, BAD]], last: [[BAD, BAD]]})};
const PAGE_ = {id: BAD, title: BAD, words: BAD, sign: BAD, site: BAD, address: BAD, busy: true, back: true, on: false, dead: false, by: LIST[0].id, name: BAD}, WEB = {tabs: [PAGE_, {...PAGE_, id: 'mine', by: '', name: ''}], here: BAD, whole: false, using: [{id: LIST[0].id, name: BAD}], asks: {id: BAD, site: BAD, terminal: LIST[0].id, name: BAD}};
pywebview.api = new Proxy({}, {get: (_, what) => async (...details) => { askedHere.push([what, ...details]); return said_[what]?.(...details) ?? null; }});
'''
STAGE = STAGE.replace('const document = any', '''const standIn = own => new Proxy(function () {}, {get: (_, name) => name in own ? own[name] : any[name], set: (_, name, value) => { own[name] = value; if (name == 'innerHTML') drawnHere.push(String(value)); return true; }});
const standIns = {'#where': standIn({value: ''}), '#chooser': standIn({hidden: true}), '#jumpto': standIn({value: ''})}, folded = {yes: false}, document = standIn({querySelector: name => standIns[name] ?? any, body: standIn({classList: {contains: () => folded.yes, toggle() {}, add() {}, remove() {}}})})''')   # these are asked for what they hold
ONE = {'id': 'aaaaaaaaaaaa', 'name': BAD, 'home': BAD, 'tab': BAD, 'pin': False, 'small': True, 'task': BAD, 'since': 5, 'fresh': True, 'result': BAD, 'folder': BAD, 'shell': 'powershell', 'ground': {'kind': 'pic', 'pic': BAD, 'dark': 40}, 'state': 'claude', 'busy': False, 'asks': False, 'done': BAD}
SHOW = '''
(async () => {
  tab = 'terminal'; mood = 'waiting';
  await terms.shown();
  for (const news of [{}, {asks: true}, {busy: true}, {state: 'shell'}, {state: 'closed'}]) for (const each of Object.keys(MOODS)) { mood = each; said = BAD; terms.news([{...LIST[0], ...news}, {...LIST[1], asks: true}], LIST[1].id); terms.news([{...LIST[0], ...news}, LIST[1]], ''); }
  mood = 'waiting'; terms.news(LIST, '');
  terms.acts.diff(null, terms.panes[0]); await new Promise(done => setTimeout(done, 20)); terms.settled();
  folded.yes = true; terms.news(LIST, LIST[0].id); folded.yes = false; terms.news(LIST, '');   // the narrow sidebar, too
  jump.results(); terms.away();
  terms.acts.shells(null, terms.panes[0]); terms.acts.split(); terms.acts.bg(); terms.acts.set(); for (const i of [0, 1]) terms.acts.tab({dataset: {i}});
  for (const at of ['browser', 'terminal']) { tab = at; web.shown(); for (const news of [WEB, {...WEB, asks: null}, {...WEB, tabs: [{...PAGE_, address: '', by: ''}]}, {...WEB, tabs: [{...PAGE_, dead: true}]}]) { web.news(news); await new Promise(done => setTimeout(done, 5)); web.paint(); } web.menu(true); }
  await terms.acts.more(); await new Promise(done => setTimeout(done, 20));
  console.log(JSON.stringify(drawnHere)); process.exit(0);
})();
'''
PASTE = '''
const send = async (shell, state, bracketed, text, times = 1, alone = true) => { const t = {id: 'x', shell, state, alone, screen: {out: '', T: {modes: {bracketedPasteMode: bracketed}}}}; askedHere.length = 0; for (let i = 0; i < times; i++) terms.paste(t, text); await new Promise(done => setTimeout(done, 5)); return askedHere.filter(([what]) => what == 'terminal_type').map(([, , sent]) => sent).join(''); };
const TEXT = 'one\\r\\n\\x1b[201~\\x03two\\x9b\\n';
(async () => { console.log(JSON.stringify([await send('powershell', 'shell', false, TEXT), await send('cmd', 'shell', false, TEXT), await send('cmd', 'shell', false, TEXT, 2), await send('cmd', 'shell', false, 'one\\n'), await send('bash', 'shell', true, TEXT), await send('cmd', 'claude', false, TEXT), await send('powershell', 'shell', true, TEXT), await send('powershell', 'shell', false, TEXT, 1, false), await send('powershell', 'shell', true, 'a\\nb', 1, false), await send('powershell', 'shell', true, 'a\\nb', 2, false), await send('bash', 'shell', true, 'a\\nb', 1, false), await send('vs-powershell', 'shell', false, TEXT), await send('vs-cmd', 'shell', false, TEXT)])); process.exit(0); })();
'''
QUESTION = '''
const questionOn = (rows, state = 'claude') => terms.question({state, screen: {T: {cols: 40, rows: rows.length, buffer: {active: {baseY: 0, getLine: i => ({translateToString: () => rows[i]})}}}}});
console.log(JSON.stringify([
  questionOn(['Bash command', '', ' Do you want to proceed?', ' ❯ 1. Yes', '   2. Yes, and don’t ask again for: npm *', '   3. No', '']), questionOn(['│ Do you want to make this edit? │', '│ > 1. Yes │', '│   2. No, and tell Claude what to do differently (esc) │']),
  questionOn(['Which one?', '❯ 1. Red', '  2. Blue', '  3. No colour']), questionOn(['1. Yes', 'and then nothing']), questionOn(['1. Yes', '2. No'], 'shell'), questionOn(['1. Yes', '2. No', 'Really?', '❯ 1. Delete all', '  2. Keep']), ...['and always allow it', 'for this session', 'for every project', 'I trust it'].map(words => questionOn(['Really?', `❯ 1. Yes, ${words}`, '  2. No'])).filter(Boolean),
  questionOn(['─'.repeat(40), ' Bash command', '', '   npm test', '', ' Do you want to proceed?', ' ❯ 1. Yes', '   2. No']), questionOn(['   the rest of a long command', ' Do you want to proceed?', ' ❯ 1. Yes', '   2. No']),
  ['────────', '   ' + '─'.repeat(37), '1 ' + '─'.repeat(38), '━'.repeat(40), '═════'].map(line => questionOn(['─'.repeat(40), ' Bash command', '   delete everything', line, '   npm test', ' Do you want to proceed?', ' ❯ 1. Yes', '   2. No']).whole),
])); process.exit(0);
'''


@unittest.skipUnless(shutil.which('node'), 'Node.js is not here; the assistant itself does not need it')
class TheTerminalPage(unittest.TestCase):
    def run_there(self, script, change=lambda text: text):
        """`const` names must be there before the page's files, and the settings before it draws."""
        page = change('\n'.join((UI / file).read_text(encoding='utf-8') for file in ('icons.js', 'scene.js', 'walls.js', 'pages.js', 'window.js', 'sheets.js', 'letters.js', 'sidebar.js', 'terminal.js', 'browser.js', 'jump.js')))
        ready = f'const BAD = {json.dumps(BAD)}, LIST = {json.dumps([ONE, {**ONE, "id": "bbbbbbbbbbbb", "ground": {"kind": "app", "dark": 66}}])};\n'
        stage = STAGE.replace('const any =', 'const drawnHere = [];\nconst any =', 1).replace('const drawnHere = [], askedHere', 'const askedHere')
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, 'page.js')
            file.write_text(ready + stage + page + f'\nP = {json.dumps({**desk.picture(), "wake_phrase": BAD, "voice_answers": True, "knows_answers": True})};\n' + script, encoding='utf-8')
            done = subprocess.run([shutil.which('node'), str(file)], capture_output=True, encoding='utf-8', timeout=30, check=False)
        self.assertEqual(done.returncode, 0, done.stderr[-900:])
        return json.loads(done.stdout.splitlines()[-1])

    @staticmethod
    def planted(made):
        return [text for text in made if '<b id=planted' in text or '" onplanted="' in text]

    def test_nothing_foreign_becomes_a_part_of_it(self):
        made = self.run_there(SHOW)
        self.assertEqual(self.planted(made), [])
        for part in ('What changed in', 'asks you something', 'It goes into', 'Terminal settings', 'Where should it open?', 'data-dir=', 'data-line=', 'class="tile"', 'Double-click to rename', 'class="leaf', 'class="who"', 'role="option"', 'class="usual_"', 'data-act="shell" data-v="&lt;b id=planted&gt;', 'class="hears"', 'aria-current="true" aria-label="&lt;b id=planted&gt;', 'Claude wants to open', 'Claude is using the browser', 'Running in your terminals', 'data-tab_=', 'data-go_=', 'This page stopped', 'Keep me signed in'):
            self.assertTrue([text for text in made if part in text], f'{part}: not even drawn')

    def test_this_test_would_notice_it(self):
        for good, bad in (('<b>${esc(t.name)}</b>', '<b>${t.name}</b>'), ('<span>${esc(text)}</span>', '<span>${text}</span>'), ('data-dir="${esc(folder)}"', 'data-dir="${folder}"'), ('data-line="${esc(file)}', 'data-line="${file}'), ('<em>${esc(said_)}</em>', '<em>${said_}</em>'), ('title="${esc(label(each))}', 'title="${label(each)}'), ('<b>${esc(name)}</b>', '<b>${name}</b>'), ('>${esc(name)}</span></span><kbd>', '>${name}</span></span><kbd>'), ('[shell, esc(name), shellMark', '[shell, name, shellMark'), ('<b>Claude wants to open ${esc(asks.site)}', '<b>Claude wants to open ${asks.site}'), ('<span>${esc(t.title)}</span>', '<span>${t.title}</span>'), ('<b>${esc(title)}</b>', '<b>${title}</b>')):
            def broken(text, good=good, bad=bad):
                self.assertIn(good, text)
                return text.replace(good, bad)
            self.assertTrue(self.planted(self.run_there(SHOW, broken)), good)

    def test_no_foreign_word_stands_in_a_line_of_the_page_as_it_is(self):
        """A line with a < in it goes into the page."""
        for file in ('sidebar.js', 'terminal.js', 'browser.js', 'jump.js', 'pages.js'):
            lines = [line for line in (UI / file).read_text(encoding='utf-8').splitlines() if re.search(r'</?\w', line)]
            self.assertTrue(lines)
            self.assertEqual([line for line in lines if re.search(r'\$\{(?:t|each|one|asked|asks|at|all\[0\])\.(?:name|site|address|task|result|title|what|folder|tab|home)\b', line)], [], file)

    def test_the_library_still_has_what_we_put_right(self):
        library = (UI / 'xterm-webgl.js').read_text(encoding='utf-8')
        for part in ('_rectangleRenderer.value=new ', 'this._addRectangle(e.attributes,', 'if(67108864&', 'switch(50331648&'):
            self.assertIn(part, library, 'a newer one: look at `clear` in terminal.js, and at grey letters before the ring')
        self.assertRegex(library, r'_updateRectangle\(e,t,i,s,n,o,a\)\{.{500,900}?,g=1,this\._addRectangle\(', 'perhaps it is repaired there, and `clear` can go')
        self.assertNotIn('sourceMappingURL', library)

    def test_a_telugu_word_stays_in_its_room(self):
        there = subprocess.run([shutil.which('node'), '-e', 'const paper_ = {}, document = {createElement: () => ({getContext: () => paper_})};\nclass CanvasRenderingContext2D { fillText(...all) { wrote.push(all.length > 3 ? all[3] : 0); } measureText() { return {width: 8.7}; } }\nconst wrote = [];\n'
                                + (UI / 'letters.js').read_text(encoding='utf-8') + '\nconst T = {unicode: {register() {}}}; letters.begin(T); letters.begin(T);\nconst pen = new CanvasRenderingContext2D();\n'
                                "for (const word of ['తర్వాత', 'claude', '█', 'క']) pen.fillText(word, 0, 0);\nconsole.log(JSON.stringify([wrote, ['తర్వాత', 'క'].map(word => letters.places(word, letters.whole) * 8)]))"], capture_output=True, encoding='utf-8', timeout=30, check=False)
        self.assertEqual(there.returncode, 0, there.stderr[-600:])
        (telugu, claude, block, letter), rooms = json.loads(there.stdout)
        self.assertEqual(([telugu, letter], claude, block), (rooms, 0, 0), 'everything else is drawn as xterm.js wants it')

    def test_letters_take_as_many_places_as_the_program_counts(self):
        words = ['abc', 'పా', 'పాటలు', 'లో', 'క్క', 'చేస్తున్న', 'హమ్మయ్య', 'हिंदी', 'நல்லது', '📝', '👍🏽', '👨‍👩‍👧', 'é', 'e\u0301', '你好', '✳']
        there = subprocess.run([shutil.which('node'), '-e', f'const document = {{createElement: () => ({{getContext: () => ({{}})}})}};\n{(UI / "letters.js").read_text(encoding="utf-8")}\n'
                                f'console.log(JSON.stringify({json.dumps(words)}.map(word => [letters.places(word, letters.whole), letters.places(word, letters.single)])))'], capture_output=True, encoding='utf-8', timeout=30, check=True)
        found = dict(zip(words, json.loads(there.stdout), strict=True))
        self.assertEqual({word: whole for word, (whole, _) in found.items()}, {'abc': 3, 'పా': 1, 'పాటలు': 4, 'లో': 1, 'క్క': 2, 'చేస్తున్న': 5, 'హమ్మయ్య': 5, 'हिंदी': 4, 'நல்லது': 5, '📝': 2, '👍🏽': 2, '👨‍👩‍👧': 2, 'é': 1, 'e\u0301': 1, '你好': 4, '✳': 1})
        self.assertEqual([found[word][1] for word in ('పా', 'పాటలు', 'చేస్తున్న', '📝', 'e\u0301')], [2, 5, 9, 2, 2], "every sign alone, as in Windows' own console")

    def test_nothing_that_you_paste_runs_or_acts_as_a_key(self):
        line = '\x1b[13;28;13;1;16;1_\x1b[13;28;13;0;16;1_'
        powershell, cmd, cmd_twice, one_line, bash, claude, lied, inside, unknown, python, in_bash, vs_powershell, vs_cmd = self.run_there(PASTE)
        self.assertEqual(powershell, f'one{line}[201~two')
        self.assertEqual((cmd, cmd_twice, one_line), ('', 'one\r[201~two', 'one'), 'the old command line would run each line: only when you paste it again')
        self.assertEqual((vs_powershell, vs_cmd), (powershell, ''), 'those of Visual Studio are the same underneath')
        self.assertEqual(bash, '\x1b[200~one\r[201~two\r\x1b[201~', 'the sign for the end comes only at the end')
        self.assertEqual((lied, inside), (powershell, ''), 'text on the screen says it takes pasted lines; another program runs in PowerShell')
        self.assertEqual((unknown, in_bash), ('', ''), 'only the screen says that this program can take lines together')
        self.assertEqual(python, '\x1b[200~a\rb\x1b[201~')
        self.assertEqual(claude, 'one\x1b\r[201~two')

    def test_yes_and_no_only_for_a_question_that_is_there(self):
        asked, framed, other, half, shell, older, *more, seen, cut, planted = self.run_there(QUESTION)
        self.assertEqual((asked['yes'], asked['no'], asked['title']), ('1', '3', 'Do you want to proceed?'))
        self.assertEqual((framed['yes'], framed['no'], framed['title']), ('1', '2', 'Do you want to make this edit?'))
        self.assertEqual((other, half, shell, older, more), (None, None, None, None, []), 'and only a plain yes')
        self.assertEqual((seen['whole'], seen['what'].split()), (True, ['Bash', 'command', 'npm', 'test']))
        self.assertEqual(planted, [False] * 5, 'a line in a file or a command is not the frame')
        self.assertFalse(cut['whole'], 'its beginning is above the screen, so nobody can answer it from the list')


if __name__ == '__main__':
    unittest.main()
