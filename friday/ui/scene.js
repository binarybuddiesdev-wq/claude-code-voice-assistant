// Shared by the window and the widget: what the assistant tells the page, and the glass engine behind the words (engine.js).
const $ = (q, r = document) => r.querySelector(q), $$ = (q, r = document) => [...r.querySelectorAll(q)], root = document.documentElement;
const icon = n => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${ICONS[n]}</svg>`;
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const cap = s => s ? s[0].toUpperCase() + s.slice(1) : '';

let P = null, mood = 'off', level = 0, pitches = [];   // P = the picture: all settings, see app.py
const MOODS = {   // its name, the large words, and the colour behind them
  off: ['Off', () => 'I’m off', '#16181d'], waiting: ['Waiting', () => `Say “${P.wake_phrase}”`, '#081b45'], listening: ['Listening', () => 'I’m listening', '#4a0a2c'],
  thinking: ['Working', () => 'Claude is on it', '#101c58'], speaking: ['Speaking', () => 'Here’s your answer', '#04323c'],
  asking: ['Needs your answer', () => 'Yes, or no?', '#42260a'], paused: ['Paused', () => 'I’m paused', '#141c30'],
};
const answerHint = () => P.voice_answers && P.knows_answers ? 'Answer on the screen, or by voice after the two tones' : 'Answer on the screen';
let strained = false;   // the computer is slow at this moment, see window.js
const calm = () => strained || P?.movement == 'calm' || matchMedia('(prefers-reduced-motion:reduce)').matches;
const ask = (what, ...details) => pywebview.api[what](...details).catch(() => 'That did not work.');

// The engine. Without it, on a computer that cannot draw it, the page is the same with a plain sky.
function start(options) {
  try { return new Engine($('#sky'), options); } catch (problem) { console.warn('no 3D here', problem); $('#sky').remove(); return null; }
}
const loudness = () => mood == 'listening' ? level : mood == 'speaking' && pitches.length ? Math.min(1, pitches.reduce((sum, one) => sum + one, 0) / pitches.length * 2.2) : 0;
const LAMPS = {   // the second lamp and the glow of each state, as in the engine: the switches shine in them
  off: ['#5a616e', '#3a3f48'], waiting: ['#8fb8ff', '#dbe9ff'], listening: ['#ff4f86', '#ffb27a'], thinking: ['#7d6bff', '#a9c0ff'], speaking: ['#2fd6c4', '#b9ffe4'], asking: ['#ffb648', '#ffdf9e'], paused: ['#7f8ea8', '#8794ab'],
};
const shining = () => page.shines?.() ?? mood;   // the state whose colours are shown
function colour() { const now = shining(); root.style.setProperty('--deep', MOODS[now][2]); ['--lamp', '--glow'].forEach((name, i) => root.style.setProperty(name, LAMPS[now][i])); page.coloured?.(now); }

// What the assistant tells the page
const friday = {
  live(...news) { const before = mood; [mood, level, pitches] = [news[0], news[1] / 255, news[2].map(v => v / 255)]; if (before != mood) { colour(); page.mood(before); } },
  picture(p) { P = p; document.body.classList.toggle('calm', calm()); page.picture(); },
  small(on) { page.small?.(on); },
  terminals(...news) { page.terminals?.(...news); },
  browser(news) { page.browser?.(news); }, browser_key(name) { page.key?.(name); }, browser_says(words) { page.says?.(words); },
  busy(b) { page.busy?.(b); },
  done(...news) { page.done?.(...news); },
};
async function begin() {
  const start = await pywebview.api.start();
  await Promise.all([document.fonts.load('300 20px "Funnel Display"'), document.fonts.load('300 20px "Anek Telugu"', 'జ')]);
  if (start.little_memory) engine?.spare();
  friday.picture(start.picture); colour(); friday.live(...start.live); friday.busy(start.busy);
  page.begin();
}
addEventListener('DOMContentLoaded', () => window.pywebview?.api?.start ? begin() : addEventListener('pywebviewready', begin));
