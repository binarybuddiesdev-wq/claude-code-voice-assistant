// Around the terminals: the projects, the Claudes that run in them, the tabs of a project, and the lines on the first page. What there is comes from terminal.js as `about`.
// Names, tasks and questions are foreign words. They go through esc() or textContent only, see terminal.js.
function makeSidebar(about) {
  const {now, here, tell, good, fill, ic, IC, question} = about, body = document.body;
  const by = id => about.all.find(t => t.id == id), svg = inside => `<svg viewBox="0 0 20 20">${inside}</svg>`, DOWN = svg('<path d="m6 8 4 4 4-4"/>');
  const STATES = ['wants', 'done', 'busy', 'idle'], TITLES = {pin: 'Pinned', wants: 'Needs you', done: 'Done', busy: 'Working', idle: 'Idle'};
  const isAgent = t => t.state == 'claude', stateOf = t => t.asks ? 'wants' : t.busy ? 'busy' : t.fresh ? 'done' : 'idle', urgency = t => STATES.indexOf(stateOf(t));
  const slim = () => body.classList.contains('slim') && innerWidth > 860;

  // A project is all terminals that began in one folder
  const home = t => t.home.toLowerCase(), tabsOf = t => about.all.filter(each => home(each) == home(t)), last = new Map();
  const lastOf = t => { const one = last.get(home(t)); return about.all.includes(one) ? one : tabsOf(t)[0]; };   // the tab that you used last
  const projects = () => about.all.filter((t, i) => about.all.findIndex(each => home(each) == home(t)) == i).map(lastOf);
  const SHELLS = {powershell: 'PowerShell', cmd: 'Command Prompt', bash: 'Git Bash', 'vs-cmd': 'Dev Prompt', 'vs-powershell': 'Dev PowerShell'}, kind = t => t.tab || (isAgent(t) ? 'Claude' : SHELLS[t.shell] ?? 'Terminal');
  function label(t) {   // what stands on a tab
    const all = tabsOf(t), nth = all.filter(each => kind(each) == kind(t)).indexOf(t);
    return t.tab || (all.length < 2 ? t.name : `${kind(t)}${nth > 0 ? ` ${nth + 1}` : ''}`);
  }
  const worst = t => tabsOf(t).filter(isAgent).sort((a, b) => urgency(a) - urgency(b))[0];

  // The letter of a project has the same colour everywhere; the sign says what its Claude does
  const hue = name => [...name].reduce((sum, letter) => (sum * 29 + letter.codePointAt(0) * 83) % 360, 200), first = name => esc([...name][0]?.toUpperCase() ?? '');
  const badge = name => `<span class="ch_" style="--h:${hue(name)}">${first(name)}</span>`, badgeOf = (t, state) => `<span class="ch ${state}" style="--h:${hue(t.name)}">${first(t.name)}</span>`;
  const sign = state => `<i class="sign ${state}">${state == 'wants' ? '!' : ''}</i>`;
  function ago(since) {
    const minutes = Math.floor((Date.now() / 1000 - since) / 60);
    return !since ? '' : minutes < 1 ? 'now' : minutes < 60 ? `${minutes}m` : minutes < 1440 ? `${Math.floor(minutes / 60)}h` : `${Math.floor(minutes / 1440)}d`;
  }
  const status = t => t.asks ? 'Asks you something' : t.state == 'closed' ? 'Closed' : t.state == 'shell' ? 'Terminal' : t.busy ? 'Claude is working' : t.done ? `Finished ${/^\d/.test(t.done) ? `at ${t.done}` : t.done}` : 'Claude Code is ready';
  const gist = t => t.asks ? 'Asks you something' : !t.busy && t.result || t.task || '';   // what came out, or what it works on

  // The question of a Claude that you do not look at. It can be answered from afar only when it is a small one (rules/permission.py decides that) and all of it is shown here
  const offered = new Map(), SETTLES = 700;   // thousandths of a second in which a click could still be meant for what stood there before
  function offer(t) {
    const asked = t.asks && t.small && question(t), text = asked && asked.whole ? `${asked.what}\n${asked.title}` : '', old = offered.get(t.id);
    if (old?.text != text) offered.set(t.id, {text, at: performance.now()});
    return text ? asked : null;
  }
  /** Whether the end of the question beside this button can be seen. If not, it is brought there, and nothing is answered yet. */
  function seen(b, shown_) {
    const line = b?.closest('.a'), code = line ? line.nextElementSibling : $('#asks code'), box = line ? $('#herd') : code;
    if (!code || !box) return false;
    const hidden = line ? code.getBoundingClientRect().bottom - box.getBoundingClientRect().bottom + (box.classList.contains('cut') ? 44 : 0) : code.scrollHeight - code.scrollTop - code.clientHeight;
    if (hidden <= 4 || shown_?.seen) return true;
    box.scrollTop += hidden + 8; if (shown_) shown_.seen = true;   // the same question only once: its button may be out of sight now
    tell('Read the whole question first, then press again.');
    return false;
  }
  async function reply(b) {
    const t = by(b.dataset.t), yes = b.dataset.v == 'yes', shown_ = offered.get(t?.id);
    if (yes && !seen(b, shown_)) return;
    card.close();
    if (!t?.asks || !shown_?.text || performance.now() - shown_.at < SETTLES) return;
    await about.glance(t);
    const asked = t.asks && question(t);   // looked at again: another one may have come since
    if (!asked || !asked.whole || `${asked.what}\n${asked.title}` != shown_.text) return tell('The question has changed. Read it once more.');
    if (good(await ask('terminal_answer', t.id, yes ? asked.yes : asked.no, true))) { t.asks = false; tell(`${yes ? 'Yes' : 'No'}, in ${t.name}`); about.settle(); show(); }
  }
  const answers = (t, asked) => asked ? `<button class="b main" data-act="afar" data-v="yes" data-t="${esc(t.id)}">Yes</button><button class="b" data-act="afar" data-t="${esc(t.id)}">No</button>` : `<button class="b" data-act="visit" data-t="${esc(t.id)}">Open</button>`;
  const card = {   // below the row, when you point at it
    open(row) {
      const t = by($('[data-t]', row)?.dataset.t), box = $('#asks');
      if (!t?.asks || !$('#rowmenu').hidden) return;
      const asked = offer(t);
      this.t = t; $('#tip').hidden = true; box.hidden = false;
      this.fill();
      const r = row.getBoundingClientRect(), side_ = slim(), below = r.bottom + 4 + box.offsetHeight < innerHeight - 8;
      box.style.width = `${side_ ? 268 : r.width}px`; box.style.left = `${side_ ? r.right + 8 : r.x}px`;
      box.style.top = `${side_ ? Math.max(8, Math.min(r.y, innerHeight - box.offsetHeight - 10)) : below ? r.bottom + 4 : Math.max(8, r.y - box.offsetHeight - 4)}px`;
      return asked;
    },
    fill() { const {t} = this, asked = offer(t); fill($('#asks'), `<b>${esc(t.name)}: ${esc(asked ? asked.title : 'Claude asks you something')}</b>${asked ? `<code>${esc(asked.what)}</code>` : '<small>Read this one in the terminal first.</small>'}<span>${answers(t, asked)}</span>`); },
    close() { clearTimeout(this.soon); $('#asks').hidden = true; this.t = null; },
  };
  document.addEventListener('pointerover', e => {
    const row = e.target.closest?.('#crew .a.wants'), t = row && by($('[data-t]', row).dataset.t);
    clearTimeout(card.soon);
    if (row && card.t != t) card.soon = setTimeout(() => card.open(row), 350);
    else if (!row && !e.target.closest?.('#asks') && !$('#asks').hidden) card.soon = setTimeout(() => card.close(), 260);
  });

  // The sidebar
  let order = 'urgent', naming = false, aimed = '', named = '';
  const shut = new Set();   // sections that you folded
  function list_() {
    const front = now(), shown_ = about.panes.map(p => home(p.t));
    fill($('#list'), projects().map((t, i) => {
      const many = tabsOf(t).length, on = front && home(front) == home(t), claude = worst(t), branch = t.branch ?? '';
      return `<div class="t ${on ? 'on' : shown_.includes(home(t)) ? 'also' : ''}"><button data-act="pick" data-t="${esc(t.id)}" ${on ? 'aria-current="true"' : ''} aria-label="${esc(t.name)}" title="${slim() ? '' : `${esc(t.folder)}&#10;Double-click to rename`}">${badgeOf(t, claude ? stateOf(claude) : '')}<b>${esc(t.name)}</b>${branch ? `<small>${esc(branch)}</small>` : ''}${many > 1 ? `<span class="many_" title="${many} tabs">${many}</span>` : ''}</button>${i < 9 ? `<kbd>${i + 1}</kbd>` : ''}<button class="end" data-act="endall" data-t="${esc(t.id)}" aria-label="End ${esc(t.name)}" title="${many > 1 ? `End all ${many} terminals of this project` : 'End this terminal'}">×</button></div>`;
    }).join(''));
  }
  const groups = agents => {
    const rest = agents.filter(t => !t.pin), pinned = ['pin', agents.filter(t => t.pin)];
    if (order == 'urgent') return [pinned, ...STATES.map(state => [state, rest.filter(t => stateOf(t) == state).sort((a, b) => b.since - a.since)])];
    return [pinned, ...Map.groupBy(rest, t => `in ${home(t)}`)];
  };
  function agent(t) {
    const state = stateOf(t), on = t == now(), said_ = gist(t), hears = aimed ? t.id == aimed : on;
    return `<div class="a ${state} ${on ? 'on' : ''} ${t.id == named ? 'aimed' : ''}" data-id="a${esc(t.id)}"><button data-act="pick" data-t="${esc(t.id)}" ${on ? 'aria-current="true"' : ''} title="${esc(t.name)}: ${esc(t.task || 'nothing yet')}&#10;${esc(status(t))}">${badge(t.name)}<span class="who">${order == 'urgent' || t.pin ? `<b>${esc(t.name)}</b>${said_ ? `<em>${esc(said_)}</em>` : ''}` : `<b>${esc(said_ || 'Ready')}</b>`}</span></button>${hears ? '<i class="hears" title="What you say goes here"><i></i><i></i><i></i></i>' : ''}<time>${ago(t.since)}</time>${sign(state)}<button class="pin" data-act="pin" data-t="${esc(t.id)}" aria-pressed="${!!t.pin}" aria-label="${t.pin ? 'Unpin' : 'Pin'} ${esc(t.name)}" title="${t.pin ? 'Unpin' : 'Keep at the top'}">${svg('<path d="M7 3h6l-.8 5.2L15 11v1.5H5V11l2.8-2.8zM10 12.5V17"/>')}</button></div>`;
  }
  const small = t => `<div class="a ${stateOf(t)} ${t == now() ? 'on' : ''} ${t.id == named ? 'aimed' : ''}" data-id="a${esc(t.id)}"><button data-act="pick" data-t="${esc(t.id)}" ${t == now() ? 'aria-current="true"' : ''} aria-label="${esc(t.name)}: ${esc(status(t))}">${badgeOf(t, stateOf(t))}${sign(stateOf(t))}</button></div>`;
  function crew() {
    const agents = about.all.filter(isAgent), box = $('#crew'), sections = groups(agents).filter(([, all]) => all.length), before = new Map([...box.children].map(each => [each.dataset.id, each.offsetTop]));
    $('#order').textContent = order == 'urgent' ? 'Most urgent first' : 'By project'; $('#order').hidden = agents.length < 2;
    const fresh = fill(box, slim() ? sections.flatMap(([, all]) => all).map(small).join('') : sections.map(([key, all]) => {
      const open = !shut.has(key);
      return `<button class="sec ${TITLES[key] ? key : ''}" data-act="shut" data-v="${esc(key)}" data-id="s${esc(key)}" aria-expanded="${open}">${TITLES[key] ? `${TITLES[key]}<span>${all.length}</span>` : esc(all[0].name)}${DOWN}</button>${open ? all.map(agent).join('') : ''}`;
    }).join('') || '<p class="none">No Claude is running. Type claude in a terminal, and it shows up here.</p>');
    if (!fresh) return;
    if (menu.t && !about.all.includes(menu.t)) menu.close();
    $$('.sign.busy', box).forEach(each => each.getAnimations?.().forEach(turn_ => { turn_.startTime = 0; }));   // all of them turn together
    if (before.size && !calm()) for (const each of box.children) {   // what changed its place moves there
      const y = before.get(each.dataset.id);
      if (y === undefined) each.animate([{opacity: 0}, {opacity: 1}], {duration: 300});
      else if (y != each.offsetTop) each.animate([{transform: `translateY(${y - each.offsetTop}px)`}, {transform: 'none'}], {duration: 480, easing: EASE});
    }
  }
  function reach() {   // on the first page the list ends above the large words, whatever their size
    const box = $('#flock'), room = $('#head').getBoundingClientRect().top - box.getBoundingClientRect().top - 14;
    if (tab == 'home') box.style.maxHeight = `${Math.max(90, room / (box.currentCSSZoom || 1))}px`;
  }
  const watched = new ResizeObserver(() => { reach(); ends(); }); ['#list', '#crew', '#herd', '#head'].forEach(box => watched.observe($(box)));
  const ends = () => ['#list', '#crew', '#herd'].forEach(which_ => { const box = $(which_); box.classList.toggle('cut', box.scrollHeight - box.scrollTop - box.clientHeight > 4); });   // it fades where there is more
  for (const which_ of ['#list', '#crew', '#herd']) $(which_).addEventListener('scroll', ends, {passive: true});
  addEventListener('resize', () => { menu.close(); requestAnimationFrame(() => { reach(); ends(); }); });

  // The line between Terminals and Agents: pull it, use the arrow keys, or double-click to let the lists decide again
  const cut = {
    line: $('#cut'), from: null,
    high: which_ => $(which_).getBoundingClientRect().height,
    put(wanted) {   // returns whether it could go there
      const aside = this.line.parentElement, zoom = $('#list').currentCSSZoom || 1, room = parseFloat(getComputedStyle($('#room')).minHeight) || 0;
      const most = this.high('#list') + this.high('#agents') + this.high('#room') - 90 - room, now_ = Math.round(Math.max(68 * zoom, Math.min(most, wanted)));
      aside.style.setProperty('--cut', `${now_ / zoom}px`); aside.classList.add('split'); P.terminal_split = now_;
      return Math.abs(wanted - now_) < 1;
    },
    show() {
      if (this.from) return;
      const aside = this.line.parentElement, on = P.terminal_split > 0;
      aside.classList.toggle('split', on);
      if (on) aside.style.setProperty('--cut', `${P.terminal_split / ($('#list').currentCSSZoom || 1)}px`);
    },
    keep() { ends(); change('terminal_split', P.terminal_split); },
  };
  cut.line.addEventListener('pointerdown', e => { e.preventDefault(); cut.line.setPointerCapture(e.pointerId); cut.from = {y: e.clientY, high: cut.high('#list'), at: e.clientY - cut.line.getBoundingClientRect().top}; cut.line.classList.add('held'); });
  cut.line.addEventListener('pointermove', e => {
    if (!cut.from || !cut.from.moved && Math.abs(e.clientY - cut.from.y) < 2) return;
    cut.from.moved = true;
    const free = cut.put(cut.from.high + e.clientY - cut.from.y), r = cut.line.getBoundingClientRect(), hand = $('i', cut.line);
    hand.style.left = `${Math.max(0, Math.min(r.width, e.clientX - r.left))}px`; hand.style.top = `${cut.from.at}px`;
    cut.line.classList.toggle('atlimit', !free);   // at the end the sign of the mouse stays on the line, as the line does
    wake();
  });
  for (const over of ['pointerup', 'pointercancel', 'lostpointercapture']) cut.line.addEventListener(over, () => { const {from} = cut; cut.from = null; cut.line.classList.remove('held', 'atlimit'); if (from?.moved) cut.keep(); });
  cut.line.addEventListener('dblclick', () => { P.terminal_split = 0; cut.show(); cut.keep(); wake(); });
  cut.line.addEventListener('keydown', e => {
    const by_ = {ArrowUp: -34, ArrowDown: 34}[e.key];
    if (by_) { e.preventDefault(); e.stopPropagation(); cut.put(cut.high('#list') + by_); cut.keep(); wake(); }
  });

  // The first page: a line for each Claude, and what happened while you were away
  let left = '';
  function away() {
    const count = state => about.all.filter(t => isAgent(t) && stateOf(t) == state).length, [wants, done, busy_] = STATES.map(count);
    left = wants || done ? `While you were away: ${[[done, 'finished'], [wants, wants == 1 ? 'needs you' : 'need you'], [busy_, 'still working']].filter(([n]) => n).map(part => part.join(' ')).join(', ')}` : '';
    show();
  }
  function flock() {
    const agents = about.all.filter(isAgent).sort((a, b) => urgency(a) - urgency(b) || b.since - a.since);
    fill($('#away'), left ? `<p class="left">${left}${ic('okay', 'Okay', 'close')}</p>` : '');
    fill($('#herd'), agents.map(t => {
      const state = stateOf(t), asked = offer(t);
      return `<div class="a ${state}"><button data-act="visit" data-t="${esc(t.id)}" title="${esc(status(t))}">${badge(t.name)}<span class="who"><b>${esc(t.name)}</b><em>${esc(gist(t) || 'Ready')}</em></span></button>${t.asks ? answers(t, asked) : `<time>${ago(t.since)}</time>`}${sign(state)}</div>${asked ? `<code class="cmd">${esc(asked.what)}\n${esc(asked.title)}</code>` : ''}`;
    }).join(''));
    const waits = tab != 'terminal' && about.all.some(t => t.asks), place = $('#nav [data-place=terminal]');
    if (place) { place.classList.toggle('calls', waits); place.title = waits ? 'Claude waits for you there' : ''; }
  }
  /** Shows everything around the terminals as it is now. */
  function show() {
    flock();
    if (here() && !naming) { list_(); crew(); $('#agents').classList.toggle('hearing', mood == 'listening'); }
    reach(); cut.show();
    if (card.t) { if (card.t.asks && about.all.includes(card.t)) card.fill(); else card.close(); }
    ends();
  }
  setInterval(() => { if (!document.hidden && about.all.length) show(); }, 20000);   // the minutes

  // Tabs, as a browser has them
  const strip = t => `<div class="strip" role="tablist" aria-label="Terminals of ${esc(t.name)}">${tabsOf(t).map(each => `<div class="leaf ${each == t ? 'here' : ''}" draggable="true" data-id="${esc(each.id)}"><button role="tab" aria-selected="${each == t}" data-act="pick" data-t="${esc(each.id)}" title="${esc(label(each))}&#10;Double-click to rename">${isAgent(each) && stateOf(each) != 'idle' ? sign(stateOf(each)) : shellMark(each.shell)}<span>${esc(label(each))}</span></button><button class="end_" data-act="end" data-t="${esc(each.id)}" aria-label="End ${esc(label(each))}" title="End this terminal">×</button></div>`).join('')}</div><div class="add_"><button class="plus_" data-act="newtab" aria-label="New tab in this project" title="New tab (Alt+T)&#10;Right-click to choose the shell">${svg('<path d="M10 4v12M4 10h12"/>')}</button><button class="more_" data-act="shells" aria-haspopup="menu" aria-label="Choose the shell for a new tab" title="Choose the shell">${svg('<path d="m5.5 8 4.5 4.5L14.5 8"/>')}</button></div><i class="gap_"></i>`;
  function field(place, name, words, save) {   // a name that you write anew where it stands
    if (!place) return;
    const box = Object.assign(document.createElement('input'), {type: 'text', value: name, maxLength: 24, className: 'name', ariaLabel: words});
    naming = true; place.draggable = false; place.replaceChildren(box); box.focus(); box.select();
    const done = async ok => {
      if (!naming) return;
      naming = false; $('#list').was = ''; $$('.glass > .top').forEach(top => { top.was = ''; });
      if (ok && box.value.trim() != name) await save(box.value.trim());
      about.settle(); about.keyboard();
    };
    box.onblur = () => done(true); box.onkeydown = e => { e.stopPropagation(); if (e.key == 'Enter' && !e.isComposing) done(true); if (e.key == 'Escape') done(false); };
  }
  const saved = async (...what) => { const answer = good(await ask(...what)); if (answer?.list) about.merge(answer.list); };
  function rename(t) {
    if (slim()) fold();
    field($$('#list .t').find(row => $('[data-t]', row).dataset.t == lastOf(t).id), t.name, 'New name', name => name && saved('terminal_name', t.id, name));
  }
  const renameTab = t => field($$('.leaf').find(leaf => leaf.dataset.id == t.id), label(t), 'New name of this tab', name => saved('terminal_tab', t.id, name));
  let held = null;   // the tab that you pull
  function target(e) {
    const leaf = held && e.target.closest?.('.leaf'), t = leaf && by(leaf.dataset.id), r = leaf?.getBoundingClientRect();
    return t && t != held && home(t) == home(held) ? {leaf, t, after: e.clientX > r.x + r.width / 2} : null;
  }
  const unmark = () => $$('.before_,.after_').forEach(each => each.classList.remove('before_', 'after_'));
  document.addEventListener('dragstart', e => { const leaf = e.target.closest?.('.leaf'); held = leaf ? by(leaf.dataset.id) : null; if (held) { e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', ''); } });
  document.addEventListener('dragover', e => { unmark(); const to = target(e); if (to) to.leaf.classList.add(to.after ? 'after_' : 'before_'); });
  document.addEventListener('dragend', () => { held = null; unmark(); });
  async function dropped(e) { const to = target(e), t = held; unmark(); held = null; if (to) { await saved('terminal_move', t.id, to.t.id, to.after); about.settle(); } }
  document.addEventListener('auxclick', e => { const leaf = e.button == 1 && e.target.closest?.('.leaf'); if (leaf) { e.preventDefault(); about.end(by(leaf.dataset.id)); } });
  document.addEventListener('wheel', e => { const row = e.target.closest?.('.strip'); if (row) row.scrollLeft += e.deltaY || e.deltaX; }, {passive: true});

  // Folded away, the name stands beside the letter as soon as you point at it
  function point(e) {
    const at = slim() && here() && e.target.closest?.('#terminals aside [data-t]'), t = at && by(at.dataset.t), tip = $('#tip');
    tip.hidden = !t || !$('#rowmenu').hidden;
    if (tip.hidden) return;
    const row = at.closest('.a'), r = at.getBoundingClientRect();
    tip.innerHTML = `<b>${esc(t.name)}</b>${row && t.task ? `<span>${esc(t.task)}</span>` : ''}<small>${row ? esc([status(t), ago(t.since)].filter(Boolean).join(', ')) : esc(t.folder)}</small>`;
    tip.style.left = `${r.right + 12}px`; tip.style.top = `${Math.max(12, Math.min(innerHeight - tip.offsetHeight - 12, r.y + r.height / 2 - tip.offsetHeight / 2))}px`;
  }
  document.addEventListener('pointerover', point); document.addEventListener('focusin', e => { if (e.target.matches?.(':focus-visible')) point(e); });
  document.addEventListener('pointerdown', e => { $('#tip').hidden = true; menu.shut = !$('#rowmenu').hidden && $('#rowmenu').className == 'shells_' && !!e.target.closest?.('.more_'); if (!e.target.closest?.('#rowmenu')) menu.close(); }, true);
  addEventListener('blur', () => { $('#tip').hidden = true; menu.close(); });
  function fold() { const on = body.classList.toggle('slim'), b = $('#fold'); b.ariaExpanded = String(!on); b.title = b.ariaLabel = on ? 'Open the sidebar' : 'Fold the sidebar'; $('#tip').hidden = true; menu.close(); show(); wake(); }

  // A right click on a row or a tab. It opens below the row, so that the terminal stays free
  const menu = {
    t: null,
    open(row) {
      const t = by($('[data-t]', row)?.dataset.t), box = $('#rowmenu');
      if (!t) return;
      this.close(); card.close(); $('#tip').hidden = true;
      const leaf = row.classList.contains('leaf'), many = row.classList.contains('t') ? tabsOf(t).length : 1, front = t == now(), aside = slim() && !leaf, n = t.changes.length;
      Object.assign(this, {t, leaf, many});
      const parts_ = [[!front && ['open', 'Open'], !about.panes.some(p => p.screen && p.t == t) && ['beside', 'Open side by side'], n && ['diff', 'What changed', `${n} ${n == 1 ? 'file' : 'files'}`]],
        [['newtab', 'New tab', 'Alt+T'], ['rename', leaf ? 'Rename this tab' : 'Rename', leaf ? '' : 'F2'], isAgent(t) && !leaf && ['pin', t.pin ? 'Unpin' : 'Keep at the top']], [t.busy && ['stop', 'Stop Claude'], ['end', many > 1 ? `End all ${many} terminals` : 'End this terminal']]];
      box.innerHTML = parts_.map(part => part.filter(Boolean).map(([does, words, key = '']) => `<button role="menuitem" tabindex="-1" data-act="row" data-v="${does}">${words}<kbd>${key}</kbd></button>`).join('')).filter(Boolean).join('<hr>');
      box.hidden = false;
      const r = row.getBoundingClientRect(), high = box.offsetHeight, below = r.bottom + 4 + high < innerHeight - 10;
      box.style.width = `${aside ? 210 : leaf ? 230 : r.width}px`; box.style.left = `${aside ? r.right + 8 : Math.min(r.x, innerWidth - 250)}px`;
      box.style.top = `${aside ? Math.max(8, Math.min(r.y, innerHeight - high - 10)) : below ? r.bottom + 4 : Math.max(10, r.y - 4 - high)}px`; box.className = below || aside ? '' : 'up';
      row.classList.add('held'); box.ariaLabel = 'This terminal'; $('button', box)?.focus();
    },
    /** Which shell a new tab gets. Nothing is lit until you point at it, or use the arrow keys. */
    shells(p, arrow) {
      if (arrow && this.shut) { this.shut = false; return about.keyboard(); }   // the second click on the arrow
      const box = $('#rowmenu'), place = $('.add_', p.el), usual_ = P.terminal_shell;
      this.close(); card.close(); $('#tip').hidden = true; this.t = p.t;
      box.innerHTML = `${about.programs().map(([shell, name], i) => `<button role="menuitem" tabindex="-1" data-act="shell" data-v="${esc(shell)}"><span class="pick_">${shellMark(shell)}<span ${shell == usual_ ? 'class="usual_" title="Opens with a plain click on +"' : ''}>${esc(name)}</span></span><kbd>Ctrl+Shift+${i + 1}</kbd></button>`).join('')}<hr><button role="menuitem" tabindex="-1" data-act="shell" data-v=""><span class="pick_"><svg class="sh_ line_" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 6h7M14 6h3M3 14h3M10 14h7"/><circle cx="12" cy="6" r="2"/><circle cx="8" cy="14" r="2"/></svg>Terminal settings</span><kbd>Ctrl+,</kbd></button>`;
      box.hidden = false; box.className = 'shells_'; box.ariaLabel = 'Shell for the new tab'; box.tabIndex = -1;
      const r = place.getBoundingClientRect(), wide = Math.min(424, innerWidth - 16);
      box.style.width = `${wide}px`; box.style.left = `${Math.max(8, Math.min(r.x, innerWidth - wide - 8))}px`; box.style.top = `${r.bottom + 4}px`;
      place.classList.add('held'); box.focus();
    },
    close(back = false) { const box = $('#rowmenu'); if (box.hidden) return; box.hidden = true; this.t = null; $$('.held').forEach(each => each.classList.remove('held')); if (back) about.keyboard(); },
    does(what) {
      const {t, leaf, many} = this;
      this.close();
      if (!about.all.includes(t)) return;
      ({open: () => about.pick(t), beside: () => about.beside(t), diff: () => about.diff(t), newtab: () => about.newTab(t), rename: () => leaf ? renameTab(t) : rename(t), pin: () => pin(t), stop: () => about.stop(t), end: () => many > 1 ? about.endAll(t) : about.end(t)})[what]?.();
    },
  };
  $('#rowmenu').addEventListener('keydown', e => {
    e.stopPropagation();
    const all = $$('button', e.currentTarget), i = all.indexOf(document.activeElement), to = {ArrowDown: i + 1, ArrowUp: (i < 0 ? 0 : i) - 1 + all.length, Home: 0, End: all.length - 1}[e.key];
    if (to !== undefined) { e.preventDefault(); all[to % all.length].focus(); } else if (e.key == 'Escape' || e.key == 'Tab') { e.preventDefault(); menu.close(true); }
  });
  const pin = async t => { t.pin = !t.pin; show(); await saved('terminal_pin', t.id, t.pin); show(); };

  const acts = {
    shut: b => { shut[shut.has(b.dataset.v) ? 'delete' : 'add'](b.dataset.v); show(); }, order: () => { order = order == 'urgent' ? 'project' : 'urgent'; show(); }, pin: b => pin(by(b.dataset.t)), okay: () => { left = ''; show(); },
    afar: reply, visit: b => { card.close(); const t = by(b.dataset.t); if (t) about.visit(t); }, row: b => menu.does(b.dataset.v), shells: (b, p) => menu.shells(p, true),
    shell(b) { const {t} = menu, shell = b.dataset.v; menu.close(); if (!shell) about.settings(); else if (about.all.includes(t)) about.newTab(t, shell); }, fold: () => { fold(); about.keyboard(); },
  };
  return {
    acts, show, strip, label, home, tabsOf, lastOf, projects, badge, rename, renameTab, dropped, away, slim, status, by, menu, noCard: () => card.close(),
    used: t => last.set(home(t), t), aim(to, by_name) { aimed = to; named = by_name; }, get naming() { return naming; }, get held() { return held; }, get named() { return named; },
  };
}
