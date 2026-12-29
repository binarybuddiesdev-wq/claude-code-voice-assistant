"""The page of the window with words in it that try to become a part of the page. It runs in Node.js without a browser: what counts here is the text that each page is made of."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from test_friday import BLOCK   # noqa: F401  it gives every test an empty FRIDAY_HOME, before the assistant is loaded

from friday.outside import live, state
from friday.logic import choices, desk
from friday.rules import settings
from friday.ui import app, cli

UI = Path(__file__).resolve().parent.parent / 'friday' / 'ui'
NOT_ON_A_PAGE = {'material', 'terminal_cursor', 'terminal_font', 'terminal_gap', 'terminal_shell', 'terminal_size', 'terminal_split', 'terminal_where',   # the terminals have a window of their own, and the old looks are gone
                 'widget', 'on_top', 'corner'}   # the small window is asked for with `friday widget on` only
BAD = '<b id=planted>" onplanted="1" \'${1}`&'
# Everything that a page asks its browser for gives itself back, so the files load as they are.
BROWSER = '''const any = new Proxy(function () {}, {get: (_, name) => name == Symbol.toPrimitive ? () => 0 : name == Symbol.iterator ? [][Symbol.iterator] : name == 'length' ? 0 : any, set: () => true, apply: () => any, construct: () => any});
const document = any, setInterval = () => 0, addEventListener = () => 0, matchMedia = () => ({matches: true}), getComputedStyle = () => any, pywebview = {api: any}; const window = {};
'''
ASK = '''
globalThis.setTimeout = () => 0;   // nothing here waits
P = PICTURE; log = [['2026-01-01', '10:00', 'sent', BAD, BAD]];
Object.assign(page_, {reminders: {waiting: [[BAD, BAD, 'day', 5]], last: BAD}, finished: [['2026-01-01', [[BAD, BAD, BAD]]]], missed: [[5, BAD]], refused: [[6, BAD]], check: [[BAD, false, BAD]], report: BAD});
const made = {};
for (const each of ['waiting', 'off']) { mood = each; for (const name in PAGES) page_.open.add(name) && (made[name + ' ' + each] = PAGES[name]()); }
mood = 'off';
for (const [name, update] of Object.entries({ready: {possible: true, version: BAD, news: [BAD], size: 5e6}, done: {possible: true, result: 'updated', version: BAD}, failed: {possible: true, result: 'failed', version: BAD}, git: {git: true}, none: {}})) { P.update = update; made['update ' + name] = PAGES.app(); }
P.talk_key = ''; made['key none'] = PAGES.listening(); P.talk_key = 'F9'; choosing = true; made['key choosing'] = PAGES.listening(); choosing = false; P.key_taken = true; made['key taken'] = PAGES.listening(); P.by_key = false; made['key off'] = PAGES.listening();
made.keys = [{ctrlKey: 1, altKey: 1, keyCode: 84}, {keyCode: 120}, {shiftKey: 1, keyCode: 45}, {keyCode: 13}, {metaKey: 1, keyCode: 75}].map(keyName).join(' ');
P.update = {}; busy = ['update', BAD]; made['update busy'] = PAGES.app(); busy = null;
for (const kind of ['name', 'me']) { busy = [kind, BAD, {step: kind == 'me' ? 'voice' : 'name', phrase: BAD, good: 1, done: 5, of: 20}]; made['lesson ' + kind] = lesson(kind); }
for (const each of Object.keys(MOODS)) { mood = each; made['first ' + each] = headline(); }
busy = ['on', '']; made['first turning'] = headline(); busy = null;
made.answers = ['', 'All tests pass. The page is ready.', 'Done! Look.', 'One short line.', 'long '.repeat(30), 'పని అయిపోయింది. ఇప్పుడు చూడండి.'].map(line => { said = line; return answer('otherwise'); });
made.places = [PLACES, Object.keys(NAV)];
page_.told.add('Private mode'); made.told = PAGES.safety(); page_.told.clear();
page_.search = 'nowhere'; made['memory searched'] = PAGES.memory(); page_.search = '';
mood = 'waiting'; page_.naming = true; made['listening names'] = PAGES.listening(); made['listening one'] = (page_.naming = false, PAGES.listening()); { const was = P; P = null; ACT['not-me']('5'); P = was; }   // nothing is drawn here
made['not me'] = [page_.missed.map(([when]) => when), page_.refused.map(([when]) => when), [...page_.others]]; page_.told.clear();
const slow = pace => { let now = 0; pressed.last = 0; while (now < 30000 && !strained) strain(now += pace); const was = strained; strained = false; Object.assign(pressed, {sum: 0, count: 0, slow: 0, minutes: 2}); return was; };
made.strained = [16, 33, 60, 1500].map(slow);
let far = 0; made.moment = (() => { for (let i = 0; i < 1000; i++) strain(far += 16); for (let i = 0; i < 100; i++) strain(far += 60); for (let i = 0; i < 1000; i++) strain(far += 16); return strained; })();
console.log(JSON.stringify(made));
'''


@unittest.skipUnless(shutil.which('node'), 'Node.js is not here; the assistant itself does not need it')
class NothingBecomesAPartOfThePage(unittest.TestCase):
    def made(self, change=lambda text: text):
        picture = {**desk.picture(), 'knows_you': True, 'quiet': True, 'also_called': [BAD], 'names': [BAD, 'b'], **dict.fromkeys(('wake_phrase', 'name', 'version', 'quiet_from', 'quiet_until'), BAD),
                   **{part: [BAD] for part in ('friends', 'style', 'facts')}, 'heard': [[BAD, BAD]], 'own_commands': [[BAD, BAD]], 'by_key': True, 'talk_key': BAD, 'key_suggested': BAD}
        text = change('\n'.join((UI / file).read_text(encoding='utf-8') for file in ('icons.js', 'scene.js', 'pages.js', 'window.js')))
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, 'page.js')
            file.write_text(BROWSER + text + f'\nconst BAD = {json.dumps(BAD)};' + ASK.replace('PICTURE', json.dumps(picture)), encoding='utf-8')
            done = subprocess.run([shutil.which('node'), str(file)], capture_output=True, encoding='utf-8', timeout=30, check=False)
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        return json.loads(done.stdout)

    def test_on_no_page(self):
        made = self.made()
        markup = lambda name, text: text[2] if name.startswith('first ') else str(text)   # of the first page only the buttons: the rest goes through esc() and textContent
        self.assertEqual(sorted(name for name, text in made.items() if '<b id=planted' in markup(name, text) or '" onplanted="' in markup(name, text)), [])
        for name in ('today', 'people', 'memory', 'listening', 'app', 'help'):   # the words are really there, so the line above says something
            self.assertIn('&lt;b id=planted&gt;', made[f'{name} off'], name)
        self.assertIn('Was that you?', made['today waiting'])
        self.assertNotIn('Was that you?', made['today off'])   # then it has nothing any more

    def test_no_switch_got_lost_when_the_pages_were_put_together(self):
        made = self.made()
        pages = ''.join(text for name, text in made.items() if isinstance(text, str))
        shown = set(re.findall(r'data-(?:flip|set|slide|clock|choose)="(\w+)"', pages))
        self.assertEqual({*choices.SWITCHES, *settings.OPTIONS, *settings.LIMITS} - shown, NOT_ON_A_PAGE)
        self.assertNotIn('idget', made['app waiting'])

    def test_only_the_name_in_use_until_you_ask_for_the_others(self):
        made = self.made()
        self.assertNotIn('data-act="name" ', made['listening one'])
        self.assertIn('data-act="name-again"', made['listening one'], 'recording it again needs no search')
        for act in ('name', 'also', 'new-name'):
            self.assertIn(f'data-act="{act}"', made['listening names'], act)

    def test_not_me_takes_only_that_one_out_of_sight(self):
        missed, refused, others = self.made()['not me']
        self.assertEqual((missed, refused, others), ([], [6], [5]))

    def test_more_words_come_only_when_you_ask(self):
        made = self.made()
        self.assertNotIn('English words are less exact then', made['safety waiting'])
        self.assertIn('English words are less exact then', made['told'])
        self.assertIn('Nothing like that.', made['memory searched'])

    def test_the_ring_rests_only_on_a_computer_that_stays_slow(self):
        made = self.made()
        self.assertEqual(made['strained'], [False, False, True, False], '60, 30 and 17 pictures in a second, and a window that was not drawn')
        self.assertFalse(made['moment'], 'six slow seconds are not yet a slow computer')

    def test_the_first_page_says_what_it_can_do_in_each_state(self):
        made = self.made()
        for state_, buttons in {'waiting': ['pause', 'repeat', 'off'], 'listening': ['pause', 'off'], 'thinking': ['pause', 'repeat', 'off'], 'speaking': ['hush', 'pause', 'off'], 'asking': ['pause', 'off'], 'paused': ['pause', 'off'], 'off': ['on'], 'turning': []}.items():
            large, below, acts = made[f'first {state_}']
            self.assertTrue(large and below or state_ == 'speaking', state_)
            self.assertEqual(re.findall(r'data-act="(\w+)"', acts), buttons, state_)
        self.assertEqual(made['answers'], [['otherwise', ''], ['All tests pass', 'The page is ready.'], ['Done!', 'Look.'], ['One short line', ''], ['otherwise', 'long ' * 30], ['పని అయిపోయింది', 'ఇప్పుడు చూడండి.']])

    def test_every_page_is_in_one_of_the_places(self):
        places, pages = self.made()['places']
        self.assertEqual(sorted(sum(places.values(), [])), sorted(pages))

    def test_the_help_page_says_how_it_is_with_updates(self):
        made = self.made()
        for name in ('ready', 'done', 'failed', 'busy'):
            self.assertIn('&lt;b id=planted&gt;', made[f'update {name}'], name)
        self.assertEqual([name for name, text in made.items() if 'Update now' in str(text)], ['update ready'])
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


@unittest.skipUnless(shutil.which('node'), 'Node.js is not here; the assistant itself does not need it')
class TheRingStartsWhenThePageIsWhole(unittest.TestCase):
    """The drawing uses parts from scripts that come after window.js. A picture asked for before they were there stopped it for good: the sky without a ring."""
    def test_no_picture_is_asked_for_while_scripts_are_still_coming(self):
        browser = BROWSER.replace('const document = any,', "const document = new Proxy({}, {get: (_, name) => name == 'readyState' ? STATE : name == 'hidden' ? false : any}),")
        browser = browser.replace('addEventListener = () => 0,', 'addEventListener = (what, then) => what == "DOMContentLoaded" && WHOLE.push(then),')
        script = "let STATE = 'loading', frames = 0; const WHOLE = [], requestAnimationFrame = () => frames++; class Engine {}\n" + browser
        script += '\n'.join((UI / file).read_text(encoding='utf-8') for file in ('icons.js', 'scene.js', 'pages.js', 'window.js'))
        script += "\nwake(); const early = frames; STATE = 'interactive'; WHOLE.forEach(then => then()); console.log(JSON.stringify([early, frames]));"
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, 'page.js')
            file.write_text(script, encoding='utf-8')
            done = subprocess.run([shutil.which('node'), str(file)], capture_output=True, encoding='utf-8', timeout=30, check=False)
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        self.assertEqual(json.loads(done.stdout), [0, 1])


@unittest.skipUnless(shutil.which('node'), 'Node.js is not here; the assistant itself does not need it')
class TheEngine(unittest.TestCase):
    """What it decides, without drawing: a real picture needs a graphics chip."""
    def asked(self, script):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, 'engine.js')
            file.write_text('const window = globalThis, self = globalThis;\n' + (UI / 'engine.js').read_text(encoding='utf-8') + '''
const one = more => Object.assign(Object.create(Engine.prototype), {state: 'waiting', place: 'now', flip: 1, born: 1, since: 99, rest: 99, level: 0, calm: false, small: false, still: 0, sizes: 0, quality: new Engine.Quality, step() {}, draw() {}, size() { this.sizes++; }}, more);
const COST = Engine.Quality.STEPS.map(each => each.cost), LAST = COST.length - 1;
/** A laptop that needs so many thousandths of a second for a picture, on a screen that shows one every `beat`. Says how long the pictures took to come, over the last quarter. */
const laptop = (engine, seconds, cost, beat = 1000 / 60) => {
  const from = engine.now ?? 0; let ms = from, free = from, last = from, gaps = [];
  while (ms < from + seconds * 1000) {
    const drawn = engine.drawn; engine.frame(ms);
    if (engine.drawn != drawn) { free = Math.max(free, ms) + cost(engine.quality.step, ms - from); if (ms > from + seconds * 750) gaps.push(ms - last); last = ms; }
    ms = Math.max(ms + beat, Math.ceil(free / beat - .001) * beat);
  }
  engine.now = ms;
  return Math.round(gaps.reduce((sum, gap) => sum + gap, 0) / gaps.length);
};
const drawn = (ms, floor = 0) => step => floor + ms * COST[step];
console.log(JSON.stringify(''' + script + '));', encoding='utf-8')
            done = subprocess.run([shutil.which('node'), str(file)], capture_output=True, encoding='utf-8', timeout=30, check=False)
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        return json.loads(done.stdout)

    def test_it_draws_only_as_often_as_there_is_something_to_see(self):
        paces = self.asked('''[one({state: 'off'}), one({state: 'paused'}), one({calm: true}), one({}), one({state: 'thinking'}), one({state: 'speaking'}), one({state: 'listening'}), one({state: 'listening', calm: true}), one({state: 'off', flip: .5}), one({state: 'off', since: 1})].map(each => each.pace)''')
        self.assertEqual(paces[:3], [0, 0, 0])   # nothing at all, so that an open window costs no battery
        self.assertLess(paces[3], 30)
        self.assertLess(paces[4], 60)
        self.assertEqual(paces[5:], [60] * 5)

    def test_a_weak_laptop_gets_a_ring_that_moves_smoothly_in_every_state(self):
        """90 ms is what a 16 GB laptop with Intel UHD 620 needed for one picture as it was: 11 in a second, and the ring was then frozen. An 8 GB one may need 130."""
        for need in (40, 90, 130):
            made = self.asked(f"""['waiting', 'thinking', 'listening', 'speaking'].map(state => {{ const e = one({{state}}), gap = laptop(e, 8, drawn({need})); return [gap, laptop(Object.assign(e, {{state: 'speaking'}}), 4, drawn({need}))]; }})""")
            smooth = 34 if need == 130 else 24   # at least thirty pictures in a second on the weakest one
            for usual, (gap, speaking) in zip((50, 34, smooth, smooth), made, strict=True):
                self.assertLessEqual(gap, usual + 2, f'{need}: {made}')
                self.assertLessEqual(speaking, smooth, f'when it then speaks, {need}: {made}')

    def test_it_is_smooth_after_the_first_two_seconds(self):
        self.assertLessEqual(self.asked('''laptop(one({state: 'speaking'}), 2.4, drawn(90))'''), 24)

    def test_a_strong_computer_keeps_the_full_picture(self):
        self.assertEqual(self.asked('''[4, 11, 15].map(ms => { const e = one({state: 'speaking'}); laptop(e, 120, drawn(ms)); return [e.quality.step, e.sizes]; })'''), [[0, 0]] * 3)

    def test_another_program_that_was_busy_lowers_it_only_for_a_while(self):
        """One jerk changes nothing. When the graphics chip is really busy it becomes lighter, and full again afterwards."""
        self.assertEqual(self.asked('''[(() => { const e = one({state: 'speaking'}); laptop(e, 30, (step, ms) => ms % 5000 < 20 ? 300 : 8); return e.sizes; })(),
            (() => { const e = one({state: 'waiting'}); laptop(e, 20, drawn(80)); const then = e.quality.step; laptop(e, 240, drawn(9)); return [then > 0, e.quality.step]; })()]'''), [0, [True, 0]])

    def test_it_does_not_go_up_and_down_all_the_time(self):
        """On a weak laptop a sharper picture is tried again more and more rarely, and taken back within a second."""
        changes, slow = self.asked('''(() => { const e = one({}); laptop(e, 20, drawn(90)); e.sizes = 0; let slow = 0, last = 0, draw = e.draw; const cost = drawn(90); laptop(e, 3600, step => { if (cost(step) > 24) slow++; return cost(step); }); return [e.sizes, slow]; })()''')
        self.assertLess(changes, 30, 'in an hour')
        self.assertLess(slow, 400, 'pictures that came late in an hour, of about 80,000')

    def test_nothing_is_taken_away_when_that_does_not_help(self):
        """A screen that shows 30 pictures a second, and a computer whose processor is the slow part."""
        self.assertEqual(self.asked('''[(() => { const e = one({state: 'speaking'}); laptop(e, 60, () => 5, 1000 / 30); return e.quality.step; })(), (() => { const e = one({state: 'speaking'}); laptop(e, 8, () => 70); return [e.quality.step, e.spent]; })()]'''), [0, [0, True]])

    def test_only_when_the_lightest_picture_is_too_slow_the_ring_may_rest(self):
        """The window freezes the ring after some slow looks. It did so while there was still much to take away."""
        self.assertEqual(self.asked('''[90, 900].map(ms => { const e = one({state: 'speaking'}); laptop(e, 12, drawn(ms)); return [e.quality.step == LAST, e.spent]; })'''), [[False, False], [True, True]])
        self.assertIn('!engine.spent)', (UI / 'window.js').read_text(encoding='utf-8'))

    def test_a_chip_that_is_known_to_be_weak_begins_light_and_may_rise(self):
        names = ['ANGLE (Intel, Intel(R) UHD Graphics 620 (0x00003EA0) Direct3D11 vs_5_0 ps_5_0, D3D11)', 'ANGLE (Intel, Intel(R) HD Graphics 4400 (0x0A16) Direct3D11)', 'ANGLE (Google, SwiftShader Device)',
                 'ANGLE (Intel, Intel(R) UHD Graphics (0x0000A7A8) Direct3D11 vs_5_0 ps_5_0, D3D11)', 'ANGLE (Intel, Intel(R) Iris(R) Xe Graphics (0x9A49) Direct3D11)', 'ANGLE (NVIDIA, NVIDIA GeForce RTX 4050 Laptop GPU Direct3D11)', '']
        light = self.asked(f'''{json.dumps(names)}.map(name => {{ const q = new Engine.Quality; q.know(name); return q.step; }})''')
        self.assertTrue(all(light[:3]), light)
        self.assertEqual(light[3:], [0] * 4)
        self.assertEqual(self.asked('''(() => { const e = one({state: 'waiting'}); e.quality.know('Intel(R) UHD Graphics 770'); laptop(e, 90, drawn(10)); return e.quality.step; })()'''), 0)

    def test_it_knows_every_state_of_the_assistant(self):
        source = (UI / 'src' / 'engine.js').read_text(encoding='utf-8')
        known = set(re.findall(r'^  (\w+): \[\[', source, flags=re.MULTILINE))
        self.assertEqual(known, {*live.MOODS, 'off'})
        self.assertEqual({mood: colour for mood, colour in re.findall(r"(\w+): \['[^']+', \(\) => .+?, '(#\w{6})'\]", (UI / 'scene.js').read_text(encoding='utf-8'))}, app.SKY)   # the title bar has the colour of the page


class TheWindowTellsTheTruth(unittest.TestCase):
    def test_the_engine_in_use_is_the_one_in_src(self):
        """The first line of the built file names what it was built from, see docs/HOW-IT-WORKS.md."""
        source = (UI / 'src' / 'engine.js').read_text(encoding='utf-8')
        self.assertIn(hashlib.sha256(source.encode()).hexdigest(), (UI / 'engine.js').read_text(encoding='utf-8')[:200])

    def test_it_shows_the_line_that_is_being_said_and_no_old_one(self):
        self.addCleanup(state.LAST.unlink, missing_ok=True)
        asked = app.App().asked
        state.LAST.unlink(missing_ok=True)
        self.assertEqual(asked.said(), '')
        state.write_atomic(state.LAST, 'The tests pass.')
        self.assertEqual(asked.said(), 'The tests pass.')
        os.utime(state.LAST, (time.time() - 60,) * 2)
        self.assertEqual(asked.said(), '')
        state.LAST.write_bytes(b'\xff\xfe\xff')
        self.assertEqual(asked.said(), '')

    def test_the_old_looks_change_nothing_any_more(self):
        before = state.load_config()
        with mock.patch('builtins.print') as told, mock.patch('sys.argv', ['friday', 'material', 'carbon']):
            cli.main()
        self.assertIn('one look', str(told.call_args_list))
        self.assertEqual(state.load_config(), before)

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



class TheRingIsSeen(unittest.TestCase):
    def test_nothing_solid_lies_over_it_on_a_new_page_of_the_browser(self):
        """It once stood in the middle, behind a panel that let nothing through. Whether it is really seen, only a picture of the window shows."""
        style, script = (Path(UI, name).read_text(encoding='utf-8') for name in ('browser.css', 'browser.js'))
        self.assertIn("E.classList.toggle('clear_', !box.hidden)", script)
        for part in ('.web.clear_{background:none}', '.clear_ .sites{background:none}'):
            self.assertIn('[data-tab=browser] ' + part, style)
        across = float(re.search(r'STAND = .*?browser: \[([\d.]+)', Path(UI, 'window.js').read_text(encoding='utf-8'))[1])
        self.assertGreater(across, .7, 'beside the words, not behind them')



class TheRingInTheSidebar(unittest.TestCase):
    def test_it_gets_the_room_that_is_left_also_after_the_line_was_dragged(self):
        """With a picture or nothing behind the terminal the ring goes to the sidebar. After the line between Terminals and Agents had been pulled once, the empty list of agents kept all the room, and the ring shrank to a dot."""
        style = Path(UI, 'sidebar.css').read_text(encoding='utf-8')
        self.assertIn('body:not(.away) #terminals aside.split #agents{flex:0 1 auto}', style)
        self.assertIn('body:not(.away) #terminals aside.split #room{flex:1 1 0}', style)


class LittleMemory(unittest.TestCase):
    def test_the_window_draws_with_fewer_points_only_where_memory_is_short(self):
        for found, little in (((7.8, 3), True), ((8, 5), True), ((15.7, 9), False), ((31.6, 1.2), True), (None, False)):
            with mock.patch.object(desk.window, 'memory', return_value=found):
                self.assertEqual(desk.little_memory(), little, found)
        whole, free = desk.window.memory()
        self.assertTrue(0 < free < whole)

    def test_no_blur_that_is_always_there(self):
        """For one blurred button the browser copies the whole window for each picture, over 100 MB. The engine draws frosted glass, see Frost; only what opens for a moment may use the browser's own."""
        for file in ('style', 'terminal', 'sidebar', 'browser'):
            for rule in re.findall(r'([^{}]*)\{[^{}]*backdrop-filter:(?!none)', Path(UI, f'{file}.css').read_text(encoding='utf-8')):
                self.assertRegex(rule.strip().splitlines()[-1], '^#(jump|sheet|chooser)$', file)
        self.assertIn("'header nav, header > .ic'", Path(UI, 'window.js').read_text(encoding='utf-8'))

    def test_a_minimised_window_keeps_little_ready(self):
        one, window = app.App.__new__(app.App), mock.Mock()
        one.windows, one.small, one.asked, one.tell = {'window': window}, (None, False), mock.Mock(), mock.Mock()
        with mock.patch.object(app, '_handle', return_value=5), mock.patch.object(app.user32, 'IsIconic') as small:
            for is_small in (False, True, True, False):
                small.return_value = is_small
                one.save_memory()
        self.assertEqual([call.args for call in one.tell.call_args_list], [('small', True), ('small', False)])
        self.assertEqual([call.args[1] for call in one.asked._browser.save_memory.call_args_list], [True, False])


if __name__ == '__main__':
    unittest.main()
