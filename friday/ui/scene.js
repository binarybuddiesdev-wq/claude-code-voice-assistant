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
const calm = () => P?.movement == 'calm' || matchMedia('(prefers-reduced-motion:reduce)').matches;
const ask = (what, ...details) => pywebview.api[what](...details).catch(() => 'That did not work.');

// The engine. Without it, on a computer that cannot draw it, the page is the same with a plain sky.
function start(options) {
  try { return new Engine($('#sky'), options); } catch (problem) { console.warn('no 3D here', problem); $('#sky').remove(); return null; }
}
const loudness = () => mood == 'listening' ? level : mood == 'speaking' && pitches.length ? Math.min(1, pitches.reduce((sum, one) => sum + one, 0) / pitches.length * 2.2) : 0;
function colour() { root.style.setProperty('--deep', MOODS[mood][2]); }

// What the assistant tells the page
const friday = {
  live(...news) { const before = mood; [mood, level, pitches] = [news[0], news[1] / 255, news[2].map(v => v / 255)]; if (before != mood) { colour(); page.mood(before); } },
  picture(p) { P = p; document.body.classList.toggle('calm', calm()); page.picture(); },
  busy(b) { page.busy?.(b); },
  done(...news) { page.done?.(...news); },
};
async function begin() {
  const start = await pywebview.api.start();
  await Promise.all([document.fonts.load('300 20px "Funnel Display"'), document.fonts.load('300 20px "Anek Telugu"', 'జ')]);
  friday.picture(start.picture); colour(); friday.live(...start.live); friday.busy(start.busy);
  page.begin();
}
addEventListener('DOMContentLoaded', () => window.pywebview?.api?.start ? begin() : addEventListener('pywebviewready', begin));
