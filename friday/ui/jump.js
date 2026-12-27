// Ctrl+K: every project, page and setting from one place. Names of projects are foreign words, so they go through esc().
const jump = (() => {
  const box = $('#jump'), field = $('#jumpto');
  let found = [], at = 0, recent = [];
  function open(name, setting) {   // a page, and there the line of one setting
    go(name);
    if (!setting) return;
    page_.open.add(name); draw();
    const line = $$('#panel [data-name]').find(each => each.dataset.name == setting);
    if (!line) return;
    line.scrollIntoView({block: 'center'}); line.classList.add('found_'); setTimeout(() => line.classList.remove('found_'), 2200);
  }
  function everything() {
    const all = terms.projects().map(({t, name, hint}) => ({kind: 'Project', name, hint, go: () => terms.visit(t)})), known_ = new Set(all.map(one => one.name));
    all.push(...recent.filter(([name]) => !known_.has(name)).map(([name, folder, when]) => ({kind: 'Project', name, hint: when, go: () => { go('terminal'); terms.openTo(folder); }})));
    for (const [name, words] of Object.entries(NAV)) {
      const place = placeOf(name);
      all.push({kind: 'Page', name: words, hint: place == 'settings' ? 'Settings' : CALLED[place] ?? 'Page', go: () => open(name)});
      if (place != 'settings') continue;
      const page_of = document.createElement('template');
      page_of.innerHTML = PAGES[name]();
      $$('[data-name]', page_of.content).forEach(line => all.push({kind: 'Setting', name: line.dataset.name, hint: words, go: () => open(name, line.dataset.name)}));
    }
    all.push({kind: 'Do', name: 'New terminal', hint: 'Alt+N', go: () => { go('terminal'); terms.acts.more(); }}, {kind: 'Do', name: 'Full screen', hint: 'F11', go: () => { go('terminal'); terms.full(true); }});
    all.push(mood == 'off' ? {kind: 'Do', name: 'Turn on', hint: '', go: () => { go('home'); turn(true); }} : {kind: 'Do', name: 'Turn off', hint: '', go: () => { go('home'); turn(false); }});
    return all;
  }
  const SIGNS = {Page: '≡', Setting: '•', Do: '›'};
  function results() {
    const wanted = field.value.trim().toLowerCase(), all = everything(), begins = one => one.name.toLowerCase().startsWith(wanted);
    found = (wanted ? all.filter(one => `${one.name} ${one.kind == 'Setting' ? one.hint : ''}`.toLowerCase().includes(wanted)).sort((a, b) => begins(b) - begins(a)) : [...all.filter(one => one.kind == 'Project').slice(0, 5), ...all.filter(one => one.kind == 'Do')]).slice(0, 8);
    at = Math.max(0, Math.min(at, found.length - 1));
    $('#jumps').innerHTML = found.map(({kind, name, hint}, i) => `<button role="option" id="j${i}" data-jump="${i}" aria-selected="${i == at}">${kind == 'Project' ? terms.badge(name) : `<span class="ch_ plain">${SIGNS[kind]}</span>`}<b>${esc(name)}</b><small>${esc(hint || kind)}</small></button>`).join('') || '<p class="h">Nothing like that. Try a project, a page or a setting.</p>';
    field.setAttribute('aria-activedescendant', `j${at}`);
  }
  function show() {
    if (!P || box.open || sheets_open()) return;
    box.showModal(); field.value = ''; at = 0; results(); field.focus();
    ask('terminal_folders').then(answer => { recent = list(answer); if (box.open) results(); });
  }
  const sheets_open = () => $('#sheet').open || !$('#chooser').hidden;
  const take = i => { const one = found[i]; box.close(); one?.go(); };
  field.addEventListener('input', () => { at = 0; results(); });
  box.addEventListener('keydown', e => {
    e.stopPropagation();
    const way = {ArrowDown: 1, ArrowUp: -1}[e.key];
    if (way) { e.preventDefault(); at = (at + way + found.length) % Math.max(1, found.length); results(); } else if (e.key == 'Enter' && !e.isComposing) { e.preventDefault(); take(at); }
  });
  box.addEventListener('click', e => { if (e.target == box) return box.close(); const one = e.target.closest('[data-jump]'); if (one) take(+one.dataset.jump); });
  box.addEventListener('close', () => { if (tab == 'terminal') terms.settled(); });
  $('#seek').addEventListener('click', show);
  addEventListener('keydown', e => { if (e.ctrlKey && !e.altKey && !e.shiftKey && e.key.toLowerCase() == 'k') { e.preventDefault(); e.stopPropagation(); show(); } }, true);
  return {show, results, everything, open};
})();
