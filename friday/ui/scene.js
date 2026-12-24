// Shared by the window and the widget: what the assistant tells the page, and what the wall of pins builds.
const $ = (q, r = document) => r.querySelector(q), $$ = (q, r = document) => [...r.querySelectorAll(q)], root = document.documentElement;
const icon = n => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${ICONS[n]}</svg>`;
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const cap = s => s ? s[0].toUpperCase() + s.slice(1) : '';

let P = null, mood = 'off', level = 0, pitches = [];   // P = the picture: all settings, see app.py
const MOODS = {
  off: ['Off', () => 'I’m off'], waiting: ['Waiting', () => `Say “${P.wake_phrase}”`], listening: ['Listening', () => 'I’m listening'],
  thinking: ['Working', () => 'Claude is on it'], speaking: ['Speaking', () => 'Here’s your answer'],
  asking: ['Needs your answer', () => 'Yes, or no?'], paused: ['Paused', () => 'I’m paused'],
};
const answerHint = () => P.voice_answers && P.knows_answers ? 'Answer on the screen, or by voice after the two tones' : 'Answer on the screen';
const calm = () => P?.movement == 'calm' || matchMedia('(prefers-reduced-motion:reduce)').matches;
const ask = (what, ...details) => pywebview.api[what](...details).catch(() => 'That did not work.');

// Shapes, drawn in units of pins with the middle of the wall at 0,0
const text = (s, w, hmax = 30) => x => {
  let z = hmax;
  const font = () => x.font = `800 ${z}px "Host Grotesk","Anek Telugu","Nirmala UI",sans-serif`;
  font();
  const m = x.measureText(s).width;
  if (m > w) { z *= w / m; font(); }
  x.textAlign = 'center'; x.textBaseline = 'alphabetic';
  const q = x.measureText(s);
  x.fillText(s, 0, (q.actualBoundingBoxAscent - q.actualBoundingBoxDescent) / 2);
};
const line = (x, width, ...points) => { x.lineWidth = width; x.beginPath(); points.forEach(([a, b], i) => i ? x.lineTo(a, b) : x.moveTo(a, b)); x.stroke(); };
const tick = (x, c, s) => line(x, s * .24, [c - s * .42, s * .04], [c - s * .1, s * .36], [c + s * .46, -s * .34]);
const cross = (x, c, s) => { line(x, s * .24, [c - s * .34, -s * .34], [c + s * .34, s * .34]); line(x, s * .24, [c + s * .34, -s * .34], [c - s * .34, s * .34]); };
const both = s => x => { tick(x, -s * .72, s); cross(x, s * .72, s); };
const person = (x, c, s, a = 1) => { x.globalAlpha = a; x.beginPath(); x.arc(c, -s * .3, s * .24, 0, 7); x.fill(); x.beginPath(); x.ellipse(c, s * .52, s * .46, s * .44, 0, Math.PI, 0); x.fill(); x.globalAlpha = 1; };
const lock = s => x => {
  x.lineWidth = s * .13; x.beginPath(); x.arc(0, -s * .18, s * .25, Math.PI, 0); x.moveTo(s * .25, -s * .18); x.lineTo(s * .25, 0); x.moveTo(-s * .25, -s * .18); x.lineTo(-s * .25, 0); x.stroke();
  x.beginPath(); x.roundRect(-s * .45, -s * .02, s * .9, s * .62, s * .1); x.fill();
  x.fillStyle = '#000'; x.beginPath(); x.arc(0, s * .23, s * .09, 0, 7); x.fill(); x.fillRect(-s * .035, s * .23, s * .07, s * .18);
};
const sliders = s => x => [-.5, 0, .5].forEach((y, i) => { x.globalAlpha = .45; line(x, s * .09, [-s * .7, y * s], [s * .7, y * s]); x.globalAlpha = 1; x.beginPath(); x.arc([-.3, .38, -.02][i] * s, y * s, s * .17, 0, 7); x.fill(); });
const bars = (w, h) => x => { const D = [2, 1, 1, 3, 5, 4, 7, 6, 3, 8, 10, 7], g = w / D.length; D.forEach((v, i) => { x.globalAlpha = .4 + .6 * v / 10; x.fillRect(-w / 2 + i * g + .5, h / 2 - h * v / 10, g - 1.4, h * v / 10); }); x.globalAlpha = 1; };
const pauseMark = s => x => { x.globalAlpha = .55; x.fillRect(-s * .42, -s * .5, s * .28, s); x.fillRect(s * .14, -s * .5, s * .28, s); x.globalAlpha = 1; };
const power = s => x => { x.globalAlpha = .55; x.lineWidth = s * .16; x.beginPath(); x.arc(0, s * .06, s * .42, -Math.PI * .3, Math.PI * 1.3); x.stroke(); line(x, s * .16, [0, -s * .5], [0, -s * .02]); x.globalAlpha = 1; };
const none = () => {};
const shapeFor = (m, w) => ({waiting: text(P.wake_phrase.toUpperCase(), w, w * .42), asking: both(w * .36), paused: pauseMark(w * .36), off: power(w * .4)}[m] || none);

// How the pins move while something happens
const bandNow = new Float32Array(48);
let loud = 0;
function hear(target, strength) {   // the sound arrives twenty times a second; the pins move sixty times
  for (let i = 0; i < 48; i++) bandNow[i] += ((target?.[i] ?? 0) - bandNow[i]) * .3;
  loud += (strength - loud) * .25;
}
const swell = (x, z, t) => .32 * Math.sin(x * .11 + t * .9) * Math.sin(z * .13 - t * .7);
const wave = (s, idle) => (i, x, z, d, t) => {
  const a = Math.abs(x) * s;
  if (a > 1) return swell(x, z, t);
  const b = idle ? idle * (.35 + .65 * Math.abs(Math.sin(x * .55 + t * 5) * Math.sin(x * .21 - t * 3.1))) : bandNow[Math.min(47, a * 40 | 0)];
  const half = (1 + 13 * b * (1 - a * a * .7)) * (s > .03 ? .62 : 1), e = half - Math.abs(z);
  return e > 0 ? (1.6 + 4.6 * b) * Math.min(1, e * .7) : swell(x, z, t);
};
const rings = (lv, gap = .55, size = .055) => (i, x, z, d, t) => Math.max(0, Math.sin(d * gap - t * 6)) * (2.6 + 5.5 * lv) * Math.exp(-d * size);
const orbit = s => (i, x, z, d, t) => {
  const R = 15.5 * s, n = ((Math.atan2(z, x) + t * 3.4) % 6.2832 + 6.2832) % 6.2832, e = Math.abs(d - R);
  return e < 4.2 * s ? 6 * (1 - n / 6.2832) ** 1.6 * Math.min(1, (4.2 * s - e) * .8) : swell(x, z, t);
};
const paint = (wall, now) => { const c = getComputedStyle(root), v = n => c.getPropertyValue(n).trim(); wall.colours(v('--field'), v('--top'), v('--far'), now); };

// What the assistant tells the page
const friday = {
  live(...news) { const before = mood; [mood, level, pitches] = [news[0], news[1] / 255, news[2].map(v => v / 255)]; if (before != mood) page.mood(); },
  picture(p) { const old = P; P = p; if (!old || root.dataset.theme != p.material) { root.dataset.theme = p.material; page.repaint(!old || calm()); } page.picture(old); },
  busy(b) { page.busy?.(b); },
  done(...news) { page.done?.(...news); },
};
async function begin() {
  const start = await pywebview.api.start();
  await Promise.all([document.fonts.load('800 20px "Host Grotesk"'), document.fonts.load('800 20px "Anek Telugu"', 'జ')]);
  friday.picture(start.picture); friday.live(...start.live); friday.busy(start.busy);
  page.begin();
}
addEventListener('DOMContentLoaded', () => window.pywebview?.api?.start ? begin() : addEventListener('pywebviewready', begin));
