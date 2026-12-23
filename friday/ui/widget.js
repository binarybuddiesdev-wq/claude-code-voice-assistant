// The small window in the corner. While nothing happens it draws nothing at all.
const wall = new Wall($('#pins'), {cols: 100, rows: 54, shadow: 1024});
let still = 0, last = 0, from = null, shown = '', running = false, resting = false;
wall.eyeTo.set(0, 64, 27); wall.eye.copy(wall.eyeTo); wall.lookTo.set(0, 0, 0); wall.U.peak.value = 4;
const move = () => ({listening: rings(loud, .6, .065), thinking: orbit(.8), speaking: wave(1 / 42)}[mood]);
function wake() { still = 0; if (!running && !resting) { running = true; last = performance.now(); requestAnimationFrame(loop); } }
function loop(ms) {
  if (document.hidden || resting) { running = false; return; }
  const dt = Math.min(.033, (ms - last) / 1000); last = ms;
  hear(mood == 'speaking' ? pitches : null, mood == 'listening' ? level : 0);
  wall.size($('#pins').clientWidth, 112, Math.min(devicePixelRatio, 1.5));
  const live = calm() && mood == 'thinking' ? null : move(), most = wall.step(dt, live, 4);
  wall.draw(dt);
  still = most < .02 && !live ? still + 1 : 0;
  if (still > 40 && wall.U.front.value > 999) { running = false; return; }
  requestAnimationFrame(loop);
}
const page = {
  rest(on) { resting = on; if (!on) wake(); },   // while the large window is open
  begin: wake, repaint(now) { paint(wall, now); wake(); }, picture() { this.mood(); },
  mood() {
    if (!P) return;
    $('#who').textContent = mood == 'asking' ? MOODS.asking[0] : P.wake_phrase;
    $('#now').textContent = mood == 'asking' ? answerHint() : `${MOODS[mood][0]}. ${MOODS[mood][1]()}`;
    $('#stop').hidden = mood != 'speaking'; $('#stop').innerHTML = icon('square');
    $('#pause').innerHTML = icon(mood == 'paused' ? 'mic-off' : 'mic'); $('#pause').classList.toggle('off', mood == 'paused');
    const key = mood + P.wake_phrase;
    if (key != shown) { shown = key; wall.relief(shapeFor(mood, mood == 'waiting' ? 82 : 64)); }
    wake();
  },
};
document.addEventListener('visibilitychange', () => document.hidden || wake());
$('#open').addEventListener('pointerdown', e => from = [e.screenX, e.screenY]);
const moved = e => from && Math.hypot(e.screenX - from[0], e.screenY - from[1]) > 5;
addEventListener('pointerup', e => moved(e) && ask('dropped'));
$('#open').addEventListener('click', e => { if (!moved(e)) ask('open'); from = null; });
$('#stop').addEventListener('click', () => ask('hush'));
$('#pause').addEventListener('click', () => ask('pause'));
