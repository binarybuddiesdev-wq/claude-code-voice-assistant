// The Terminal page. What a terminal writes and which ones there are comes from the program, see logic/terminals.py. Here it is drawn, and your keys go there.
// This page can type into a terminal, so nothing foreign may become a part of it: names, titles and lines of files go through esc() or textContent only.
const terms = (() => {
  const IC = {plus: '<path d="M10 4v12M4 10h12"/>', split: '<rect x="2.5" y="3.5" width="15" height="13" rx="2.5"/><path d="M10 3.5v13"/>', close: '<path d="m5 5 10 10M15 5 5 15"/>', full: '<path d="M7.5 3H3v4.5M12.5 3H17v4.5M7.5 17H3v-4.5M12.5 17H17v-4.5"/>', small: '<path d="M3 7.5h4.5V3M17 7.5h-4.5V3M3 12.5h4.5V17M17 12.5h-4.5V17"/>', up: '<path d="m5 12 5-5 5 5"/>', down: '<path d="m5 8 5 5 5-5"/>'};
  const ic = (act, name, picture = act) => `<button class="ic" data-act="${act}" aria-label="${name}" title="${name}"><svg viewBox="0 0 20 20">${IC[picture]}</svg></button>`;
  const SCROLL = 5000, LONG_WAIT = 15, MOST_LINES = 12, body = document.body;
  const here = () => tab == 'terminal', fill = (el, text) => { if (el.was != text) { el.was = text; el.innerHTML = text; return true; } };
  const pause = ms => new Promise(done => setTimeout(done, ms)), files = n => `${n} ${n == 1 ? 'file' : 'files'}`;

  let all = [], panes = [], focus = 0, aimed = '', loaded = false, usual = {kind: 'app', dark: 66}, told = '', felt = '', styled = '', programs = [], begun = false;
  const now = () => panes[focus]?.t, screenIn = t => panes.find(p => p.screen && p.t == t);
  const tell = words => { const toast = $('#toast'); (sheets.walls || $('#sheet').open ? $('#sheet') : body).append(toast); void toast.offsetWidth; say(words); };
  const good = answer => { if (typeof answer == 'string' || answer?.problem) { tell(answer.problem ?? answer); return null; } return answer ?? {}; };

  // What there is
  function merge(list) {
    const before = new Map(all.map(t => [t.id, t]));
    all = list.map(news => {
      const t = before.get(news.id) ?? {changes: [], why: '', stale: true}, mine = performance.now() - (t.mine ?? -1e4) < 2000, {ground, name} = t;
      if (t.busy && !news.busy) t.stale = true;
      return Object.assign(t, news, mine ? {ground, name} : {});   // what you change at this moment is newer than the news
    });
    for (const p of panes.filter(p => p.kind != 'web' && !all.includes(p.t))) {
      const free = t => all.includes(t) && !panes.some(q => q.t == t), next = p.t.near?.find(free) ?? all.find(free);   // the tab beside it comes first
      if (p.kind == 'diff' || !next || panes.some(q => q != p && q.screen)) drop(p); else put(p, next);
    }
    for (const p of panes) if (p.screen) wakeUp(p);
    if (panes.length && !panes.some(p => p.screen)) panes.slice().forEach(drop);
    if (!panes.length && all.length && here()) addPane(all[0]);
    for (const t of all) if (t.asks && t.small && !screenIn(t)) glance(t).then(around.show);
  }
  /** Reads what is on the screen of a terminal that you do not look at. */
  async function glance(t) {
    const s = t.screen ??= makeScreen(t);
    if (s.running) { if (!s.on) s.on = s.brief = true; return pause(60); }   // it is being read already
    s.on = s.brief = true;
    await follow(t, s);
  }
  setInterval(() => { if (!document.hidden) for (const t of all) if (t.asks && t.small && !screenIn(t) && !question(t)) glance(t).then(around.show); }, 1500);   // the question is drawn a moment after its mark
  async function load() {
    const [answer, icons] = await Promise.all([ask('terminals').then(good), loaded ? null : ask('terminal_icons')]);
    if (!answer?.list) return;
    if (icons && !icons.problem) shellMark.real = icons;
    walls.known(answer.walls); usual = answer.usual; programs = list(answer.shells); loaded = true;
    if (!panes.length && here()) { const last = answer.list.find(t => t.id == answer.last); if (last) { merge(answer.list); if (panes[0]) put(panes[0], all.find(t => t.id == last.id)); } }
    merge(answer.list); settle();
  }

  // A screen: one for each terminal you have looked at. It keeps what it knows while another one is shown, and goes on from there.
  const looks = () => ({fontSize: P.terminal_size, lineHeight: P.terminal_gap, fontFamily: fonts(), cursorStyle: P.terminal_cursor, cursorBlink: P.terminal_blink});
  const fonts = () => `'${P.terminal_font}',Indian,Consolas,'Nirmala UI',monospace`;
  const REPORT = /^\x1b(\[[?>=]?[\d;]*[cnRuy]|\]|P)/;   // what a terminal says about itself when a program asks: not again for old questions
  const NEW_LINE = '\x1b[13;28;13;1;16;1_\x1b[13;28;13;0;16;1_';   // Shift and Enter, as Windows writes keys down: a new line in PowerShell without running it
  // The sixteen colours of Windows Terminal. Only its dark blue and dark violet are the bright ones here: they could not be read before the ring.
  const WINDOWS = {black: '#0c0c0c', red: '#c50f1f', green: '#13a10e', yellow: '#c19c00', blue: '#3b78ff', magenta: '#b4009e', cyan: '#3a96dd', white: '#cccccc', brightBlack: '#767676', brightRed: '#e74856', brightGreen: '#16c60c', brightYellow: '#f9f1a5', brightBlue: '#3b78ff', brightMagenta: '#b4009e', brightCyan: '#61d6d6', brightWhite: '#f2f2f2'};
  function makeScreen(t) {
    const T = new Terminal({...looks(), allowTransparency: true, allowProposedApi: true, reflowCursorLine: true, scrollback: SCROLL, theme: {background: '#00000000', foreground: '#ffffff', cursor: '#ffffff', selectionBackground: '#ffffff55', ...WINDOWS}, linkHandler: {activate: (_, address) => hidden(address)}});
    const s = {T, el: document.createElement('div'), fit: new FitAddon.FitAddon(), at: 0, on: false, running: false, caught: false, out: ''};
    s.el.className = 'term'; T.loadAddon(s.fit); letters.begin(T);
    T.onData(data => { if (s.caught || !REPORT.test(data)) type_(t, data); });
    T.onKey(resting);
    T.onResize(() => { if (s.caught) resized(t, s); });
    T.onScroll(() => rail(screenIn(t))); T.onRender(() => { rail(screenIn(t)); if (t.asks && t == now()) bar(); });
    T.onSelectionChange(() => { clearTimeout(s.selected); if (P.terminal_copy && T.hasSelection()) s.selected = setTimeout(() => { copy(T.getSelection()); tell('Copied'); }, 350); });
    T.attachCustomKeyEventHandler(e => { if (e.key != 'Enter' || !e.shiftKey || e.ctrlKey || e.altKey) return true; e.preventDefault(); if (e.type == 'keydown') type_(t, t.state == 'claude' ? '\x1b\r' : NEW_LINE); return false; });
    T.registerLinkProvider({provideLinks: (y, done) => done(links(t, T, y - 1))});
    s.el.addEventListener('paste', e => { e.preventDefault(); e.stopPropagation(); paste(t, e.clipboardData?.getData('text/plain') ?? ''); }, true);
    return s;
  }
  /** Drawn by the graphics card while you see it. Without one, or when it is taken away, xterm.js draws with the page: slower, and with gaps in pictures out of blocks when the lines stand further apart. */
  function onCard(s) {
    if (s.card || !s.T.element) return;
    const card = new WebglAddon.WebglAddon();
    try { card.onContextLoss(() => offCard(s)); s.T.loadAddon(card); s.card = card; clear(card); } catch { card.dispose(); }
    document.fonts.load(`16px Indian`, 'తె').then(() => s.card?.clearTextureAtlas());   // a word drawn before its font was there would stay as it is
  }
  /** xterm-webgl.js paints black behind grey letters, because it takes "no colour" for one that covers everything. Behind ours is the ring, so there it has to stay clear. Its newest version does it, too. */
  function clear(card) {
    const own = Object.getPrototypeOf(card._renderer?._rectangleRenderer?.value ?? {}), paint = own._updateRectangle;
    if (!paint || paint.clear) return;
    own._updateRectangle = function (to, at, ink, ground, ...rest) {
      paint.call(this, to, at, ink, ground, ...rest);
      if (!(ink & 0x4000000) && !(ground & 0x3000000)) to.attributes[at + 7] = 0;   // not turned round, and no colour of its own
    };
    own._updateRectangle.clear = true;
  }
  function offCard(s) { const {card} = s; s.card = null; card?.dispose(); }
  function open(p) {   // it can be measured only in its place
    const s = p.screen = p.t.screen ??= makeScreen(p.t);
    p.el.insertBefore(s.el, $('.rail', p.el));
    if (!s.T.element) { s.T.open(s.el); letters.opened(s.T); s.T.textarea.addEventListener('focus', () => { const i = panes.findIndex(q => q.screen == s); if (i >= 0 && i != focus) { focus = i; settle(); } }); }
    wakeUp(p);
  }
  function wakeUp(p) {   // reads on, or says that this terminal is closed
    const {t, screen: s} = p, closed = t.state == 'closed';
    $('.asleep', p.el).hidden = !closed; s.el.hidden = closed;
    if (closed) { s.on = s.caught = false; if (s.at) { s.at = 0; s.T.reset(); } if (here() && !t.tried) { t.tried = true; again(t); } }
    else { s.on = here(); s.brief = false; if (s.on) onCard(s); if (s.on && !s.running) follow(t, s); fitted(p); }
  }
  // The text of a long terminal takes about seven megabytes here. Its keeper has all of it, too, so what you have not looked at for long is let go, and read again when you come back.
  const WARM = 6, COOL = 600000, SAVED = 60000;   // so many stay as they are; thousandths of a second until one of the others goes; how often that is looked at
  function letGo() {
    const cold = all.filter(t => t.screen && !t.screen.on && !t.screen.running && !panes.some(p => p.t == t)).sort((a, b) => b.screen.left - a.screen.left);
    for (const t of cold.slice(Math.max(0, WARM - panes.length))) if (performance.now() - t.screen.left > COOL) { t.screen.T.dispose(); t.screen = null; }
  }
  setInterval(letGo, SAVED);
  const sleep = s => { s.on = false; s.left = performance.now(); offCard(s); };   // a browser has room for 16 pictures of the graphics card, and there can be 30 terminals
  async function follow(t, s) {
    s.running = true;
    while (s.on) {
      const news = await ask('terminal_read', t.id, s.at, s.caught ? LONG_WAIT : 0);
      if (!news?.pieces) { if (!s.on || !all.includes(t)) break; await pause(700); continue; }
      if (news.gone) s.T.reset();
      letters.count(s.T, news.whole);
      for (const [cols, rows, data] of news.pieces) {
        if (!s.caught && (cols != s.T.cols || rows != s.T.rows)) s.T.resize(cols, rows);   // old lines are drawn as wide as they were
        await new Promise(done => s.T.write(Uint8Array.from(atob(data), c => c.charCodeAt(0)), done));
      }
      s.at = news.at;
      if (news.pieces.length) t.stale = true;
      if (news.over || s.brief && !news.pieces.length) break;
      if (!news.pieces.length && !s.caught) { s.caught = true; const p = screenIn(t); if (p) { fitted(p); resized(t, s); } }
    }
    s.running = false;
    if (s.brief) s.on = s.brief = false;
  }
  function fitted(p) { if (here() && p.screen?.caught && p.el.offsetWidth && !p.screen.el.hidden) { p.screen.fit.fit(); rail(p); } }
  function resized(t, s) { clearTimeout(s.sized); s.sized = setTimeout(() => ask('terminal_size', t.id, s.T.cols, s.T.rows), 60); }   // not each step of a change
  function rail(p) {
    if (!p) return;
    const b = p.screen.T.buffer.active, rows = p.screen.T.rows, many = b.length > rows && !p.screen.el.hidden, bar_ = $('.rail', p.el);
    bar_.style.opacity = many ? 1 : 0; $('.latest', p.el).hidden = b.viewportY >= b.baseY || p.screen.el.hidden;
    if (many) { const high = Math.max(.08, rows / b.length); bar_.firstChild.style.cssText = `height:${high * 100}%;top:${b.viewportY / b.baseY * (1 - high) * 100 || 0}%`; }
  }

  // Your keys, one lot after the other: the bridge to the program could change their order
  async function type_(t, text) {
    const s = t.screen;
    s.out += text;
    if (s.sending) return;
    s.sending = true;
    while (s.out) { const part = s.out.slice(0, 200000); s.out = s.out.slice(part.length); if (!good(await ask('terminal_type', t.id, part))) s.out = ''; }
    s.sending = false;
  }
  let rested;
  function resting() { if (!P.terminal_rest || !engine) return; engine.hush(true); clearTimeout(rested); rested = setTimeout(() => { engine.hush(false); wake(); }, 900); }
  /** Nothing that you paste may run by itself, and no sign in it may act as a key. */
  function paste(t, text) {
    const s = t.screen, clean = text.replace(/\r\n?/g, '\n').replace(/[\x00-\x08\x0b-\x1f\x7f-\x9f]/g, ''), lines = clean.replace(/\n+$/, '').split('\n'), many = lines.length > 1;
    const marked = `\x1b[200~${clean.replace(/\n/g, '\r')}\x1b[201~`, says = s.T.modes.bracketedPasteMode;   // any text on the screen can say this, so it is believed only of those who are known to do it
    if (!clean) return tell('There is no text to paste');
    if (says && (t.state == 'claude' || t.shell == 'bash' && t.alone)) type_(t, marked);
    else if (t.state == 'claude') type_(t, lines.join('\x1b\r').replace(/\t/g, '    '));
    else if (['powershell', 'vs-powershell'].includes(t.shell) && t.alone || !many) type_(t, lines.join(NEW_LINE).replace(/\t/g, '    '));
    else if (t.pasted == clean) { t.pasted = ''; return type_(t, says ? marked : lines.join('\r')); }
    else { t.pasted = clean; setTimeout(() => { t.pasted = ''; }, 6000); return tell(`This would run ${lines.length} lines at once. Paste it again if you want that.`); }
    if (many) tell(`${lines.length} lines pasted. Nothing runs before you press Enter.`);
  }
  function copy(text) {   // without asking for the clipboard: only while you click or press a key
    const at = document.activeElement, field = document.createElement('textarea');
    field.value = text; field.style.cssText = 'position:fixed;opacity:0'; ($('#sheet').open ? $('#sheet') : body).append(field); field.select();
    document.execCommand('copy'); field.remove(); at?.focus({preventScroll: true});
  }

  // Lines as you see them: a long one stands on several rows
  function whole(T, y) {
    const b = T.buffer.active;
    let from = y, to = y;
    while (from > 0 && y - from < 40 && b.getLine(from)?.isWrapped) from--;
    while (to + 1 < b.length && to - from < 80 && b.getLine(to + 1).isWrapped) to++;
    return {from, to, text: Array.from({length: to - from + 1}, (_, i) => b.getLine(from + i)?.translateToString(from + i == to) ?? '').join('')};
  }
  function cells(T, from, to) {   // for each letter where it stands: some are two wide, some stand on one another
    const found = [], b = T.buffer.active;
    for (let y = from; y <= to; y++) for (let x = 0, line = b.getLine(y); line && x < T.cols; x++) { const cell = line.getCell(x); if (cell?.getWidth()) for (let i = Math.max(1, cell.getChars().length); i; i--) found.push([x, y]); }
    return found;
  }
  const LINK = /https?:\/\/[^\s"'<>`│]+[^\s"'<>`│.,;:!?)\]}]|[\w@.\\/-]+\.\w+/g;
  function links(t, T, y) {
    const {from, to, text} = whole(T, y), found = [...text.matchAll(LINK)].map(match => [match, match[0].startsWith('http') ? null : t.changes.find(({file}) => file == match[0].replaceAll('\\', '/').replace(/^\.\//, ''))]).filter(([match, change]) => change || match[0].startsWith('http'));
    if (!found.length) return undefined;
    const at = cells(T, from, to);
    return found.map(([match, change]) => {
      const [x1, y1] = at[match.index], [x2, y2] = at[match.index + match[0].length - 1];
      return {text: match[0], range: {start: {x: x1 + 1, y: y1 + 1}, end: {x: x2 + 1, y: y2 + 1}}, activate: () => change ? diff(t, change.file) : web.open(match[0])};
    });
  }
  let shownAddress = '';
  function hidden(address) {   // a program can write any word over an address: you see where it leads before it opens
    if (shownAddress == address) { shownAddress = ''; return void web.open(address); }
    shownAddress = address; setTimeout(() => { shownAddress = ''; }, 6000); tell(`It leads to ${address.slice(0, 160)} Click it again to open it.`);
  }

  // Panes: a terminal, or what changed in it
  function put(p, t) { if (p.t == t && p.screen) return; if (p.screen) { sleep(p.screen); p.screen.el.remove(); unfind(p, true); } p.t = t; open(p); }
  function addPane(t, at = panes.length) {
    const p = {kind: 'term', el: document.createElement('div')};
    p.el.className = 'glass';
    p.el.innerHTML = `<div class="wall"></div><div class="top"></div><div class="finder" hidden></div><div class="asleep" hidden><p>This terminal could not be opened again. Is its folder still there?</p><button class="b main" data-act="again">Open it again</button></div><div class="rail"><i></i></div><button class="b latest" data-act="latest" hidden>Back to the newest</button><div class="menu" hidden></div>`;
    $('#panes').insertBefore(p.el, panes[at]?.el ?? null); panes.splice(at, 0, p); put(p, t);
    p.see = new ResizeObserver(() => { fitted(p); wake(); }); p.see.observe(p.el); return p;
  }
  function drop(p) {
    p.see?.disconnect(); if (p.screen) { sleep(p.screen); p.screen.el.remove(); }
    p.el.remove(); panes.splice(panes.indexOf(p), 1); focus = Math.max(0, Math.min(focus, panes.length - 1));
    if (panes[focus] && !panes[focus].screen) focus = Math.max(0, panes.findIndex(q => q.screen));
  }
  function diff(t, file) {
    const old = panes.find(p => p.kind == 'diff');
    if (old?.t == t && !file) { drop(old); return settle(); }
    if (old) drop(old); else if (panes.length > 1) drop(panes.find(p => p.t != t) ?? panes[1]);
    if (!screenIn(t)) put(panes[0], t);
    focus = panes.findIndex(p => p.screen);
    const p = {kind: 'diff', t, el: document.createElement('div')};
    p.el.className = 'glass changes'; $('#panes').append(p.el); panes.push(p); settle();
    look(t).then(() => { const one = file && $$('details', p.el).find(each => each.dataset.file == file); if (one) { one.open = true; one.scrollIntoView({block: 'nearest'}); one.classList.add('seen'); } });
  }
  function split() {
    if (panes.filter(p => p.screen).length > 1) { drop(panes[1 - focus]); return settle(); }
    const changes = panes.find(p => !p.screen), next = all.find(t => t.asks && t != now()) ?? all.find(t => t != now());
    if (changes) drop(changes);
    if (!next) return choose(true);
    addPane(next); settle(); keyboard();
  }
  /** The browser takes the right side, or leaves it. Returns whether there is a terminal to stand beside. */
  function besideWeb(el) {
    const old = panes.find(p => p.kind == 'web');
    if (!el) { if (old) { drop(old); settle(); keyboard(); } return true; }
    if (old || !panes.length) return !!old;
    while (panes.length > 1) drop(panes.find((p, i) => i != focus));
    $('#panes').append(el); panes.push({kind: 'web', t: now(), el}); settle();
    return true;
  }
  const folded = new Set();   // files whose lines you do not want to see
  function heads() {
    panes.forEach((p, i) => {
      p.el.classList.toggle('on', i == focus && panes.length > 1);
      const {t} = p, n = t.changes.length, top = $('.top', p.el);
      if (p.kind == 'web') return void (p.t = now());
      if (p.kind == 'diff') return changed(p);
      if (around.held || around.naming && $('.name', top)) return;
      const at = $('.strip', top)?.scrollLeft ?? 0;
      around.used(t);
      if (!fill(top, `${around.strip(t)}<span class="tools">${n ? `<button class="pill" data-act="diff" title="What changed (Alt+C)">${files(n)} changed</button>` : ''}<button class="ic" data-act="web" aria-pressed="${web.beside}" aria-label="Browser beside it" title="Browser beside it (Alt+B)"><svg viewBox="0 0 20 20">${web.GLOBE}</svg></button>${panes.filter(q => q.screen).length > 1 ? ic('close', 'Close this side. The terminal goes on') : ic('split', 'Two side by side (Alt+S)')}</span>`)) return;
      $('.strip', top).scrollLeft = at;
      if (p.shown != t) { p.shown = t; $('.here', top)?.scrollIntoView({block: 'nearest', inline: 'nearest'}); }
    });
    nothing();
  }
  let recent = null;   // where you worked last, for a page without a terminal
  function nothing() {
    const place = $('#nothing');
    place.hidden = panes.length > 0 || !loaded;
    if (place.hidden) { recent = null; return; }
    if (!recent) { recent = []; ask('terminal_folders').then(found => { recent = list(found); nothing(); }); }
    fill(place, `<h2>Open a project</h2><div>${recent.slice(0, 6).map(([name, folder, when]) => `<button data-act="opento" data-dir="${esc(folder)}">${around.badge(name)}<span><b>${esc(name)}</b><small>${esc(folder)}</small></span><time>${esc(when)}</time></button>`).join('')}</div><button class="b" data-act="browse">Choose another folder</button>`);
  }
  function changed(p) {
    const {t, el} = p, n = t.changes.length, count = sign => t.changes.reduce((sum, file) => sum + file.lines.filter(line => line[0] == sign).length, 0), y = $('.files', el)?.scrollTop;
    const line = (file, [sign, number, text]) => `<button class="l ${sign == '+' ? 'plus' : sign == '-' ? 'minus' : ''}" data-act="about" data-line="${esc(file)} line ${+number}" title="Say something about this line"><i>${+number}</i><i>${esc(sign)}</i><span>${esc(text)}</span></button>`;
    const fresh = fill(el, `<div class="top"><b>What changed in ${esc(t.name)}</b><span class="tools">${ic('close', 'Close what changed')}</span></div><p class="sum">${n ? `${files(n)}, <i class="plus">${count('+')} added</i>, <i class="minus">${count('-')} removed</i>, since the last commit` : esc(t.why || 'Nothing yet. As soon as a file changes, you see it here.')}</p><div class="files">${t.changes.map(({file, new: added, lines, more}) => `<details open data-file="${esc(file)}"><summary>${esc(file)}${added ? '<small>New</small>' : ''}</summary><div class="code">${lines.map(one => line(file, one)).join('') || '<p class="hint">No lines to show.</p>'}${more ? '<p class="hint">There are more lines in this file.</p>' : ''}</div></details>`).join('')}</div>${n ? '<p class="sum">Click a line to tell Claude something about it.</p>' : ''}`);
    if (!fresh) return;
    $$('details', el).forEach(one => { one.open = !folded.has(one.dataset.file); one.ontoggle = () => folded[one.open ? 'delete' : 'add'](one.dataset.file); });
    $('.files', el).scrollTop = y ?? 0;
  }
  async function look(t) {   // what changed in the project since the last commit
    if (t.looking) return;
    t.looking = true; t.stale = false;
    const answer = await ask('terminal_changes', t.id);
    t.looking = false;
    if (answer?.files) { t.changes = answer.files; t.why = answer.why ?? ''; t.branch = ['main', 'master'].includes(answer.branch) ? '' : answer.branch ?? ''; heads(); around.show(); }
  }
  setInterval(() => { if (here() && !document.hidden) for (const t of new Set(panes.map(p => p.t))) if (t.stale && t.state != 'closed') look(t); }, 4000);

  // Around it: the line below, and the ring
  /** What stands above the title of a question, up to the line that Claude Code draws over it, and whether that is all of it. */
  /** The question begins below the line that Claude Code draws from edge to edge. Another line of that kind in between may belong to a file or a command: then nobody knows where it begins. */
  function above(rows, title, wide) {
    const edge = each => /^[╭─]─+[╮─]$/.test(each.trimEnd()) && each.trimEnd().length >= wide - 2, top = rows.slice(0, title).findLastIndex(edge), doubtful = rows.slice(top + 1, title).some(each => /[─━═]{5}/.test(each)), found = rows.slice(top + 1, title).map(each => each.replace(/^[\s│]+|[\s│]+$/g, '')).filter(Boolean);
    return {what: found.join('\n'), whole: top >= 0 && !doubtful && found.length > 0 && found.length <= MOST_LINES && !/\+\s?\d+ (more )?lines|ctrl\+\w to|…$/im.test(found.join('\n'))};
  }
  /** The question of Claude Code on the screen: {title, what, whole, yes, no}, the last two are the numbers of its answers, or null. */
  function question(t) {
    const T = t?.screen?.T, found = {};
    if (!T || t.state != 'claude') return null;
    const b = T.buffer.active, rows = Array.from({length: T.rows}, (_, i) => b.getLine(b.baseY + i)?.translateToString(true) ?? '');
    rows.forEach((row_, i) => {
      const [, number, words] = row_.match(/^[\s│]*(?:[❯>]\s*)?([1-9])\. (.+?)[\s│]*$/) ?? [];
      if (number == '1') Object.assign(found, {yes: /^Yes(, proceed)?$/i.test(words) ? number : '', no: '', ...titled(rows, rows.slice(0, i).findLastIndex(each => /[^\s│─╭╮]/.test(each)), T.cols)});
      else if (number && /^No\b/.test(words)) found.no = number;
    });
    return found.yes && found.no ? found : null;
  }
  const titled = (rows, at, wide) => ({title: rows[at]?.replace(/^[\s│]+|[\s│]+$/g, '') ?? '', ...above(rows, Math.max(0, at), wide)});
  const button = (does, words, main = '') => `<button class="b ${main}" data-act="${does}">${words}</button>`;
  function line() {   // [large, small, buttons]
    const t = now(), name = esc(t?.name), called = esc(P.wake_phrase);
    if (mood == 'listening') { const to = all.find(each => each.id == aimed); return ['Listening to you…', to ? `It goes into ${esc(to.name)}` : 'It goes into another window', button('send', 'Send now', 'main') + button('cancel', 'Cancel')]; }
    if (mood == 'speaking') return [esc(said || MOODS.speaking[1]()), 'Here’s your answer', button('hush', 'Stop')];
    const {asks} = web;
    if (asks) return [`Claude wants to open ${esc(asks.site)}`, `In ${esc(asks.name)}. You have not allowed this website yet`, button('weballow', 'Allow', 'main') + button('webalways', 'Always') + button('webno', 'No')];
    if (!t) return ['No terminal is open', 'Choose a project, or press New terminal', ''];
    if (t.asks) {
      const asked = question(t), voice = P.voice_answers && P.knows_answers && mood != 'off' ? ', or answer by voice after the two tones' : '';
      return asked ? [esc(asked.title.slice(0, 160)) || 'Claude asks you something', `Claude asks in ${name}. Click, or press ${asked.yes} or ${asked.no}${voice}`, button('yes', 'Yes', 'main') + button('no', 'No')] : ['Claude asks you something', `Answer it in ${name}${voice}`, ''];
    }
    if (around.named) return ['Your message is there', `It went into ${esc(around.by(around.named)?.name ?? 'another project')}, because you named it`, ''];
    if (t.state == 'closed') return ['This terminal is closed', 'It opens in the folder where you were last', ''];
    if (t.busy && web.uses(t)) return ['Claude is using the browser', `In ${name}. You can watch, or stop it`, button('webstop', 'Stop')];
    if (t.busy) return ['Claude is working', `In ${name}. You can close this window, it goes on`, button('stop', 'Stop')];
    if (mood == 'off') return ['I’m off', 'You can type here. Turn me on to talk', button('on', 'Turn on')];
    if (mood == 'paused') return ['I’m paused', 'The microphone is closed until you resume', button('resume', 'Resume')];
    if (t.state == 'shell') return ['Type any command', 'Voice works here as soon as Claude Code is running', ''];
    return [`Say “${called}”`, `What you say goes into ${name}`, ''];
  }
  function bar() { const [large, small, buttons] = line(); fill($('#bar'), `${mood == 'listening' ? `<div id="wave">${'<i></i>'.repeat(14)}</div>` : ''}<span>${large}<small>${small}</small></span>${buttons}`); }
  /** The state whose colours this page has: that of the assistant, or while it only waits that of the terminal you see. */
  const shines = () => mood != 'waiting' || !now() ? mood : now().asks || web.asks?.terminal == now().id ? 'asking' : now().busy ? 'thinking' : 'waiting';
  function wave() {
    const loud = $('#wave') && loudness();
    if (loud !== null) $$('#wave i').forEach((one, i) => { one.style.transform = `scaleY(${Math.min(1, .2 + (.25 + loud * 1.6) * (.45 + .55 * Math.abs(Math.sin(i * 1.9 + performance.now() / 170))))})`; });
  }
  /** Where the ring stands: large behind the terminals that show it, or else small in the sidebar. */
  function ring() {
    const shown = panes.filter(p => p.screen && p.t.ground.kind == 'app').map(p => p.el.getBoundingClientRect()), away = shown.length > 0;
    body.classList.toggle('away', away);
    if (away) {
      const left = Math.min(...shown.map(r => r.left)), right = Math.max(...shown.map(r => r.right)), top = Math.min(...shown.map(r => r.top)), bottom = Math.max(...shown.map(r => r.bottom));
      return [left + (right - left) * (shown.length > 1 ? .5 : .66), (top + bottom) / 2, Math.min((bottom - top) * .74, (right - left) * .62)];
    }
    const room = $('#room').getBoundingClientRect(), slim = around.slim();
    if (!room.width) return [158, innerHeight * .7, 40];
    return [room.x + room.width / 2, room.y + room.height / 2, Math.max(slim ? 30 : 40, Math.min(innerHeight * (slim ? .085 : .29), (room.height - 14) * .9))];
  }
  function paper() {   // what is behind each terminal
    for (const p of panes.filter(p => p.screen)) {
      const {kind, pic, dark} = p.t.ground, el = $('.wall', p.el), key = `${kind} ${pic} ${dark}`, one = kind == 'pic' && walls.find(pic);
      p.el.style.setProperty('--dim', `${dark ?? 0}%`);
      for (const [name, on] of [['plain', kind == 'none'], ['app', kind == 'app'], ['pic', kind == 'pic']]) p.el.classList.toggle(name, on);
      if (el.was == key) continue;
      el.was = key; if (!one) el.style.background = '';
      else walls.show(one).then(url => { if (url && el.was == key) el.style.background = `linear-gradient(rgb(0 0 0/${+dark}%),rgb(0 0 0/${+dark}%)),url("${url}") center/cover`; });
    }
  }
  /** Shows everything as it is now. */
  function settle() {
    if (!here()) return around.show();
    for (const {t} of panes) if (t.fresh && document.hasFocus()) { t.fresh = false; ask('terminal_seen', t.id); }
    const style = JSON.stringify(looks()), seen = `${now()?.id ?? ''} ${here()}`;
    if (style != styled && !sheets.sizing) { styled = style; restyle(); }
    $('#panes').classList.toggle('two', panes.length > 1); paper(); heads(); around.show(); bar(); sheets.sync(); web.sync();
    if (seen != told) { told = seen; ask('terminal_shown', now()?.id ?? '', true); }
    if (shines() != felt) { felt = shines(); colour(); }
    wake();
  }
  function restyle() { const style = looks(); for (const {screen} of all) if (screen) Object.assign(screen.T.options, style); panes.forEach(fitted); sheets.sync(); }
  function set(what, value) { P[`terminal_${what}`] = value; settle(); change(`terminal_${what}`, value); }

  // Doing something with them
  const keyboard = () => { if (here() && !sheets.open) panes[focus]?.screen?.T.focus(); };
  addEventListener('focus', () => settle());   // what was finished behind another window, you see now
  function pick(t) {
    const changes = panes.find(p => p.kind == 'diff'), i = panes.findIndex(p => p.screen && p.t == t);
    if (i >= 0) focus = i; else if (!panes.length) addPane(t); else put(panes[focus], t);
    if (changes && changes.t != t) { changes.t = t; t.stale = true; }
    settle(); keyboard();
  }
  let beside = false, opening = false;
  function choose(side_ = false) { beside = side_; sheets.choose(); }
  async function openTo(folder, shell = '') {
    if (opening) return;
    opening = true;
    const first = !all.length && !begun, answer = good(await ask('terminal_new', folder, '', shell));
    opening = false;
    if (!answer?.id) return;
    $('#chooser').hidden = true; merge(answer.list);
    const t = all.find(each => each.id == answer.id);
    if (!t) return;
    if (beside && panes.length == 1 && panes[0].t != t) { addPane(t); focus = 1; }
    pick(t); begun = true;
    if (first) tell('Your terminals go on when you close this window');
  }
  async function again(t) { const answer = good(await ask('terminal_again', t.id)); if (answer?.list) { merge(answer.list); settle(); keyboard(); } }
  async function end(t) {
    if (!t) return;
    if (P.terminal_warn && (t.busy || t.asks) && !t.sure) { t.sure = true; setTimeout(() => { t.sure = false; }, 4500); return tell(`Claude is still working in ${t.name}. Press × again to end it.`); }
    const tabs = around.tabsOf(t), i = tabs.indexOf(t), answer = good(await ask('terminal_end', t.id));
    t.near = [...tabs.slice(i + 1), ...tabs.slice(0, i).reverse()];
    if (answer?.list) { t.screen?.T.dispose(); merge(answer.list); settle(); keyboard(); }
  }
  async function endAll(t) {
    const tabs = around.tabsOf(t);
    if (tabs.length < 2) return end(t);
    if (!t.allSure) { t.allSure = true; setTimeout(() => { t.allSure = false; }, 4500); return tell(`This ends all ${tabs.length} terminals of ${t.name}. Press × again to do it.`); }
    for (const each of tabs) { each.sure = true; await end(each); }
  }
  const newTab = (t, shell = '') => { beside = false; return openTo(t.home, shell); };
  function visit(t) { if (!here()) go('terminal'); pick(t); }
  async function project(name) {   // where something was finished
    const found = good(await ask('terminal_project', name));
    if (!found) return;
    if (!here()) go('terminal');
    if (!loaded) await load();
    const t = all.find(each => each.id == found.id);
    if (t) pick(around.lastOf(t)); else if (found.folder) { beside = false; openTo(found.folder); }
  }
  function putBeside(t) { const second = panes.find((p, i) => i != focus); if (second) drop(second); if (panes.length) { addPane(t); focus = panes.length - 1; } settle(); if (!panes.length) pick(t); keyboard(); }
  function whole_() { const b = $('#whole'), on = body.classList.contains('full'); b.title = b.ariaLabel = on ? 'Leave full screen (F11)' : 'Full screen (F11)'; b.innerHTML = `<svg viewBox="0 0 20 20">${IC[on ? 'small' : 'full']}</svg>`; }
  function full(on = !body.classList.contains('full')) { body.classList.toggle('full', on); whole_(); ask('full_screen', on); settle(); keyboard(); }
  const bigger = by => set('size', by ? Math.max(10, Math.min(26, P.terminal_size + by)) : 14.5);
  async function answer(yes) {   // looked at again: the question may have gone since the button was drawn
    const t = now(), asked = question(t);
    if (!t.asks || !asked) return tell('Claude does not ask this any more.');
    if (good(await ask('terminal_answer', t.id, yes ? asked.yes : asked.no, false))) { t.asks = false; settle(); keyboard(); }
  }
  async function about(b) {
    const t = panes.find(p => p.el.contains(b)).t;
    if (t.state != 'claude') return tell('Start Claude Code in this terminal first, then you can tell it something about a line.');
    if (t.busy || t.asks) return tell('Claude is busy here. Try again when it is ready.');
    if (good(await ask('terminal_say', t.id, `In ${b.dataset.line}: `))) keyboard();
  }

  // Search
  function matches(p) {
    const {T} = p.screen, wanted = p.find.q.toLowerCase(), found = [];
    for (let y = 0; wanted && y < T.buffer.active.length;) {
      const {to, text} = whole(T, y), low = text.toLowerCase();
      let i = low.indexOf(wanted);
      if (i >= 0) for (const at = cells(T, y, to); i >= 0; i = low.indexOf(wanted, i + wanted.length)) if (at[i]) found.push(at.slice(i, i + wanted.length));
      y = to + 1;
    }
    return found;
  }
  function jump(p, by) {
    const {T} = p.screen, b = T.buffer.active, found = matches(p), f = p.find;
    p.marks?.forEach(mark => mark.dispose()); p.marks = [];
    f.i = found.length ? by == null ? found.length - 1 : (f.i + by + found.length) % found.length : 0;
    $('.finder span', p.el).textContent = !f.q ? '' : found.length ? `${f.i + 1} of ${found.length}` : 'Not found';
    if (!found.length) return;
    T.scrollToLine(Math.max(0, found[f.i][0][1] - Math.floor(T.rows / 2)));
    for (let i = Math.max(0, f.i - 150); i < Math.min(found.length, f.i + 150); i++) {
      for (const [y, on] of Map.groupBy(found[i], at => at[1])) {
        const marker = T.registerMarker(y - b.baseY - b.cursorY), mark = marker && T.registerDecoration({marker, x: on[0][0], width: on.at(-1)[0] - on[0][0] + 1, layer: 'top', backgroundColor: i == f.i ? '#ffe45c' : '#c6cedd', foregroundColor: '#000000'});
        if (marker) p.marks.push(marker);
        if (mark) p.marks.push(mark);
      }
    }
  }
  function search(p) {
    const place = $('.finder', p.el);
    if (!p.screen || p.screen.el.hidden) return;
    p.find ??= {q: '', i: 0}; place.hidden = false;
    place.innerHTML = `<input type="text" placeholder="Search in this terminal" aria-label="Search in this terminal" spellcheck="false"><span role="status"></span>${ic('prev', 'Earlier (Enter)', 'up')}${ic('next', 'Later (Shift+Enter)', 'down')}${ic('unfind', 'Close the search', 'close')}`;
    const field = $('input', place);
    field.value = p.find.q; field.focus(); field.select();
    field.oninput = () => { p.find = {q: field.value, i: 0}; jump(p); };
    field.onkeydown = e => { e.stopPropagation(); if (e.key == 'Enter') jump(p, e.shiftKey ? 1 : -1); if (e.key == 'Escape') unfind(p); };
    if (field.value) jump(p);
  }
  function unfind(p, silent = false) { p.marks?.forEach(mark => mark.dispose()); p.marks = []; p.find = null; $('.finder', p.el).hidden = true; if (!silent) { p.screen.T.scrollToBottom(); p.screen.T.focus(); } }

  // A right click: what one does with text and with this terminal
  const MENU = [['copysel', 'Copy', 'Ctrl+C'], ['paste', 'Paste', 'Ctrl+V'], ['copyall', 'Copy everything', ''], ['find', 'Search', 'Ctrl+F'], ['rename', 'Rename', 'F2'], ['diff', 'What changed', 'Alt+C'], ['set', 'Terminal settings', 'Ctrl+,']];
  const noMenus = () => $$('.menu').forEach(menu => { menu.hidden = true; });
  function menu(p, x, y) {
    const m = $('.menu', p.el);
    m.hidden = false; m.innerHTML = MENU.map(([act, name, key]) => `<button data-act="${act}">${name}<kbd>${key}</kbd></button>`).join('');
    m.style.left = `${Math.max(6, Math.min(x, p.el.clientWidth - m.offsetWidth - 6))}px`; m.style.top = `${Math.max(6, Math.min(y, p.el.clientHeight - m.offsetHeight - 6))}px`;
  }
  const textOf = T => { const b = T.buffer.active, rows = []; for (let y = 0; y < b.length;) { const {to, text} = whole(T, y); rows.push(text.trimEnd()); y = to + 1; } return rows.join('\n').trimEnd(); };

  const around = makeSidebar({
    here, now, tell, good, fill, ic, IC, question, programs: () => programs, settings: () => sheets.acts.set(), glance, merge, settle, pick, end, endAll, newTab, visit, beside: putBeside, diff: t => { if (now() != t) pick(t); diff(t); }, stop: t => type_(t, '\x1b'), keyboard: () => keyboard(), get all() { return all; }, get panes() { return panes; },
  });
  const sheets = makeSheets({
    IC, tell, now, noMenus, programs: () => programs, paper, fonts, restyle, set, openTo, type: keyboard,
    peek(rows) { const T = now()?.screen?.T, b = T?.buffer.active; return b ? Array.from({length: Math.min(rows, b.length)}, (_, i) => b.getLine(b.viewportY + i)?.translateToString(true) ?? '').join('\n') : ''; },
    keepGround(t) { t.mine = performance.now(); ask('terminal_ground', t.id, t.ground).then(good); },
    noWall(id, ground) { for (const t of all) if (t.ground.pic == id) t.ground = {...ground}; },
    allLike(ground) { usual = {...ground}; for (const t of all) { t.ground = {...ground}; t.mine = performance.now(); } },
  });
  const ACTS = {
    ...sheets.acts, ...around.acts, full: () => full(), split, find: (b, p) => search(p), close: (b, p) => { drop(p); settle(); keyboard(); }, diff: (b, p) => diff(p.t), latest: (b, p) => { p.screen.T.scrollToBottom(); keyboard(); }, about,
    more: () => P.terminal_where == 'same' && now() ? (beside = false, openTo(now().home)) : choose(), again: (b, p) => again(p.t), rename: (b, p) => around.rename(p.t), newtab: (b, p) => newTab(p.t), end: b => end(around.by(b.dataset.t)), endall: b => endAll(around.by(b.dataset.t)),
    pick(b, p, e) { const t = around.by(b.dataset.t); if (!t) return; if (e.detail != 2) return pick(t); if (b.closest('.leaf')) around.renameTab(t); else if (b.closest('.t')) around.rename(t); },
    prev: (b, p) => jump(p, -1), next: (b, p) => jump(p, 1), unfind: (b, p) => unfind(p), copyall: (b, p) => { copy(textOf(p.screen.T)); tell('Everything is copied'); },
    copysel: (b, p) => { if (p.screen.T.hasSelection()) { copy(p.screen.T.getSelection()); tell('Copied'); } else tell('Select some text first'); keyboard(); },
    paste: (b, p) => navigator.clipboard.readText().then(text => { paste(p.t, text); keyboard(); }, () => tell('Press Ctrl+V to paste')),
    yes: () => answer(true), no: () => answer(false), stop: () => { type_(now(), '\x1b'); keyboard(); }, send: () => ask('terminal_button', 'send'), cancel: () => ask('terminal_button', 'cancel'), hush: () => ask('hush'), resume: () => ask('pause'), on: () => turn(true),
    web: () => web.toggle(), weballow: () => web.reply(web.asks?.id, 'once'), webalways: () => web.reply(web.asks?.id, 'always'), webno: () => web.reply(web.asks?.id, 'no'), webstop: () => now() && web.stop(now().id),
  };
  document.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!e.target.closest('.menu')) noMenus();
    if (!b?.dataset.act || !b.closest(TERMINALS)) return;
    const p = panes.find(each => each.el.contains(b)) ?? panes[focus], i = panes.indexOf(p), act = b.dataset.act;
    if (['on', 'resume', 'hush'].includes(act) && justChanged()) return;
    if (b.closest('.menu')) noMenus();
    if (p?.screen && i != focus && act != 'close') { focus = i; settle(); }
    ACTS[act]?.(b, p, e);
  });

  // Keys of the page itself. Everything else goes into the terminal
  const alt = on => body.classList.toggle('alt', on);
  const WITH_ALT = {t: () => now() ? newTab(now()) : ACTS.more(), n: () => ACTS.more(), s: () => now() && split(), c: () => now() && diff(now()), b: () => web.toggle()};
  const WITH_CTRL = {',': () => ACTS.set(), f: () => search(panes[focus]), '+': () => bigger(1), '=': () => bigger(1), '-': () => bigger(-1), 0: () => bigger(0)};
  function mine(e) {   // what a key does here, or nothing
    const key = e.key.toLowerCase(), p = panes[focus];
    if (e.key == 'Escape' && $('.menu:not([hidden])')) return () => { noMenus(); keyboard(); };
    if (e.key == 'F11') return () => full();
    const nth = e.ctrlKey && e.shiftKey && !e.altKey && /^Digit([1-5])$/.exec(e.code)?.[1];   // where the key is, because Shift changes its sign
    if (nth && now() && programs[nth - 1]) return () => { around.menu.close(); if (!e.repeat) newTab(now(), programs[nth - 1][0]); };
    if (e.key == 'F2' && p) return () => around.rename(p.t);
    if (e.altKey && !e.ctrlKey) return WITH_ALT[key] ?? (/^[1-9]$/.test(key) && around.projects()[key - 1] && (() => pick(around.projects()[key - 1])));
    if (!e.ctrlKey || e.altKey || !p) return null;
    if (key == 'c' && !e.shiftKey && p.screen?.T.hasSelection()) return () => { copy(p.screen.T.getSelection()); p.screen.T.clearSelection(); tell('Copied'); };
    return WITH_CTRL[key];
  }
  addEventListener('keydown', e => {
    if (!here() || sheets.open || $('#jump').open) return;
    if (e.key == 'Alt') { alt(true); e.preventDefault(); return; }
    if (e.target.closest?.('.web') && !e.altKey && e.key != 'F11') return;   // the address box is no terminal, see browser.js
    const does = mine(e);
    if (does) { e.preventDefault(); e.stopPropagation(); if (!e.repeat || e.ctrlKey) does(); }
    else if (e.ctrlKey && !e.altKey && e.key.toLowerCase() == 'v') e.stopPropagation();   // the browser pastes, see `paste`
  }, true);
  addEventListener('keyup', e => { if (e.key == 'Alt') alt(false); }, true); addEventListener('blur', () => alt(false));
  document.addEventListener('contextmenu', e => {
    const row_ = e.target.closest('.t,.a,.leaf'), p = panes.find(each => each.screen && each.el.contains(e.target));
    around.menu.close();
    if (e.target.closest('#rowmenu,#terminals aside,.strip,.add_') && !e.target.closest('input')) e.preventDefault();
    if (p && here() && !around.naming && e.target.closest('.add_')) { noMenus(); focus = panes.indexOf(p); settle(); return around.menu.shells(p); }
    if (row_ && here() && !around.naming) { noMenus(); return around.menu.open(row_); }
    if (!p || e.target.closest('input,.menu,.top')) return;
    e.preventDefault(); noMenus(); focus = panes.indexOf(p); settle();
    const r = p.el.getBoundingClientRect(); menu(p, e.clientX - r.x, e.clientY - r.y);
  });
  // A file pulled onto a terminal is named there, as in every terminal; only on the window with the pictures does it become one
  addEventListener('dragover', e => e.preventDefault());
  addEventListener('drop', async e => {
    e.preventDefault();
    if (around.held) return void around.dropped(e);
    const dropped = [...e.dataTransfer?.files ?? []], p = panes.find(each => each.screen && each.el.contains(e.target));
    if (!dropped.length || !here()) return;
    if (sheets.walls) return void sheets.upload(dropped[0]);
    if (!p || !window.chrome?.webview?.postMessageWithAdditionalObjects) return;
    chrome.webview.postMessageWithAdditionalObjects('FilesDropped', dropped);   // where a file is, only the program may know
    pick(p.t); good(await ask('terminal_dropped', p.t.id));
  });
  $('#grip').addEventListener('pointerdown', e => {
    const grip = $('#grip'), r = $('#panes').getBoundingClientRect(), tall = innerWidth < 861;
    grip.setPointerCapture(e.pointerId);
    grip.onpointermove = move => { $('#panes').style.setProperty('--a', `${Math.max(25, Math.min(75, (tall ? (move.clientY - r.y) / r.height : (move.clientX - r.x) / r.width) * 100))}%`); wake(); };
    grip.onpointerup = () => { grip.onpointermove = null; keyboard(); };
  });

  whole_();
  return {
    project, visit, full, beside: besideWeb, get front() { return now(); }, projects: () => around.projects().map(t => ({t, name: t.name, hint: around.status(t)})), openTo, badge: around.badge, away: around.away,
    ring, wave, shines, settled: settle, load, acts: ACTS, paste, question,
    begin() { styled = ''; }, news(list_, to, went = '') { aimed = to; around.aim(to, went); if (loaded) { merge(list_); settle(); } },
    async shown() {
      if (!here()) { told = felt = ''; around.menu.close(); around.noCard(); if (body.classList.contains('full')) full(false); all.forEach(t => t.screen && sleep(t.screen)); return void ask('terminal_shown', '', false); }
      await load(); panes.forEach(p => p.screen && wakeUp(p)); settle(); keyboard();
    },
    get all() { return all; }, get panes() { return panes; }, get focus() { return focus; },
  };
})();
