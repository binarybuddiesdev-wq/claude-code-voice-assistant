// The three windows in the middle of the Terminal page: what is behind a terminal, the settings, and where a new one opens. `about` is what terminal.js shares with them.
// The sign of each shell, the same on a tab, in the menu and in the settings: its real one, from Windows Terminal and Git on this computer. These here are drawn, for a computer that does not have them.
const SLANT = '<path class="z" d="M4.6 2.5h13.2L15.4 17.5H2.2z"/><path class="y" d="m6.7 6.3 4 3.7-5 3.7M10.8 13.7h3"/>', BOX = '<rect class="z" x="1.7" y="2.7" width="16.6" height="14.6" rx="2.5"/><path class="y" d="m5 7 3 3-3 3M9.8 13h4.5"/>';
const MARKS = {powershell: SLANT, cmd: BOX, 'vs-cmd': BOX, 'vs-powershell': SLANT, bash: '<rect class="z" x="1.7" y="2.7" width="16.6" height="14.6" rx="2.5"/><path class="y" d="M13 7.2c-.6-.9-1.7-1.3-3-1.3-1.7 0-2.9.8-2.9 2 0 2.9 6 1.3 6 4.2 0 1.3-1.3 2.1-3.1 2.1-1.4 0-2.6-.5-3.2-1.5M10 4.3v11.4"/>'};
const shellMark = shell => shellMark.real[shell] ? `<img class="sh_" src="${esc(shellMark.real[shell])}" alt="" draggable="false">` : `<svg class="sh_ ${MARKS[shell] ? shell : 'powershell'}" viewBox="0 0 20 20" aria-hidden="true">${MARKS[shell] ?? SLANT}</svg>`;
shellMark.real = {};

function makeSheets(about) {
  const sheet = $('#sheet'), {IC, tell} = about;
  const shut = `<button class="ic" data-act="done" aria-label="Close"><svg viewBox="0 0 20 20">${IC.close}</svg></button>`;
  function open(kind, html) { about.noMenus(); document.body.append($('#toast')); sheet.className = kind; sheet.innerHTML = html; if (!sheet.open) sheet.showModal(); sheet.focus(); }
  sheet.addEventListener('close', () => { if (engine) engine.onDrawn = null; document.body.append($('#toast')); about.type(); });
  sheet.addEventListener('pointerdown', e => { if (e.target == sheet) sheet.close(); });

  // What is behind a terminal: the ring, nothing, or a picture
  const NAMES = {app: ['Ring', 'It moves with your voice'], none: ['Plain', 'Nothing but your text']};
  const RING = {kind: 'app', dark: 66};
  let looked = null, darker = null;   // the terminal in question; its darkness is saved when you let go of the slider
  function wallpaper() {
    const t = looked = about.now();
    if (!t) return tell('Open a terminal first');
    open('walls', `<div class="hero"><div class="layers"></div><canvas class="ringview"></canvas><div class="dusk"></div><pre>${esc(about.peek(9))}</pre><header><div><h2 id="what"></h2><p id="whose"></p></div></header>${shut}</div><div class="tiles" role="radiogroup" aria-label="Background"></div><footer><div class="shade_"><label for="dusk">Darkness</label><input id="dusk" type="range"><span id="read" role="status"></span></div><button class="b" data-act="bgall">Use on all terminals</button><button class="b main" data-act="done">Done</button></footer>`);
    tiles(); look();
    $('#dusk').oninput = e => { t.mine = performance.now(); t.ground = {...t.ground, dark: +e.target.value}; look(); };
    $('#dusk').onchange = () => about.keepGround(t);
    if (engine) { engine.onDrawn = ringView; engine.rest = 0; wake(); }
  }
  function ringView(picture, at) {   // the ring as it is drawn at this moment, also in the small tile
    if (!at || !sheet.open || !looked) return;
    const k = picture.width / innerWidth;
    for (const view of $$('canvas', sheet)) {
      const big = view.className == 'ringview', wide = view.clientWidth, high = view.clientHeight;
      if (big && looked.ground.kind != 'app' || !wide) continue;
      if (view.width != wide * 2) { view.width = wide * 2; view.height = high * 2; }
      let h = at[2] / (big ? .86 : .72), w = h * wide / high;
      if (w > innerWidth) { w = innerWidth; h = w * high / wide; }
      const x = big ? Math.max(0, Math.min(innerWidth - w, at[0] - w * .72)) : at[0] - w / 2, y = Math.max(0, Math.min(innerHeight - h, at[1] - h / 2)), g = view.getContext('2d'), gap = Math.max(0, -x) / w * view.width;
      g.fillStyle = getComputedStyle(root).getPropertyValue('--deep'); g.fillRect(0, 0, view.width, view.height);
      if (gap) g.drawImage(picture, 0, y * k, 1, h * k, 0, 0, gap + 2, view.height);
      g.drawImage(picture, Math.max(0, x) * k, y * k, (w + Math.min(0, x)) * k, h * k, gap, 0, view.width - gap, view.height);
    }
  }
  function tiles() {
    const now = looked.ground, tile = (act, name, inside, on, wall) => `<span class="tile"><button role="radio" aria-checked="${on}" data-act="${act}" ${wall ? `data-pic="${esc(wall.id)}"` : ''} aria-label="${esc(name)}">${inside}</button><small>${esc(name)}</small>${wall?.own ? `<button class="gone" data-act="bggone" data-pic="${esc(wall.id)}" aria-label="Remove ${esc(name)}" title="Remove this picture">×</button>` : ''}</span>`;
    $('.tiles', sheet).innerHTML = tile('bgapp', 'Ring', '<canvas></canvas>', now.kind == 'app') + tile('bgnone', 'Plain', '<i class="plain_">&gt;_</i>', now.kind == 'none')
      + walls.list.map(wall => tile('bgpic', wall.name, '<img alt="">', now.pic == wall.id, wall)).join('') + '<span class="tile"><button class="add" data-act="bgadd" aria-label="Add your picture"><svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg></button><small>Your picture</small></span>';
    $$('.tiles img', sheet).forEach((img, i) => walls.show(walls.list[i], true).then(url => { if (url) img.src = url; }));
  }
  /** Everything in the window that follows from what is chosen. */
  function look() {
    about.paper();
    if (sheet.className != 'walls' || !sheet.open) return;
    const t = looked, now = t.ground, hero = $('.hero', sheet), layers = $('.layers', hero), wall = now.kind == 'pic' && walls.find(now.pic), source = now.pic ?? now.kind;
    if (layers.dataset.of != source) {
      layers.dataset.of = source;
      const layer = document.createElement('div');
      layer.style.background = '#0b0d12'; layers.append(layer);
      if (wall) walls.show(wall).then(url => { if (url) layer.style.background = `url("${url}") center/cover`; });
      setTimeout(() => { while (layers.children.length > 1) layers.firstChild.remove(); }, 520);
    }
    hero.className = `hero ${now.kind}`; hero.style.setProperty('--dim', `${now.kind == 'none' ? 0 : now.dark}%`);
    $('#what').textContent = wall ? wall.name : (NAMES[now.kind] ?? NAMES.app)[0];
    $('#whose').textContent = now.kind == 'pic' ? `Behind ${t.name}` : `Behind ${t.name}. ${NAMES[now.kind][1]}`;
    const dusk = $('#dusk');
    dusk.min = now.kind == 'app' ? 35 : 0; dusk.max = 92; dusk.value = now.dark ?? 0; dusk.disabled = now.kind == 'none'; dusk.style.backgroundImage = '';
    if (wall) walls.show(wall, true).then(url => { if (url && t.ground.pic == wall.id) dusk.style.backgroundImage = `linear-gradient(90deg,transparent,#000 96%),url("${url}")`; });
    $('.shade_', sheet).classList.toggle('no', now.kind == 'none');
    const left = wall ? ((wall.light ?? .5) * (1 - now.dark / 100)) ** 2.2 : 0;
    $('#read').textContent = wall && 1.05 / (left + .05) < 5 || now.kind == 'app' && now.dark < 50 ? 'Text may be hard to read' : '';
    $$('[role=radio]', sheet).forEach(one => one.setAttribute('aria-checked', one.dataset.act == 'bg' + now.kind && (now.kind != 'pic' || one.dataset.pic == now.pic)));
  }
  const put = ground => { looked.ground = ground; look(); wake(); about.keepGround(looked); };
  const putWall = wall => put({kind: 'pic', pic: wall.id, dark: walls.darkness(walls.ready(wall).light)});
  async function upload(file) {
    if (!file) return;
    try { putWall(await walls.take(file)); tiles(); look(); $('.tiles', sheet).scrollTop = 1e4; } catch (problem) { tell(problem.message); }
  }

  // The settings: one place, for all terminals
  const TABS = ['Look', 'Behaviour'];
  let tabNow = 0, sizing = false;
  function settings() {
    open('sets', `<header><div><h2>Terminal settings</h2><p>For all terminals</p></div>${shut}</header><div class="tabs" role="tablist">${TABS.map((name, i) => `<button role="tab" id="tab${i}" data-act="tab" data-i="${i}" aria-controls="setpage">${name}</button>`).join('')}<i></i></div><section id="setpage" role="tabpanel"></section><footer><button class="b" data-act="usual">Back to the usual settings</button><button class="b main" data-act="done">Done</button></footer>`);
    page_of();
  }
  const cards = (name, k, all) => `<div class="group"><h3 id="g-${k}">${name}</h3><div class="cards" role="radiogroup" aria-labelledby="g-${k}">${all.map(([v, words, inside]) => `<button role="radio" data-act="setto" data-k="${k}" data-v="${esc(v)}">${inside}<small>${words}</small></button>`).join('')}</div></div>`;
  const yes = (name, k, words) => `<label class="yes"><span><b>${name}</b><small>${words}</small></span><input class="s" type="checkbox" role="switch" data-k="${k}"></label>`;
  const SETS = [
    () => `<pre class="sample"><span>PS C:\\projects\\shop&gt; <b>git</b> status\nOn branch main, all saved\n&gt; <i class="cur"></i></span></pre><div class="group wide_"><h3>Text size</h3><div class="sizes"><span>A</span><input id="size" type="range" min="10" max="26" step="1" aria-label="Text size"><span>A</span><output></output></div></div>
      ${cards('Font', 'font', [['Cascadia Mono', 'Cascadia'], ['Consolas', 'Consolas'], ['Courier New', 'Courier']].map(([v, words]) => [v, words, `<em style="font-family:${v}">Ag</em>`]))}
      ${cards('Space between lines', 'gap', [[1, 'As in Windows'], [1.25, 'Wider'], [1.5, 'Widest']].map(([v, words]) => [v, words, `<em class="gap" style="gap:${Math.round((v - .78) * 18)}px"><i></i><i></i><i></i></em>`]))}
      ${cards('Cursor', 'cursor', [['block', 'Block'], ['bar', 'Line'], ['underline', 'Underline']].map(([v, words]) => [v, words, `<em>a<i class="cur ${v}"></i></em>`]))}${yes('Blinking cursor', 'blink', 'Off is calmer for the eyes')}`,
    () => cards('Program', 'shell', about.programs().map(([shell, name]) => [shell, esc(name), shellMark(shell)]))
      + cards('Folder', 'where', [['ask', 'Ask me each time', '<svg viewBox="0 0 40 28"><path d="M3 24V5h11l3 4h20v15z"/><path d="M20 13.2a2.4 2.4 0 1 1 2.6 2.4v1.6M22.6 20h.01"/></svg>'], ['same', 'Same as the open one', '<svg viewBox="0 0 40 28"><path d="M9 21h22V7H19l-3-3H9z"/><path d="M5 9v16h21" opacity=".55"/></svg>']])
      + '<p class="hint">This counts for terminals you open from now on. Those that are open stay as they are.</p>'
      + `<div class="group"><h3>While you work</h3>${yes('Copy what I select', 'copy', 'You do not need Ctrl+C then')}${yes('Ask before ending a terminal', 'warn', 'Only while Claude is still working in it')}${yes('Let the ring rest while I type', 'rest', 'Less movement, and it saves battery')}</div>`,
  ];
  function page_of() {
    $$('[role=tab]', sheet).forEach((one, i) => { one.ariaSelected = String(i == tabNow); one.tabIndex = i == tabNow ? 0 : -1; });
    const at = $(`#tab${tabNow}`), line = $('.tabs i', sheet), place = $('#setpage'), before = place.innerHTML && place.offsetHeight;
    line.style.left = `${at.offsetLeft}px`; line.style.width = `${at.offsetWidth}px`;
    place.setAttribute('aria-labelledby', at.id); place.className = `p${tabNow}`; place.innerHTML = SETS[tabNow](); place.scrollTop = 0;
    if (before && before != place.offsetHeight && !calm()) place.animate([{height: `${before}px`}, {height: `${place.offsetHeight}px`}], {duration: 420, easing: EASE});
    const size = $('#size');
    if (size) { size.oninput = () => { sizing = true; P.terminal_size = +size.value; about.restyle(); }; size.onchange = () => { sizing = false; about.set('size', +size.value); }; }
    sync();
  }
  /** Shows how everything is set now. */
  function sync() {
    if (sheet.className != 'sets' || !sheet.open) return;
    $$('[role=radio]', sheet).forEach(one => one.setAttribute('aria-checked', String(P[`terminal_${one.dataset.k}`]) == one.dataset.v));
    $$('.s', sheet).forEach(one => { one.checked = P[`terminal_${one.dataset.k}`]; });
    const sample = $('.sample', sheet), size = $('#size');
    sheet.dataset.blink = P.terminal_blink;
    if (!sample) return;
    const now = Math.round(P.terminal_size);
    size.value = now; size.style.setProperty('--at', `${(now - 10) / 16 * 100}%`); $('output', sheet).textContent = now;
    Object.assign(sample.firstChild.style, {fontFamily: about.fonts(), fontSize: `${P.terminal_size}px`, lineHeight: P.terminal_gap * 1.17}); $('.cur', sample).className = `cur ${P.terminal_cursor}`;
  }
  sheet.addEventListener('change', e => { if (e.target.dataset.k) about.set(e.target.dataset.k, e.target.checked); });
  sheet.addEventListener('keydown', e => {
    e.stopPropagation();   // the page changes with the arrow keys
    const way = {ArrowLeft: -1, ArrowRight: 1}[e.key], one = way && e.target.closest('[role=tab],[role=radio]');
    if (!one) return;
    e.preventDefault();
    if (one.role == 'tab') { tabNow = (tabNow + way + TABS.length) % TABS.length; page_of(); $(`#tab${tabNow}`).focus(); }
    else { const all = $$('[role=radio]', one.closest('[role=radiogroup]')), next = all[(all.indexOf(one) + way + all.length) % all.length]; next.click(); next.focus(); }
  });

  // Where a new terminal opens
  const chooser = $('#chooser');
  let recent = [], at = 0;
  async function choose() {
    about.noMenus(); chooser.hidden = false; at = 0;
    chooser.innerHTML = '<div class="card" role="dialog" aria-modal="true" aria-label="New terminal"><h3>Where should it open?</h3><input id="where" type="text" placeholder="Search your projects, or type a folder" aria-label="Folder" autocomplete="off" spellcheck="false"><div id="folders"></div><div class="foot"><button class="b" data-act="browse">Choose another folder</button><button class="b" data-act="nochoice">Cancel</button></div></div>';
    const box = $('#where');
    box.oninput = () => { at = 0; folders(); };
    box.focus(); folders();
    recent = list(await ask('terminal_folders'));
    if (!chooser.hidden) folders();
  }
  function folders() {
    const typed = $('#where').value.trim(), all = recent.filter(([name, folder]) => (name + folder).toLowerCase().includes(typed.toLowerCase())).slice(0, 5);
    if (!all.length && /^[a-z]:[\\/]/i.test(typed)) all.push([typed.replace(/[\\/]+$/, '').split(/[\\/]/).pop() || typed, typed, 'Open this folder']);
    at = Math.max(0, Math.min(at, all.length - 1));
    $('#folders').innerHTML = all.map(([name, folder, when], i) => `<button data-act="opento" data-dir="${esc(folder)}" class="${i == at ? 'at' : ''}"><b>${esc(name)}</b><small>${esc(folder)}</small><time>${esc(when)}</time></button>`).join('') || `<p class="hint">${typed ? 'Nothing like that among your projects. Type a whole folder, such as C:\\projects\\shop.' : 'Your projects appear here once you have used them with Claude Code. Type a folder, or choose one.'}</p>`;
  }
  const noChoice = () => { chooser.hidden = true; about.type(); };
  chooser.addEventListener('keydown', e => {
    e.stopPropagation();
    const way = {ArrowUp: -1, ArrowDown: 1}[e.key];
    if (e.key == 'Escape') noChoice();
    else if (e.target.id == 'where' && way) { e.preventDefault(); at += way; folders(); }
    else if (e.target.id == 'where' && e.key == 'Enter' && !e.isComposing) { e.preventDefault(); $('#folders').children[at]?.click(); }
    else if (e.key == 'Tab') { const all = $$('input,button', chooser), end = all.at(e.shiftKey ? 0 : -1); if (document.activeElement == end) { e.preventDefault(); all.at(e.shiftKey ? -1 : 0).focus(); } }
  });
  chooser.addEventListener('pointerdown', e => { if (e.target == chooser) noChoice(); });

  const acts = {
    bg: wallpaper, set: settings, done: () => sheet.close(), nochoice: noChoice, opento: b => about.openTo(b.dataset.dir),
    browse: async () => { const folder = await ask('terminal_browse'); if (typeof folder == 'string' && /^[a-z]:/i.test(folder)) about.openTo(folder); },
    bgapp: () => put({...RING}), bgnone: () => put({kind: 'none'}), bgpic: b => { const wall = walls.find(b.dataset.pic); if (wall) putWall(wall); },
    bggone: async b => { const wall = walls.find(b.dataset.pic); if (!wall) return; await walls.forget(wall); about.noWall(wall.id, RING); tiles(); look(); },
    bgadd: () => { const file = $('#picture'); file.value = ''; file.onchange = () => upload(file.files[0]); file.click(); },
    bgall: async () => { const answer = await ask('terminal_ground', '', looked.ground); if (answer?.problem) return tell(answer.problem); about.allLike(looked.ground); look(); tell('All terminals look like this now, new ones too'); },
    tab: b => { tabNow = +b.dataset.i; page_of(); }, setto: b => about.set(b.dataset.k, b.dataset.k == 'gap' ? +b.dataset.v : b.dataset.v),
    usual: async () => { await ask('terminal_usual'); tell('Everything is as it was at the start. Your terminals and pictures are kept'); },
  };
  return {acts, choose, sync, look, upload, get open() { return sheet.open || !chooser.hidden; }, get sizing() { return sizing; }, get walls() { return sheet.open && sheet.className == 'walls'; }, noChoice};
}
