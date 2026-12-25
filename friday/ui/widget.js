// The small window in the corner: the same engine, smaller. While nothing happens it draws nothing at all.
const engine = start({count: 72, dust: 900, small: true, sharpest: 1.25});
let from = null, resting = false, running = false;
function wake() { if (engine && !running && !resting && !document.hidden) { running = true; requestAnimationFrame(loop); } }
function loop(ms) {
  if (document.hidden || resting) { running = false; return; }
  engine.calm = calm(); engine.level = loudness(); engine.size(innerWidth, innerHeight);
  running = engine.frame(ms) && !(mood == 'waiting' && engine.since > 6);   // the large window goes on breathing, this one is only in the corner of your eye
  if (running) requestAnimationFrame(loop);
}
const page = {
  rest(on) { resting = on; if (!on) wake(); },   // while the large window is open
  begin() { engine?.show(mood); wake(); }, picture() { this.mood(); },
  mood() {
    if (!P) return;
    $('#who').textContent = mood == 'asking' ? MOODS.asking[0] : P.wake_phrase;
    $('#now').textContent = mood == 'asking' ? answerHint() : `${MOODS[mood][0]}. ${MOODS[mood][1]()}`;
    $('#stop').hidden = mood != 'speaking'; $('#stop').innerHTML = icon('square');
    $('#pause').innerHTML = icon(mood == 'paused' ? 'mic-off' : 'mic'); $('#pause').classList.toggle('off', mood == 'paused');
    engine?.show(mood); wake();
  },
};
document.addEventListener('visibilitychange', wake);
$('#open').addEventListener('pointerdown', e => from = [e.screenX, e.screenY]);
const moved = e => from && Math.hypot(e.screenX - from[0], e.screenY - from[1]) > 5;
addEventListener('pointerup', e => moved(e) && ask('dropped'));
$('#open').addEventListener('click', e => { if (!moved(e)) ask('open'); from = null; });
$('#stop').addEventListener('click', () => ask('hush'));
$('#pause').addEventListener('click', () => ask('pause'));
