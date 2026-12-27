// The browser: large on its own page, or beside a terminal. It is one and the same in both places. The websites are drawn by the program, over the empty place that is left for them here (see logic/browser.py).
// Titles, addresses and names of projects are foreign words. They go through esc() or `value` only, see terminal.js.
const web = (() => {
  const SIGNS = {find: '<circle cx="8.5" cy="8.5" r="5"/><path d="M12.3 12.3 17 17"/>', home: '<path d="M3 9.5 10 4l7 5.5M5 8.5V16h10V8.5"/>', lock: '<rect x="4.5" y="9" width="11" height="7.5" rx="1.8"/><path d="M7 9V6.500a3 3 0 0 1 6 0V9"/>', open: '<rect x="4.5" y="9" width="11" height="7.5" rx="1.8"/><path d="M7 9V6.500a3 3 0 0 1 5.6-1.5"/>'};
  const GLOBE = '<circle cx="10" cy="10" r="7.2"/><path d="M2.8 10h14.400M10 2.800c2.4 2.1 3.4 4.5 3.4 7.200s-1 5.1-3.4 7.200c-2.4-2.1-3.4-4.5-3.4-7.200s1-5.1 3.4-7.200z"/>';
  const PLUS = '<path d="M10 4v12M4 10h12"/>', SIDE = '<rect x="2.5" y="3.5" width="15" height="13" rx="2.5"/><path d="M10 3.500v13"/>', LARGE = '<path d="M7.5 3H3v4.500M12.5 3H17v4.500M7.5 17H3v-4.500M12.5 17H17v-4.5"/>', CLOSE = '<path d="m5 5 10 10M15 5 5 15"/>';
  const svg = inside => `<svg viewBox="0 0 20 20" aria-hidden="true">${inside}</svg>`, body = document.body;
  const E = document.createElement('div'), q = what => $(what, E), good = answer => { if (typeof answer == 'string' || answer?.problem) { say(answer.problem ?? answer); return null; } return answer ?? {}; };
  E.className = 'glass web';
  E.innerHTML = `<div class="top"></div><form class="nav_"><span></span><label>${svg('')}<input aria-label="Address" placeholder="Search or type an address" autocomplete="off" spellcheck="false" maxlength="1900"></label><span><button type="button" class="ic" data-web="more" aria-label="More" title="More" aria-expanded="false">${svg('<path d="M4.5 10h.01M10 10h.01M15.5 10h.01" stroke-width="2.6"/>')}</button></span></form><div class="ask__" role="status" hidden></div><div class="more__" hidden></div><div class="sites"><div class="hold_"></div><div class="start" hidden></div></div>`;
  let now = {tabs: [], here: '', using: [], asks: null, whole: false}, begun = false, beside = false, folded = false, roomy = false, wide = '', sent = '', of = '', fresh = '', using = [], starts = {running: [], last: []}, starting = false, askedAt = 0;
  const SETTLES = 700;   // thousandths of a second in which a click could still be meant for what stood there before
  const fill = (el, text) => { if (el.was != text) { el.was = text; el.innerHTML = text; } };
  const pane = () => terms.panes.find(p => p.kind == 'web'), narrow = () => innerWidth < 861, cur = () => now.tabs.find(t => t.id == now.here);
  const seen = () => tab == 'browser' || tab == 'terminal' && !!pane();
  const tool = (act, name, picture, more = '') => `<button type="button" class="ic" data-web="${act}" aria-label="${name}" title="${name}" ${more}>${svg(picture)}</button>`;

  // How it looks
  function head() {
    const works = by => now.using.some(({id}) => id == by);
    fill(q('.top'), `<div class="strip" role="tablist" aria-label="Pages">${now.tabs.map(t => `<div class="leaf ${t.id == now.here ? 'here' : ''} ${t.by && works(t.by) ? 'now_' : ''}"><button type="button" role="tab" aria-selected="${t.id == now.here}" data-tab_="${esc(t.id)}" title="${esc(t.title)}${t.by ? `&#10;Claude in ${esc(t.name)} opened it` : ''}">${t.by ? works(t.by) ? '<i class="sign busy"></i>' : '<i class="cc_">✻</i>' : t.site ? terms.badge(t.site) : svg(GLOBE)}<span>${esc(t.title)}</span></button><button type="button" class="end_" data-shut_="${esc(t.id)}" aria-label="Close ${esc(t.title)}" title="Close (Ctrl+W)">×</button></div>`).join('')}</div><div class="add_"><button type="button" class="plus_ one_" data-web="tab" aria-label="New page" title="New page (Ctrl+T)">${svg(PLUS)}</button></div><i class="gap_"></i><span class="tools">${tab == 'browser' ? tool('side', 'Put it beside the terminal', SIDE) : tool('large', 'Make it large', LARGE) + tool('hide', 'Close the browser side. Your pages stay', CLOSE)}</span>`);
    if (of != now.here) $('.here', q('.top'))?.scrollIntoView({block: 'nearest', inline: 'nearest'});
  }
  function address(t) {
    const field = q('.nav_ input'), key = t.id + t.address + t.words;
    fill(q('.nav_ > span'), tool('back', 'Back (Alt+Left)', '<path d="M16 10H4.500M9 5l-5 5 5 5"/>', t.back ? '' : 'disabled') + tool('on', 'Forward (Alt+Right)', '<path d="M4 10h11.500M11 5l5 5-5 5"/>', t.on ? '' : 'disabled') + tool('again', 'Reload (F5)', '<path d="M15.5 7A6.3 6.3 0 1 0 16.3 11M16 3.500V7.300h-3.8"/>', t.address ? '' : 'disabled'));
    if (of != t.id || document.activeElement != field && key != fresh) field.value = t.words;   // what you are typing stays
    of = t.id; fresh = key;
    fill(q('.nav_ label svg'), SIGNS[t.sign] ?? SIGNS.find); q('.nav_ label').title = t.sign == 'open' ? 'This page is not encrypted' : '';
    q('.nav_').classList.toggle('busy_', t.busy);
  }
  /** Above the page: what Claude asks, or that it is at work here. */
  function strip() {
    const box = q('.ask__'), {asks} = now, t = cur(), at = now.using.find(({id}) => id == t?.by) ?? now.using[0];
    const calm = at && tab == 'browser';
    box.hidden = !asks && !calm; box.classList.toggle('calm_', !asks);
    if (asks) fill(box, `<span><b>Claude wants to open ${esc(asks.site)}</b><small>In ${esc(asks.name)}. You have not allowed this website yet</small></span><button type="button" class="b main" data-web="once" data-q="${esc(asks.id)}">Allow</button><button type="button" class="b" data-web="always" data-q="${esc(asks.id)}" title="Also next time, in every project">Always</button><button type="button" class="b" data-web="no" data-q="${esc(asks.id)}">No</button>`);
    else if (calm) fill(box, `<span><b>Claude is using the browser</b><small>In ${esc(at.name)}</small></span><button type="button" class="b" data-web="stop" data-t_="${esc(at.id)}">Stop</button>`);
    E.classList.toggle('used', !!t?.by && now.using.some(({id}) => id == t.by));
  }
  const line = ([title, where]) => `<button type="button" data-go_="${esc(where)}">${terms.badge(title)}<span><b>${esc(title)}</b><small>${esc(where.replace(/^https?:\/\/(www\.)?/, '').replace(/\/$/, ''))}</small></span></button>`;
  function first(t) {   // a new page is ours, so it has the look of the app
    const box = q('.start'), empty = !t.address, broken = t.dead;
    box.hidden = !empty && !broken; q('.hold_').hidden = !box.hidden; E.classList.toggle('clear_', !box.hidden);
    if (broken) return fill(box, '<h2>This page stopped</h2><p>It can be loaded again.</p><button type="button" class="b main" data-web="again">Load it again</button>');
    if (!empty) return;
    const {running, last} = starts, typed = $('input', box)?.value ?? '', had = box.contains(document.activeElement);
    fill(box, `<h2>Where to?</h2><form data-go>${svg(SIGNS.find)}<input placeholder="Search or type an address" aria-label="Search or type an address" autocomplete="off" spellcheck="false" maxlength="1900"></form>${running.length ? `<h3>Running in your terminals</h3><div>${running.map(line).join('')}</div>` : ''}${last.length ? `<h3>Last pages</h3><div>${last.map(line).join('')}</div>` : ''}${P.browser_claude ? '' : `<aside><span><b>Let Claude use this browser?</b><small>It can try out your own pages while you watch. It asks before each other website, and never fills in passwords or payments.</small></span><button type="button" class="b" data-web="let">Allow it</button></aside>`}`);
    const field = $('input', box); if (field && typed && !field.value) field.value = typed; if (field && had && !box.contains(document.activeElement)) field.focus();
  }
  async function look() {   // what stands on a new page
    if (starting) return;
    starting = true;
    const found = await ask('browser_start');
    starting = false;
    if (found?.last) { starts = {running: list(found.running), last: list(found.last)}; paint(); }
  }
  function paint() {
    const t = cur();
    if (!t || !P) return place();
    head(); address(t); strip(); first(t); place();
  }

  // Where the website stands. It is no part of this page but lies above it, so whatever has to be seen there needs a hole in it
  const ABOVE = ['#rowmenu', '#asks', '#tip', '#toast.on', '.more__'];
  function place() {
    const t = cur(), covered = $('#sheet').open || $('#jump').open || !$('#chooser').hidden, r = seen() && t?.address && !t.dead && !covered && E.isConnected && q('.hold_').getBoundingClientRect(), scale = devicePixelRatio;
    const box = r && r.width > 40 && r.height > 40 ? [r.x, r.y, r.width, r.height].map(one => Math.round(one * scale)) : null;
    const holes = !box ? [] : ABOVE.flatMap(each => $$(each)).filter(each => !each.hidden).map(each => each.getBoundingClientRect()).filter(h => h.width && h.right > r.x && h.x < r.right && h.bottom > r.y && h.y < r.bottom).map(h => [h.x, h.y, h.width, h.height].map(one => Math.round(one * scale)));
    const next = JSON.stringify([box, holes, Math.round((E.classList.contains('used') ? 15 : 17) * scale), now.whole, now.here]);
    if (next == sent) return;
    sent = next;
    const [, , round] = JSON.parse(next);
    ask('browser_place', box, holes, round);
  }
  new ResizeObserver(place).observe(q('.hold_'));
  setInterval(() => { if (!document.hidden && (seen() || sent && !sent.startsWith('[null'))) place(); }, 80);   // it also moves with what moves on the page
  setInterval(() => { if (!document.hidden && seen() && !cur()?.address) look(); }, 4000);

  // Large, or beside the terminal
  /** The list of projects folds away by itself, so that a website has room, and comes back when it was open before. */
  function room(on) {
    if (on == roomy) return;
    roomy = on;
    const style = $('#panes').style, slim = body.classList.contains('slim');
    if (on) { wide = style.getPropertyValue('--a'); style.setProperty('--a', '43%'); folded = !slim && !narrow(); if (folded) terms.acts.fold(); }
    else { wide ? style.setProperty('--a', wide) : style.removeProperty('--a'); if (folded && slim) terms.acts.fold(); folded = false; }
  }
  function put(silent = false) {
    if (narrow()) return go('browser');   // no room for both
    if (tab != 'terminal') { beside = true; return go('terminal'); }
    if (!pane() && !terms.beside(E)) return silent ? undefined : say('Open a terminal first');
    beside = true; room(true); if (!now.tabs.length) load(); paint();
  }
  function hide() { beside = false; terms.beside(null); room(false); place(); }
  const toggle = () => tab == 'terminal' && pane() ? hide() : tab == 'browser' ? void (beside = true, go('terminal')) : put();
  async function load() { begun = true; const found = good(await ask('browser')); if (found?.tabs) { news(found); look(); type_(); } }
  const type_ = () => { if (tab == 'browser' && !cur()?.address) $('.start input', E)?.focus({preventScroll: true}); };
  /** Another page of the app was chosen. */
  function shown() {
    if (tab == 'browser') { if (pane()) terms.beside(null); room(false); $('#browse').append(E); if (!begun || !now.tabs.length) load(); else { look(); paint(); type_(); } }
    else if (tab == 'terminal' && beside && !narrow()) put(true);
    place(); calls();
  }
  /** The terminals were drawn anew: another one may have taken this side. */
  function sync() { if (tab == 'terminal' && roomy && !pane()) { beside = false; room(false); } else if (tab == 'terminal' && beside && !pane() && !narrow()) put(true); if (E.isConnected) paint(); }
  function calls() { const place_ = $('#nav [data-place=browser]'), waits = !!now.asks && !seen(); place_?.classList.toggle('calls', waits); if (place_) place_.title = waits ? 'Claude asks you something there' : ''; }
  function news(found) {
    if (found.asks?.id != now.asks?.id) askedAt = performance.now();
    const before = now, ids = found.using.map(({id}) => id);
    now = found;
    if (before.whole != now.whole) ask('full_screen', now.whole);
    const mine = ids.find(id => !using.includes(id) && id == terms.front?.id);
    using = ids;
    if ((mine || now.asks && now.asks.id != before.asks?.id && now.asks.terminal == terms.front?.id) && tab == 'terminal' && !pane() && !narrow()) put();   // Claude begins: you see what it does
    if (before.here != now.here && !cur()?.address) { look(); setTimeout(type_, 60); }
    calls(); paint(); terms.settled();
  }

  // What you do
  /** An address that you clicked in a terminal. */
  async function open(where) { if (good(await ask('browser_go', where, true))) put(); }
  async function visit(words) { if (words.trim() && good(await ask('browser_go', words)) && cur()?.address) ask('browser_does', 'focus'); }
  const reply = (id, answer) => performance.now() - askedAt < SETTLES && answer != 'no' ? undefined : ask('browser_reply', id, answer).then(good), stop = id => ask('browser_stop', id).then(good), step = way => ask('browser_step', way).then(good);
  const item = (act, name, more) => `<button type="button" data-web="${act}"><b>${name}</b><small>${more}</small></button>`;
  const turn_ = (what, name, more) => `<label><span><b>${name}</b><small>${more}</small></span><input class="s" type="checkbox" role="switch" data-turn="${what}" ${P[what] ? 'checked' : ''}></label>`;
  function menu(on = q('.more__').hidden) {
    const box = q('.more__');
    box.hidden = !on; q('[data-web=more]').ariaExpanded = String(on);
    if (on) box.innerHTML = item('find', 'Find on this page', 'Ctrl+F') + item('mine', 'Open in your own browser', 'For pages with your sign-ins') + item('loads', 'Downloads', 'What you saved from websites') + turn_('browser_keep', 'Keep me signed in', 'Also after the app is closed') + turn_('browser_claude', 'Claude may use it', 'It asks before each new website') + item('clear', 'Clear what websites saved', 'Signs you out everywhere here');
    place();
  }
  const does = what => () => ask('browser_does', what).then(good);
  const DO = {
    tab: () => ask('browser_tab', 'new').then(good), back: () => step(-1), on: () => step(1), again: () => step(0), side: () => { beside = !narrow(); go('terminal'); }, large: () => { beside = true; go('browser'); }, hide, more: () => menu(), find: does('find'), mine: does('mine'), loads: does('loads'),
    clear: async () => { if (good(await ask('browser_does', 'clear'))) say('Signed out everywhere here. Your own browser is not touched.'); }, let: () => allow(true), stop: b => stop(b.dataset.t_), once: b => reply(b.dataset.q, 'once'), always: b => reply(b.dataset.q, 'always'), no: b => reply(b.dataset.q, 'no'),
  };
  async function allow(on) {
    say(on ? 'One moment, I tell Claude Code…' : 'Claude may not use it any more');
    if (good(await ask('browser_claude', on)) && on) say('Claude can use it. Start Claude Code anew where it runs already.');
  }
  E.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!q('.more__').hidden && !e.target.closest('.more__ label,[data-web=more]')) menu(false);
    if (!b) return;
    const d = b.dataset;
    if (d.web) DO[d.web]?.(b); else if (d.tab_) ask('browser_tab', 'show', d.tab_).then(good); else if (d.shut_) ask('browser_tab', 'shut', d.shut_).then(good).then(emptied); else if (d.go_) visit(d.go_);
  });
  const emptied = () => { if (now.tabs.length < 2) setTimeout(() => { if (!now.tabs.length) { if (tab == 'terminal') hide(); load(); } }, 120); };   // the last page was closed
  E.addEventListener('change', e => { const what = e.target.dataset.turn, on = e.target.checked; if (!what) return; P[what] = on; if (what == 'browser_claude') allow(on); else change(what, on); });
  E.addEventListener('submit', e => { e.preventDefault(); e.stopPropagation(); const field = $('input', e.target), words = field.value; field.blur(); visit(words); });
  E.addEventListener('focusin', e => { if (e.target.matches('.nav_ input')) setTimeout(() => e.target.select()); });
  E.addEventListener('auxclick', e => { const leaf = e.button == 1 && e.target.closest('.leaf'); e.stopPropagation(); if (leaf) { e.preventDefault(); $('[data-shut_]', leaf).click(); } });
  addEventListener('blur', () => { if (!q('.more__').hidden) menu(false); });
  const near = by => { const i = now.tabs.findIndex(t => t.id == now.here), next = now.tabs[(i + by + now.tabs.length) % now.tabs.length]; if (next) ask('browser_tab', 'show', next.id); };
  const KEYS = {'ctrl+l': () => q('.nav_ input').focus(), 'ctrl+t': DO.tab, 'ctrl+w': () => now.here && ask('browser_tab', 'shut', now.here).then(emptied), 'ctrl+tab': () => near(1), 'ctrl+shift+tab': () => near(-1), 'ctrl+f': DO.find, 'f5': DO.again, 'alt+arrowleft': DO.back, 'alt+arrowright': DO.on, 'f11': () => terms.full()};
  /** Pressed while a website had the keyboard: the program hands on those of the app. */
  function key(name) { if (name == 'ctrl+k') jump.show(); else if (name == 'alt+b') toggle(); else KEYS[name]?.(); }
  addEventListener('keydown', e => {   // the same ones on this page. In a terminal they belong to its shell
    const name = [e.ctrlKey && 'ctrl', e.altKey && 'alt', e.shiftKey && 'shift', e.key.toLowerCase()].filter(Boolean).join('+');
    if ($('#jump').open || $('#sheet').open || !(tab == 'browser' || tab == 'terminal' && E.contains(e.target))) return;
    if (name == 'escape' && !q('.more__').hidden) return menu(false);
    const work = name == 'alt+b' && tab == 'browser' ? toggle : KEYS[name];
    if (work) { e.preventDefault(); e.stopPropagation(); if (!e.repeat) work(); }
  }, true);
  return {GLOBE, get covers() { return tab == 'browser' && !!cur()?.address && !cur().dead; }, news, key, shown, sync, open, toggle, put, reply, stop, paint, menu, get now() { return now; }, get asks() { return now.asks; }, uses: t => now.using.some(({id}) => id == t?.id), get beside() { return !!pane(); }};
})();
