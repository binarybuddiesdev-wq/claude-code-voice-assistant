// The large window: every setting, connected to the real ones. A change here is saved at once; a change by voice shows up here.
let tab = 'home', filter = 'all', log = [], busy = null, teaching = null, waiting = false;
const NAV = {home: 'Now', terminal: 'Terminal', browser: 'Browser', today: 'Today', people: 'People', memory: 'Memory', listening: 'Listening', speaking: 'Speaking', safety: 'Safety', app: 'App', help: 'Help'};
// The places of the engine, and which pages are in each
const PLACES = {now: ['home'], terminal: ['terminal'], browser: ['browser'], today: ['today'], people: ['people', 'memory'], settings: ['listening', 'speaking', 'safety', 'app'], help: ['help']};
const CALLED = {people: 'People & memory'};   // the others are called as they are
const placeOf = page => Object.keys(PLACES).find(place => PLACES[place].includes(page));
const LISTEN = {me: 'Only me', friends: 'Me and friends', everyone: 'Everyone'};
const DAYS = {today: 'Today', yesterday: 'Yesterday', week: 'This week'};
const EVERY = {'': 'Once', day: 'Every day', weekday: 'Monday to Friday', week: 'Every week'};
const FILTERS = {all: 'All', sent: 'Sent', answered: 'Answered', missed: 'Almost', ignored: 'Not sent'};

function lesson(...kinds) {   // a recording that is going on, or a question that starts one
  if (busy && kinds.includes(busy[0])) {
    const [, said, facts = {}] = busy, three = ['name', 'also', 'answers'].includes(busy[0]);
    if (facts.step == 'name') teaching = {good: facts.good, title: facts.phrase};
    const title = three ? teaching?.title ? `Say “${esc(teaching.title)}” after each tone` : 'One moment' : 'Talk normally after the tone';
    const bar = three ? `<div class="takes">${[0, 1, 2].map(i => `<i class="${i < (teaching?.good ?? 0) ? 'done' : i == (teaching?.good ?? 0) ? 'live' : ''}"></i>`).join('')}</div>`
      : `<div class="load" style="${fill(facts.done ?? 0, 0, facts.of ?? 20)}"></div>`;
    return `<div class="box" aria-live="polite"><b>${title}</b><span class="h">${esc(said || 'Listen for the tone.')}</span>${bar}</div>`;
  }
  return '';
}
let choosing = false;   // the next key you press is the one that makes the assistant listen
const KEYS = {45: 'Insert', 19: 'Pause', 145: 'ScrollLock', 33: 'PageUp', 34: 'PageDown', 35: 'End', 36: 'Home'};
const keyName = e => [e.metaKey && 'Win', e.ctrlKey && 'Ctrl', e.altKey && 'Alt', e.shiftKey && 'Shift', e.keyCode > 64 && e.keyCode < 91 ? String.fromCharCode(e.keyCode) : e.keyCode > 111 && e.keyCode < 136 ? `F${e.keyCode - 111}` : KEYS[e.keyCode] ?? 'Other'].filter(Boolean).join('+');
const keyBox = () => {
  if (!P.by_key) return '';
  const ask = choosing || !P.talk_key;
  return `<div class="box" aria-live="polite"><b>${ask ? 'Press the key you want' : `${esc(P.talk_key)} makes me listen`}</b><span class="h">${ask ? 'One of F1 to F11, or a letter together with Ctrl+Alt or Ctrl+Shift. Then press it whenever you want to talk.' : P.key_taken ? 'Another program uses it now, so it does not work. Choose another one.' : 'Press it, let go, and talk after the two tones. Press it again when you have finished, or just stop talking.'}</span><div class="acts" style="margin-top:12px">${ask ? `${btn('use-key', `Use ${esc(P.key_suggested)}`, 'check', 'key', P.key_suggested)}${P.talk_key ? btn('keep-key', 'Keep the old one') : ''}` : btn('new-key', 'Choose another key')}</div></div>`;
};
const nameForm = () => teaching?.form ? `<div class="box"><b>What should I be called?</b><span class="h">Any language. Say it three times after that, so that I know the sound.</span><form data-form="name"><input type="text" name="n" aria-label="New name" maxlength="24" required autocomplete="off" spellcheck="false"><button class="b key">Record</button></form></div>` : `<div class="acts">${btn('new-name', 'Teach a new name', 'plus', 'key')}</div>`;

const dayName = d => new Date(d + 'T12:00').toLocaleDateString('en-GB', {weekday: 'long', day: 'numeric', month: 'long'});
let counts = [0, 0, 0];
function counted() {
  const [woke, wrong, kept] = counts, times = n => `${n} ${n == 1 ? 'time' : 'times'}`;
  return `<p>Today I woke up ${times(woke)}, ${wrong} for nothing, and kept quiet ${times(kept)} for another voice.</p>`;
}
function days() {
  const found = log.filter(e => filter == 'all' || e[2] == filter);
  if (!found.length) return '<p class="h" style="margin-top:18px">Nothing here yet.</p>';
  let day = '';
  return found.map(([d, t, kind, title, words]) => { const head = d == day ? '' : `<div class="day">${dayName(d)}</div>`; day = d; return `${head}<div class="e"><time>${esc(t)}</time><b class="${kind == 'ignored' ? 'bad' : ''}">${esc(title)}</b><span class="h">${esc(words)}</span></div>`; }).join('');
}

// Turning on takes a moment. It is shown at once, and impatient presses must not hit the button that comes next in
// that place: all of them are ignored, until there were none for a moment.
const POWER = {on: 'Turning on…', off: 'Turning off…'};
const turning = () => POWER[busy?.[0]];
let homeButtons = '', changedAt = 0;
const justChanged = () => { const soon = performance.now() - changedAt < 1500; if (soon) changedAt = performance.now(); return soon; };

// The first page: large words in the sky, a line below them, and what you can do now
let said = '', written = '';
function headline() {   // [large, below, buttons]
  const pause = c => btn('pause', 'Pause', '', c), off = btn('off', 'Turn off'), again = btn('repeat', 'Repeat last reply');
  if (turning()) return [turning(), 'One moment, please.', ''];
  const large = MOODS[mood][1]();
  if (mood == 'off') return [large, `The microphone is closed. I stay off until you turn me on.${P.private ? '' : ' In Claude Code, the Space key works your own way again.'}`, btn('on', 'Turn on', '', 'key')];
  if (mood == 'paused') return [large, 'The microphone is closed until you resume.', btn('pause', 'Resume', '', 'key') + off];
  if (mood == 'asking') return [large, answerHint(), pause('') + off];
  if (mood == 'listening') return [large, 'Just stop talking when you’re done', pause('') + off];
  if (mood == 'thinking') return [large, 'You can go on with something else', pause('') + again + off];
  if (mood == 'speaking') return [...answer(large), btn('hush', 'Stop', '', 'key') + pause('') + off];
  return [large, P.by_key && P.talk_key && !P.key_taken ? `or press ${P.talk_key}` : 'Until then I only listen for my name', pause('key') + again + off];
}
function answer(otherwise) {   // the line that is being said: its first sentence is large when it is short
  const [, first, rest] = said.match(/^(.{4,58}?[.!?।])\s+(.+)$/su) ?? [, said, ''];
  return !said ? [otherwise, ''] : first.length <= 60 ? [first.replace(/\.$/, ''), rest] : [otherwise, said];
}
function now() {
  const [large, below, buttons] = headline(), key = JSON.stringify([large, below, buttons]);
  if (key == written) return;   // what stays the same does not move again
  const h = $('#head'), [before] = written ? JSON.parse(written) : [];
  written = key;
  if (large != before) {
    h.lang = /[\u0c00-\u0c7f]/.test(large) ? 'te' : 'en'; h.classList.toggle('long', large.length > 24);
    h.innerHTML = large.split(/\s+/).map((word, i) => `<span style="animation-delay:${i * .07}s">${esc(word)}</span>`).join(' ');
  }
  $('#sub').textContent = below;
  if ($('#acts').innerHTML != buttons) $('#acts').innerHTML = buttons;
}
const parts = () => { const all = PLACES[placeOf(tab)]; return all.length < 2 ? '' : `<nav class="parts" aria-label="${cap(placeOf(tab))}">${all.map(name => `<button data-to="${name}" ${name == tab ? 'aria-current="page"' : ''}>${NAV[name]}${name == 'app' && P.update.news ? ' •' : ''}</button>`).join('')}</nav>`; };

// Drawing the page
const EASE = 'cubic-bezier(.16,1,.3,1)';
const marks = () => new Map($$('.keys').map(k => [k.ariaLabel, $('[aria-pressed=true]', k)?.offsetLeft]));
const typing = () => {   // a form with something in it, or a time that is being set
  const at = document.activeElement;
  return $('#panel').contains(at) && (at.matches('[data-clock],textarea,#look') || $$('input', at.closest('form') ?? document.createElement('i')).some(field => field.value));
};
let holding = false;
function draw(fresh) {
  if (!P) return;
  const p = $('#panel'), y = p.scrollTop, old = marks(), at = document.activeElement, focus = at?.dataset ?? {}, below = p.contains(at), field = at?.name && at.form?.dataset.form, state = MOODS[mood];
  document.body.dataset.tab = tab; document.body.classList.toggle('busy', !!busy);
  $('#who').textContent = document.title = P.name; $('#mood').textContent = turning() ?? state[0];
  const set = turning() ?? (mood == 'off' ? 'off' : mood == 'paused' ? 'paused' : 'on');
  if (set != homeButtons) { homeButtons = set; changedAt = performance.now(); }
  now();
  if (PAGES[tab]) {
    if (!fresh && (typing() || holding)) waiting = true;   // do not take away what you are typing or dragging
    else {
      waiting = false; p.innerHTML = parts() + PAGES[tab](); p.scrollTop = fresh ? 0 : y;
      const again = at?.id == 'look' ? '#look' : focus.to && below ? `[data-to="${focus.to}"]` : focus.act ? `[data-act="${focus.act}"][data-v="${CSS.escape(focus.v ?? '')}"]` : focus.set ? `[data-set="${focus.set}"][data-v="${focus.v}"]` : focus.flip ? `[data-flip="${focus.flip}"]` : focus.slide ? `[data-slide="${focus.slide}"]` : focus.choose ? `[data-choose="${focus.choose}"]` : field ? `[data-form="${field}"] [name="${at.name}"]` : '';
      if (again && !fresh) $(again, p)?.focus({preventScroll: true});
    }
  }
  if (!$('#nav').children.length) $('#nav').innerHTML = Object.entries(PLACES).filter(([place]) => place != 'help').map(([place, [first]]) => `<button data-to="${first}" data-place="${place}">${CALLED[place] ?? cap(place)}</button>`).join('');
  $$('header [data-place]').forEach(e => e.dataset.place == placeOf(tab) ? e.setAttribute('aria-current', 'page') : e.removeAttribute('aria-current'));
  $('#nav [data-place=settings]').textContent = P.update.news ? 'Settings •' : 'Settings';   // a newer version is ready
  unsure();
  $('#panel').inert = !PAGES[tab]; $('#home').inert = tab != 'home'; $('#terminals').inert = tab != 'terminal'; $('#browse').inert = tab != 'browser';
  p.style.zoom = $('#home').style.zoom = $('#list').style.zoom = $('#crew').style.zoom = $('#flock').style.zoom = $('#bar').style.zoom = {normal: 1, large: 1.12, largest: 1.25}[P.text_size];
  if (!calm()) for (const k of $$('.keys')) { const e = $('[aria-pressed=true]', k), x = old.get(k.ariaLabel); if (e && x != null && x != e.offsetLeft) e.animate([{translate: `${x - e.offsetLeft}px 0`}, {translate: '0 0'}], {duration: 420, easing: EASE}); }
  terms.settled(); wake();
}
const arrive = () => calm() || [...$('#panel').children].forEach((e, i) => e.animate([{opacity: 0, translate: '0 26px'}, {opacity: 1, translate: '0 0'}], {duration: 620, delay: 60 + Math.min(i, 8) * 38, easing: EASE, fill: 'backwards'}));
let gone;
const say = words => { if (!words) return; const t = $('#toast'); t.textContent = words; t.classList.add('on'); clearTimeout(gone); gone = setTimeout(() => t.classList.remove('on'), 3400); };

// The engine
const engine = start(), sky = {running: false};
// Frosted glass is drawn by the engine, see Frost in src/engine.js: which parts of the page are made of it, how much colour and how much light comes through.
const FROSTED = [['header nav, header > .ic', 1.3, 1], ['#acts .b:not(.key)', 1, .8], ['#flock', 1.25, 1], ['.glass:not(.app, .pic, .plain, .web)', 1, 1]];
function frosted() {
  const found = [];
  for (const [which, colour, light] of FROSTED) for (const one of $$(which)) {
    const r = one.getBoundingClientRect();
    if (r.width < 2 || !one.checkVisibility({visibilityProperty: true})) continue;
    let seen = 1;
    for (let up = one; up != document.body; up = up.parentElement) seen *= getComputedStyle(up).opacity;
    if (seen > .01) found.push([r.x, r.y, r.width, r.height].map(n => Math.round(n * 4) / 4).concat(parseFloat(getComputedStyle(one).borderTopLeftRadius) || 0, colour, light, Math.round(seen * 100) / 100));
  }
  engine.frosted(found);
}
setInterval(() => { if (engine && !sky.running && !unseen()) { const was = engine.panes; frosted(); if (engine.panes != was) wake(); } }, 120);   // a part of the page moved while the ring rests
let away = false;   // the window is minimised
const unseen = () => document.hidden || away;
const RESTS = 6000;   // thousandths of a second without movement, then the engine gives its memory back
function pause() { sky.running = false; clearTimeout(sky.later); sky.later = setTimeout(() => { if (!sky.running) engine.release(); }, unseen() ? 500 : RESTS); }
// Not before the whole page is there: the drawing uses `web` and `terms`, from later scripts, and a picture that fails is never followed by another.
function wake() { if (engine && !sky.running && !unseen() && document.readyState != 'loading') { sky.running = true; requestAnimationFrame(loop); } }
addEventListener('DOMContentLoaded', wake);
// Where even the lightest picture is too slow the ring rests for a while, so that everything else stays quick. Later it is tried again, each time after a longer while.
const TOO_SLOW = 45, LOOKS = 4000, PATIENCE = 3;   // thousandths of a second for one picture, how long one look takes, and how many slow looks follow one another
const pressed = {last: 0, sum: 0, count: 0, slow: 0, minutes: 2};
function strain(ms) {
  const gone = ms - pressed.last;
  pressed.last = ms;
  if (strained || gone > 1000 || gone <= 0) return;   // the first picture after a rest says nothing
  if (engine && !engine.spent) return void (pressed.sum = pressed.count = pressed.slow = 0);   // first the engine draws a lighter picture, see Quality in src/engine.js
  pressed.sum += gone; pressed.count++;
  if (pressed.sum < LOOKS) return;
  pressed.slow = pressed.sum / pressed.count > TOO_SLOW ? pressed.slow + 1 : 0;
  pressed.sum = pressed.count = 0;
  if (pressed.slow >= PATIENCE) { pressed.slow = 0; rests(true); setTimeout(() => rests(false), pressed.minutes * 60000); pressed.minutes = Math.min(32, pressed.minutes * 2); }
}
function rests(on) { strained = on; document.body.classList.toggle('calm', calm()); wake(); }
// Where the ring stands beside the words of each place: across, down, and how high, of the window. In a narrow window it goes back to its usual place.
const USUAL = [.64, .52, .79], STAND = {now: [.735, .54, .63], browser: [.755, .6, .56], today: [.83, .56, .71], people: [.755, .52, .7], settings: [.79, .52, .68], help: [.79, .52, .68]};
function stands() {
  if (tab == 'terminal') return terms.ring();
  const wide = Math.min(1, Math.max(0, (innerWidth - 760) / 400)), [x, y, high] = USUAL.map((one, i) => (one + (STAND[placeOf(tab)][i] - one) * wide) * [innerWidth, innerHeight, innerHeight][i]);
  const card = tab == 'home' ? $('#flock').getBoundingClientRect().right : 0;   // never behind the list of your Claudes: you read and answer there
  if (!card) return [x, y, high];
  const size = Math.max(90, Math.min(high, innerWidth - card - 48));
  return [Math.max(x, card + 24 + size / 2), y, size];
}
function loop(ms) {
  const sound = audible();
  strain(ms);
  if (unseen()) return pause();
  engine.cover(web.covers); engine.calm = calm(); engine.level = sound ? Math.min(1, sound.reduce((sum, one) => sum + one, 0) / sound.length * 2.2) : loudness();
  engine.show(sound ? 'speaking' : shining()); engine.go({help: 'settings', browser: 'terminal'}[tab] ?? placeOf(tab)); engine.stand(stands()); engine.size(innerWidth, innerHeight); frosted(); terms.wave();
  sky.running = engine.frame(ms) || !!sound;
  if (sky.running) requestAnimationFrame(loop); else pause();
}
document.addEventListener('pointermove', e => { engine?.look(e.clientX / innerWidth * 2 - 1, e.clientY / innerHeight * 2 - 1); wake(); });
document.addEventListener('visibilitychange', () => unseen() && engine ? pause() : wake());

// Examples of the voices
let audio, playing = null, sound, meter, bins, mark;
function audible() {
  if (!audio || audio.paused || !meter) return null;
  meter.getByteFrequencyData(bins);
  return Array.from({length: 48}, (_, i) => (bins[2 + Math.floor(i * 1.7)] / 255) ** 1.6);
}
function hush() { if (audio) { audio.pause(); URL.revokeObjectURL(audio.src); } audio = playing = null; clearInterval(mark); }
async function play(v) {
  const same = playing == v;
  hush();
  if (P.voices[P.language].find(({name}) => name == v)?.lively && !P.lively_ready) return say('Press Use first: this voice then moves to this computer, 123 MB once.');
  if (same) return draw();
  const wait = setTimeout(() => say('Getting the example…'), 600), raw = await ask('sample', P.language, v);
  clearTimeout(wait);
  if (!/^[\w+/]+=*$/.test(raw)) return say(P.local_voice ? 'With “Speak without internet” on, I get no examples.' : 'I could not get the example. Is there internet?');
  if (playing) hush();   // another one was pressed meanwhile
  const mine = audio = new Audio(URL.createObjectURL(new Blob([Uint8Array.from(atob(raw), c => c.charCodeAt(0))], {type: raw.startsWith('UklGR') ? 'audio/wav' : 'audio/mpeg'})));
  if (!sound) { sound = new AudioContext(); meter = sound.createAnalyser(); meter.fftSize = 512; meter.smoothingTimeConstant = .55; bins = new Uint8Array(256); meter.connect(sound.destination); }
  sound.resume(); sound.createMediaElementSource(mine).connect(meter);
  mine.playbackRate = 1 + P.speed / 100; mine.onended = () => { if (audio == mine) { hush(); draw(); } };
  playing = v; ask('sounding'); mark = setInterval(() => ask('sounding'), 250);   // so that the assistant does not take it for you
  mine.play().then(wake).catch(() => { hush(); say('The example could not be played.'); });
  draw();
}

// What you do
const change = async (k, v) => say(await ask('change', k, v));
const teach = async (what, name = '', again = false) => { teaching = null; say(await ask('teach', what, name, again)); };
const READS = {   // what a page shows besides the settings; looked at again every few seconds
  today: async () => { const days = which, [waiting, done] = await Promise.all([ask('reminders'), ask('finished', days), doubts()]); if (days != which) return null;   // another button was pressed meanwhile
    page_.reminders = waiting?.waiting ? waiting : {waiting: [], last: ''}; return [page_.reminders, page_.finished = list(done), page_.missed, page_.refused]; },
  help: async () => { const [all, now] = await Promise.all([ask('history'), ask('counts')]); log = list(all); counts = Array.isArray(now) ? now : [0, 0, 0]; return [log, counts]; },
};
const list = answer => Array.isArray(answer) ? answer : [];
/** The sounds that may have been you. "Not me" only takes one out of sight; it teaches nothing. */
async function doubts() {
  const [calls, messages] = await Promise.all([ask('just_missed'), ask('just_refused')]), open = all => list(all).filter(([when]) => !page_.others.has(when));
  page_.missed = open(calls); page_.refused = open(messages);
  unsure();
}
function unsure() {   // their number beside "Today", on every page
  const place = $('#nav [data-place=today]'), n = mood == 'off' ? 0 : page_.missed.length + page_.refused.length, words = `Today${n ? `<i class="num_" title="Was that you?">${n}</i>` : ''}`;
  if (place && place.was != words) { place.was = words; place.innerHTML = words; }
}
let seen = '';
async function read() {
  const at = tab, found = await READS[at]?.(), now = found && JSON.stringify([at, found]);
  if (now && now != seen && at == tab) { seen = now; draw(); }
}
const told = async (what, ...details) => { say(await ask(what, ...details)); read(); };
async function check() {
  if (page_.checking) return;
  page_.checking = true; draw();
  const found = await ask('check');
  page_.checking = false; page_.check = Array.isArray(found) ? found : [['The check', false, 'It did not finish.']];
  if (tab == 'help') draw();
}
function go(to) { if (to == tab || !NAV[to]) return; hush(); teaching = null; choosing = false; tab = to; seen = ''; colour(); read(); draw(1); arrive(); terms.shown(); web.shown(); }
async function turn(on) {
  if (busy) return say('One moment, I am still busy.');
  busy = [on ? 'on' : 'off', '']; draw();
  const problem = await ask('power', on);
  if (problem) { busy = null; draw(); say(problem); }
}
async function takeKey(keys) {
  const problem = await ask('choose_key', keys);
  if (problem) return say(problem);
  choosing = false; P.talk_key = keys; draw(); say(`${keys} makes me listen now.`);
}
const ACT = {
  why: v => { page_.told[page_.told.has(v) ? 'delete' : 'add'](v); draw(); }, adding: () => { page_.adding = !page_.adding; draw(); if (page_.adding) $('[data-form=reminder] [name=n]')?.focus(); }, project: v => terms.project(v), terminals: () => { go('terminal'); terms.acts.set(); },
  go, play, hush: () => ask('hush'), pause: () => ask('pause'), repeat: () => ask('repeat'), on: () => turn(true), off: () => turn(false),
  names: () => { page_.naming = !page_.naming; if (!page_.naming) teaching = null; draw(); }, name: v => { page_.naming = false; teach('name', v); }, also: v => teach('also', v), not: v => ask('forget', 'not', v).then(say), 'name-again': v => teach('name', v, true), 'also-again': v => teach('also', v, true),
  'new-name': () => { teaching = {form: 1}; draw(); $('[name=n]').focus(); }, voice: v => change('voice', v), me: () => teach('me'), answers: () => teach('answers'),
  forget: v => ask('forget', 'forget', v).then(say), 'forget-site': v => ask('browser_site', v).then(answer => say(answer?.problem ?? 'Claude asks again before it.')), 'forget-key': () => ask('forget_key').then(say), 'forget-note': v => ask('forget_note', v).then(say), 'forget-fact': v => ask('forget_fact', v).then(say), 'forget-reminder': v => told('forget_reminder', ...JSON.parse(v)), 'forget-word': v => ask('forget_word', v).then(say),
  'new-key': () => { choosing = true; draw(); }, 'keep-key': () => { choosing = false; draw(); }, 'use-key': takeKey, 'forget-command': v => ask('forget_command', v).then(say),
  report: async () => { page_.report = String(await ask('report')); draw(); $('#report')?.focus(); },
  'copy-report': () => { const text = $('#report'); if (!text) return; page_.report = text.value; text.select(); say(document.execCommand('copy') ? 'Copied. Paste it where you want.' : 'Press Ctrl+C now.'); },
  snooze: () => told('snooze'), 'was-me': v => told('was_me', +v), 'not-me': v => { page_.others.add(+v); for (const kind of ['missed', 'refused']) page_[kind] = page_[kind].filter(([when]) => when != v); draw(); }, check, easier: () => { P.sensitivity = 'easy'; draw(); change('sensitivity', 'easy'); }, backup: () => told('backup'), 'look-update': () => told('look_for_update'), update: () => ask('update').then(say),
};
const TERMINALS = '#terminals,#browse,#sheet,#chooser,#flock,#asks,#rowmenu,#jump';
const RECORDS = ['name', 'also', 'me', 'answers', 'friend'];
document.addEventListener('click', e => {
  const t = e.target.closest('button');
  if (!t || t.closest(TERMINALS)) return;   // those are in terminal.js
  const d = t.dataset;
  if (['on', 'off', 'pause', 'hush'].includes(d.act) && justChanged()) return;
  if (d.to) go(d.to);
  else if (d.set == 'filter') { filter = d.v; draw(); }
  else if (d.set == 'days') { which = d.v; draw(); read(); }
  else if (d.set) { P[d.set] = d.v; draw(); change(d.set, d.v); }
  else if (d.act) ACT[d.act]?.(d.v);
});
document.addEventListener('change', e => {
  if (e.target.closest(TERMINALS)) return;
  const {dataset: d, checked, value} = e.target;
  if (d.clock) { if (value) { P[d.clock] = value; change(d.clock, value); } }
  else if (d.flip) { P[d.flip] = checked; setTimeout(draw, 300); change(d.flip, checked); }
  else if (d.choose) { hush(); change(d.choose, value); }
  else if (d.slide) { holding = false; P[d.slide] = +value; change(d.slide, +value); }
});
document.addEventListener('input', e => {
  if (e.target.closest(TERMINALS)) return;
  const t = e.target, k = t.dataset.slide;
  if (k) { holding = true; t.style = fill(+t.value, +t.min, +t.max); t.nextElementSibling.textContent = reads[k](+t.value); }
  else if (t.id == 'report') page_.report = t.value;   // what you add stays when the page is drawn again
  else if (t.id == 'look') { page_.search = t.value; $('#known').innerHTML = known(); }
});
document.addEventListener('toggle', e => { const fold = e.target.dataset?.fold; if (fold) page_.open[e.target.open ? 'add' : 'delete'](fold); }, true);
document.addEventListener('focusout', () => setTimeout(() => waiting && draw(), 200));
document.addEventListener('submit', async e => {
  e.preventDefault();
  const box = $('[name=n]', e.target), value = box.value.trim(), form = e.target.dataset.form;
  if (!value) return;
  if (['word', 'reminder', 'command'].includes(form)) {
    const problem = await (form == 'command' ? ask('add_command', value, e.target.elements.right.value) : form == 'word' ? ask('remember_word', value, e.target.elements.right.value) : ask('remind', e.target.elements.at.value, value, e.target.elements.every.value));
    if (problem) return say(problem);
    e.target.reset(); document.activeElement.blur(); say(form == 'reminder' ? 'I will remind you.' : 'Remembered.'); if (form == 'reminder') { page_.adding = false; draw(); }
    return read();
  }
  box.value = '';
  if (form == 'key') { const problem = await ask('save_key', value); say(problem || 'Saved. The Sarvam voices are unlocked.'); }
  else teach(form, value, form == 'name' && P.names.includes(value));
});
document.addEventListener('keydown', e => {
  if (tab == 'listening' && P?.by_key && (choosing || !P.talk_key) && !['Tab', 'Escape', 'Enter', ' '].includes(e.key) && !e.repeat && !/^(Control|Alt|AltGraph|Shift|Meta)$/.test(e.key)) { e.preventDefault(); return void takeKey(keyName(e)); }
  if (e.key == 'Escape' && choosing) { choosing = false; return draw(); }
  if (!/^Arrow(Left|Right)$/.test(e.key) || e.target.matches('input,select,textarea') || e.target.closest(TERMINALS)) return;
  const all = Object.keys(NAV), to = all[all.indexOf(tab) + (e.key == 'ArrowRight' ? 1 : -1)];
  if (to) { go(to); ($(`#panel [data-to=${to}]`) ?? $(`header [data-to=${to}]`)).focus({preventScroll: true}); }
});
addEventListener('resize', wake);
setInterval(() => { if (!document.hidden) { read(); if (tab != 'today') doubts(); } }, 3000);
let hiddenAt = 0;
const LONG_AWAY = 5 * 60000;
document.addEventListener('visibilitychange', () => { if (document.hidden) hiddenAt = Date.now(); else if (hiddenAt && Date.now() - hiddenAt > LONG_AWAY) terms.load().then(terms.away); });

const page = {
  begin() { terms.begin(); draw(1); terms.load().then(terms.away); },
  mood(before) { said = ''; if (mood == 'speaking' && before != 'speaking') ask('said').then(words => { if (typeof words == 'string') { said = words; now(); terms.settled(); } }); draw(); },
  picture: () => draw(),
  small: on => { away = on; if (engine) on ? pause() : wake(); },
  terminals: (...news) => terms.news(...news), browser: news => web.news(news), key: name => web.key(name), says: words => say(words),
  shines: () => tab == 'terminal' ? terms.shines() : mood,   // see scene.js
  coloured: now => ask('colour', now),
  busy(b) { busy = b; if (b) b.at = performance.now(); draw(); },
  done(what, good, words) { busy = teaching = null; draw(); if (!good || RECORDS.includes(what) || what == 'private' || what == 'group') say(words); },
};
