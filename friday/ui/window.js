// The large window: every setting, connected to the real ones. A change here is saved at once; a change by voice shows up here.
let tab = 'home', filter = 'all', log = [], busy = null, teaching = null, hoverName = null, waiting = false;
const NAV = {home: 'Home', today: 'Today', names: 'Names', voice: 'Voice', people: 'People', listening: 'Listening', permissions: 'Permissions', history: 'History', privacy: 'Privacy', general: 'General', help: 'Help'};
const VOICES = {
  telugu: {shruti: 'Woman. Telugu.', mohan: 'Man. Telugu.', ava: 'Woman. English speaker, robotic in Telugu.', kavitha: 'Woman. Conversation style.', pooja: 'Woman. Conversation style.', tarun: 'Man. Narration style.'},
  english: {ava: 'Woman. American.', andrew: 'Man. American.', emma: 'Woman. American.', brian: 'Man. American.', neerja: 'Woman. Indian.', prabhat: 'Man. Indian.', swara: 'Woman. Hindi speaker.', madhur: 'Man. Hindi speaker.', pallavi: 'Woman. Tamil speaker.', valluvar: 'Man. Tamil speaker.', sapna: 'Woman. Kannada speaker.', gagan: 'Man. Kannada speaker.', luna: 'Woman. Laughs and sighs. Stays on this computer.', leo: 'Man. Laughs and sighs. Stays on this computer.'},
};
const PAID = ['kavitha', 'pooja', 'tarun'], LIVELY = ['luna', 'leo'];
const LISTEN = {me: 'Only me', friends: 'Me and friends', everyone: 'Everyone'};
const MATERIALS = {ultramarine: ['Ultramarine', '#1526e6', '#fff'], paper: ['Paper', '#e4e6ec', '#1c32f0'], carbon: ['Carbon', '#26282d', '#ffcf24']};
const DAYS = {today: 'Today', yesterday: 'Yesterday', week: 'This week'};
const EVERY = {'': 'Once', day: 'Every day', weekday: 'Monday to Friday', week: 'Every week'};
const FILTERS = {all: 'All', sent: 'Sent', answered: 'Answered', missed: 'Almost', ignored: 'Not sent'};

// Parts
const row = (b, h, c, below) => `<div class="r ${below ? 'col' : ''}"><div>${b}${h ? `<span class="h">${h}</span>` : ''}</div>${c}</div>`;
const flip = (k, b, h = '') => `<label class="r"><span>${b}${h ? `<span class="h">${h}</span>` : ''}</span><input class="s" type="checkbox" role="switch" data-flip="${k}" ${P[k] ? 'checked' : ''}></label>`;
const choices = (k, options, label, now = P[k]) => `<div class="keys" role="group" aria-label="${label}">${Object.entries(options).map(([v, t]) => `<button data-set="${k}" data-v="${v}" aria-pressed="${now == v}">${t}</button>`).join('')}</div>`;
const reads = {speed: v => v == 0 ? 'Normal' : `${Math.abs(v)}% ${v > 0 ? 'faster' : 'slower'}`, end_silence_seconds: v => `${v} seconds`, follow_up_seconds: v => `${v} seconds`};
const fill = (v, a, b) => `--p:${Math.max(0, Math.min(100, (v - a) / (b - a) * 100))}%`;
const slide = (k, step, label, [a, b] = P.limits[k]) => `<div class="g"><input type="range" style="${fill(P[k], a, b)}" min="${a}" max="${b}" step="${step}" value="${P[k]}" data-slide="${k}" aria-label="${label}"><output>${reads[k](P[k])}</output></div>`;
const btn = (act, t, i, c = '', v = '', label = '') => `<button class="b ${c}" data-act="${act}" data-v="${esc(v)}" ${label ? `aria-label="${esc(label)}" title="${esc(label)}"` : ''}>${i ? icon(i) : ''}${t}</button>`;

const clock = (k, label) => `<input type="time" data-clock="${k}" value="${esc(P[k])}" aria-label="${label}" required>`;

function lesson(...kinds) {   // a recording that is going on, or a question that starts one
  if (busy && kinds.includes(busy[0])) {
    const [, said] = busy, seconds = said.match(/^(\d+) of (\d+) seconds/), three = ['name', 'also', 'answers'].includes(busy[0]);
    if (/^After each tone/.test(said)) teaching = {good: 0, title: said.match(/"(.+?)"/)?.[1]};
    else if (said == 'Good.' && teaching?.said != said + busy.at) teaching = {...teaching, good: (teaching?.good ?? 0) + 1, said: said + busy.at};
    const title = three ? teaching?.title ? `Say “${esc(teaching.title)}” after each tone` : 'One moment' : 'Talk normally after the tone';
    const bar = three ? `<div class="takes">${[0, 1, 2].map(i => `<i class="${i < (teaching?.good ?? 0) ? 'done' : i == (teaching?.good ?? 0) ? 'live' : ''}"></i>`).join('')}</div>`
      : `<div class="load" style="${fill(seconds ? +seconds[1] : 0, 0, seconds ? +seconds[2] : 20)}"></div>`;
    return `<div class="box" aria-live="polite"><b>${title}</b><span class="h">${esc(said || 'Listen for the tone.')}</span>${bar}</div>`;
  }
  return '';
}
let choosing = false;   // the next key you press is the one that makes the assistant listen
const KEYS = {45: 'Insert', 19: 'Pause', 145: 'ScrollLock', 33: 'PageUp', 34: 'PageDown', 35: 'End', 36: 'Home'};
const keyName = e => [e.metaKey && 'Win', e.ctrlKey && 'Ctrl', e.altKey && 'Alt', e.shiftKey && 'Shift', e.keyCode > 64 && e.keyCode < 91 ? String.fromCharCode(e.keyCode) : e.keyCode > 111 && e.keyCode < 136 ? `F${e.keyCode - 111}` : KEYS[e.keyCode] ?? 'Other'].filter(Boolean).join('+');
const keyBox = () => {
  if (!P.by_key) return '';
  const ask = choosing || !P.talk_key;
  return `<div class="box" aria-live="polite"><b>${ask ? 'Press the key you want' : `${esc(P.talk_key)} makes me listen`}</b><span class="h">${ask ? 'One of F1 to F11, or a letter together with Ctrl+Alt or Ctrl+Shift. Then press it whenever you want to talk.' : P.key_taken ? 'Another program uses it now, so it does not work. Choose another one.' : 'Press it, let go, and talk after the two tones. Press it again when you have finished, or just stop talking.'}</span><div class="acts" style="margin-top:12px">${ask ? `${btn('use-key', `Use ${esc(P.key_suggested)}`, 'check', 'key', P.key_suggested)}${P.talk_key ? btn('keep-key', 'Keep the old one') : ''}` : btn('new-key', 'Choose another key')}</div></div>`;
};
const nameForm = () => teaching?.form ? `<div class="box"><b>What should I be called?</b><span class="h">Any language. Watch the wall while you type, then say it three times.</span><form data-form="name"><input type="text" name="n" aria-label="New name" maxlength="24" required autocomplete="off" spellcheck="false"><button class="b key">Record</button></form></div>` : `<div style="margin-top:18px">${btn('new-name', 'Teach a new name', 'plus', 'key')}</div>`;

const PAGES = {
  today: () => `<h1>Today</h1><p>What I told you about finished work, kept for a week, and what I will remind you of.</p><h2>Reminders</h2>${page_.reminders.waiting.map(([when, what, every, at]) => `<div class="item"><div class="w">${esc(what)}<span class="h">${esc(when)}${every ? `. ${EVERY[every]}` : ''}</span></div>${btn('forget-reminder', 'Forget', '', '', JSON.stringify([what, at]), `Forget ${what}`)}</div>`).join('')}${page_.reminders.last ? `<div class="item"><div class="w">${esc(page_.reminders.last)}<span class="h">I said this one already</span></div>${btn('snooze', 'Again in 10 minutes')}</div>` : ''}<div class="box"><b>Remind me</b><form data-form="reminder" class="many"><input type="text" name="n" aria-label="What to remind you of" placeholder="What should I say?" maxlength="160" required autocomplete="off"><input type="time" name="at" aria-label="At what time" required><select name="every" aria-label="How often">${Object.entries(EVERY).map(([v, words]) => `<option value="${v}">${words}</option>`).join('')}</select><button class="b key">Add</button></form></div><h2>Finished</h2>${choices('days', DAYS, 'Which days', which)}${finished()}`,
  names: () => `<h1>Names</h1><p>Point at a name and the wall writes it. Every name stays saved, so switching back is instant.</p>${P.names.map(n => { const first = n == P.wake_phrase, extra = P.also_called.includes(n); return `<div class="item ${first ? 'on' : ''}" data-show="${esc(n)}"><div class="w">${esc(n)}<span class="h">${first ? 'I answer to this' : extra ? 'Also works' : 'Saved'}</span></div>${first ? '' : btn('name', 'Use', '', 'key', n) + btn(extra ? 'not' : 'also', extra ? 'Remove' : 'Add', '', '', n, extra ? `Stop answering to ${n}` : `Answer to ${n} as well`)}${btn(first || !extra ? 'name-again' : 'also-again', '', 'rotate-ccw', 'ico', n, `Record ${n} again and use it`)}</div>`; }).join('')}${lesson('name', 'also') || nameForm()}`,
  voice: () => `<h1>Voice</h1><p>Press play. The wall moves with the real sound.</p>${row('Language', '', `<select data-choose="language" aria-label="Language">${Object.keys(P.voices).map(l => `<option value="${l}" ${l == P.language ? 'selected' : ''}>${cap(l)}</option>`).join('')}</select>`)}${row('Speed', '', slide('speed', 4, 'Speed'), 1)}<div style="margin-top:10px">${P.voices[P.language].map(([v, locked]) => `<div class="item ${v == P.voice ? 'on' : ''}">${locked || PAID.includes(v) ? `<span class="play" aria-hidden="true">${icon(locked ? 'lock' : 'audio-lines')}</span>` : `<button class="play ${playing == v ? 'on' : ''}" data-act="play" data-v="${v}" aria-label="Play ${cap(v)}">${icon(playing == v ? 'square' : 'play')}</button>`}<div class="w">${cap(v)}<span class="h">${VOICES[P.language]?.[v] ?? VOICES.english[v]?.replace(' speaker', '') ?? ''}</span></div>${locked ? '' : v == P.voice ? '<span class="h">In use</span>' : btn('voice', 'Use', '', 'key', v)}</div>`).join('')}</div>${P.language != 'telugu' ? '' : P.has_key ? `<div class="box"><b>Your Sarvam key is saved</b><span class="h">Encrypted for your Windows user. With a Sarvam voice, the line I say goes to Sarvam.</span><div style="margin-top:12px">${btn('forget-key', 'Remove the key')}</div></div>` : `<div class="box"><b>Unlock the Sarvam voices</b><span class="h">They need your own key from sarvam.ai and cost money after the free credit. The key is encrypted and stays on this computer.</span><form data-form="key"><input type="password" name="n" aria-label="Sarvam key" required autocomplete="off"><button class="b key">Save</button></form></div>`}`,
  people: () => `<h1>People</h1><p>I compare every message with the voices you taught me.</p>${row('Listen to', '', choices('listen_to', LISTEN, 'Listen to', P.knows_you ? P.listen_to : 'everyone'), 1)}${flip('group', 'Several people talk to me', 'You call me, then everybody can talk. Claude is told who said what.' + (P.private_ready ? '' : ' Downloads 290 MB once.'))}${lesson('group')}${flip('learn', 'Keep learning my voice, and remember what we talk about', 'Gets better from messages that were clearly yours. What we talk about stays on this computer; what fits goes to Claude with your next message.')}<h2>Voices I know</h2><div class="item on"><div class="w">You<span class="h">${P.knows_you ? 'Learned' : 'Not learned yet'}</span></div>${btn('me', P.knows_you ? 'Learn again' : 'Learn', 'rotate-ccw', P.knows_you ? '' : 'key')}</div>${lesson('me')}${P.friends.map(f => `<div class="item"><div class="w">${esc(f)}<span class="h">${P.listen_to == 'me' ? 'Known, but not listened to now' : 'I listen to them'}</span></div>${btn('forget', 'Forget', '', '', f)}</div>`).join('')}${lesson('friend') || `<div class="box"><b>Add a friend</b><span class="h">They talk for 20 seconds, then I know them.</span><form data-form="friend"><input type="text" name="n" aria-label="Friend’s name" maxlength="24" required autocomplete="off" spellcheck="false"><button class="b key">Start</button></form></div>`}<h2>How you talk</h2>${P.style.map(n => `<div class="item"><div class="w">${esc(n)}</div>${btn('forget-note', 'Forget', '', '', n)}</div>`).join('') || '<p>Nothing noted yet. Claude notes your slang and how you like answers while you talk.</p>'}<h2>What I remember about you</h2>${P.facts.map(n => `<div class="item"><div class="w">${esc(n)}</div>${btn('forget-fact', 'Forget', '', '', n)}</div>`).join('') || '<p>Nothing yet. Tell me about yourself, your plans, or what we decided.</p>'}<h2>Words I hear wrongly</h2>${P.heard.map(([w, m]) => `<div class="item"><div class="w">${esc(m)}<span class="h">was written “${esc(w)}”</span></div>${btn('forget-word', 'Forget', '', '', w, `Forget ${m}`)}</div>`).join('')}<div class="box"><b>Add a word</b><span class="h">Claude then knows what you meant the next time.</span><form data-form="word" class="many"><input type="text" name="n" aria-label="What is written" placeholder="What is written" maxlength="60" required autocomplete="off" spellcheck="false"><input type="text" name="right" aria-label="What you say" placeholder="What you say" maxlength="60" required autocomplete="off" spellcheck="false"><button class="b key">Add</button></form></div><h2>Your own commands</h2>${P.own_commands.map(([said, means]) => `<div class="item"><div class="w">${esc(said)}<span class="h">${esc(means)}</span></div>${btn('forget-command', 'Forget', '', '', said, `Forget ${said}`)}</div>`).join('')}<div class="box"><b>Add a command</b><span class="h">Say a few words, and Claude does what you wrote here. It gives no permission: Claude still asks before anything risky.</span><form data-form="command" class="many"><input type="text" name="n" aria-label="What you say" placeholder="ship it" maxlength="60" required autocomplete="off" spellcheck="false"><input type="text" name="right" aria-label="What it means" placeholder="run the tests, then show me the changes" maxlength="300" required autocomplete="off"><button class="b key">Add</button></form></div>`,
  listening: () => `<h1>Listening</h1><p>How easily I wake up, and how long I wait for you.</p>${flip('by_key', 'Also listen when I press a key', 'My name goes on working. Off: only my name wakes me.')}${keyBox()}${row('Wake up', 'Easy hears you better. Strict wakes up less by mistake.', choices('sensitivity', {easy: 'Easy', normal: 'Normal', strict: 'Strict'}, 'Wake up'), 1)}${row('Longest pause before I send', 'Shorter is quicker, but may cut you off.', slide('end_silence_seconds', .5, 'Longest pause'), 1)}${flip('smart_end', 'Send sooner when you clearly finished')}${flip('conversation', 'Keep listening after each reply')}${row('Then sleep after', '', slide('follow_up_seconds', 1, 'Sleep after'), 1)}${flip('any_window', 'Work from any window', 'Brings Claude Code to the front when you call me.')}`,
  permissions: () => `<h1>Permissions</h1><p>Small questions by voice. Anything risky always needs the keyboard, and that cannot be changed here.</p>${flip('voice_answers', 'Answer small questions by voice', 'Only in your own voice, after the two tones.')}<h2>Your two answers</h2><div class="item"><div class="w">“Yes, allow it”<br>“No, stop there”<span class="h">${P.knows_answers ? 'Learned' : 'Not learned yet'}</span></div>${btn('answers', P.knows_answers ? 'Teach again' : 'Teach', 'rotate-ccw', P.knows_answers ? '' : 'key')}</div>${lesson('answers')}<div class="two"><div><h2>By voice</h2><ul><li>Look at a file</li><li>Change a file inside the project</li><li>Run the project’s tests or build</li></ul></div><div><h2>Keyboard only</h2><ul><li>Delete anything</li><li>Push code or install things</li><li>Passwords, keys, and anything unknown</li></ul></div></div>`,
  history: () => `<h1>History</h1><p>What I did with each sound, and why. Your words are not kept here.</p>${counted()}${choices('filter', FILTERS, 'Show', filter)}<div>${days()}</div>`,
  privacy: () => `<h1>Privacy</h1><p>What stays on this computer, and what goes online.</p>${flip('private', 'Private mode', P.private_ready ? 'Your voice never leaves this computer. English words are less exact.' : 'Your voice never leaves this computer. Downloads 290 MB once.')}${lesson('private')}${flip('local_voice', 'Speak without internet', 'A plainer voice for Telugu, English and Hindi. Nothing I say goes online.')}<h2>Stays here</h2>${['Waiting for my name', 'Checking whose voice it is', ...(P.private ? ['Turning your speech into text'] : []), ...(P.local_voice ? ['Speaking to you'] : []), 'Your voice prints, names and settings', 'What was finished, and reminders'].map(t => row(t, '', '')).join('')}<div class="box"><b>Make a backup</b><span class="h">Your names, voices, notes and settings in one locked file. Choose a folder, then type a password in the black window that opens. Without the password nobody can open the file, not even you.</span><div style="margin-top:12px">${btn('backup', 'Choose a folder', 'lock')}</div></div><h2>Goes online</h2>${P.private ? '' : row('Your voice, after you call me', '', '<span class="h">Claude Code</span>')}${row('Your request, as text', 'With what fits from what I remember. A second, small Claude answers what is not about your project, and looks on the internet when it must.', '<span class="h">Claude</span>')}${P.local_voice ? '' : row('What I say aloud, as text', 'One line of each answer, reminders, and a name while you teach it.', `<span class="h">${PAID.includes(P.voice) ? 'Sarvam' : 'Microsoft'}</span>`)}${P.update_check ? row('Whether there is a newer version', 'Once a day. Nothing about you goes along.', '<span class="h">GitHub</span>') : ''}`,
  general: () => `<h1>General</h1><p>On and off, the look, and when I speak.</p>${turning() ? row(turning(), 'One moment, please.', '') : mood == 'off' ? row(`${esc(P.name)} is off`, 'The microphone is closed.', btn('on', 'Turn on', 'mic', 'key')) : row(`Turn ${esc(P.name)} off`, 'Closes the microphone. I stay off until you turn me on.', btn('off', 'Turn off', 'power'))}${flip('startup', 'Start with Windows', 'Not after you turned me off.')}<h2>Look</h2>${row('Material', '', `<div class="mats" role="group" aria-label="Material">${Object.entries(MATERIALS).map(([k, [n, x, y]]) => `<button data-set="material" data-v="${k}" aria-pressed="${P.material == k}" style="--b:${x};--a:${y}"><i></i>${n}</button>`).join('')}</div>`, 1)}${row('Movement', 'Calm uses less battery.', choices('movement', {full: 'Full', calm: 'Calm'}, 'Movement'), 1)}${row('Text size', '', choices('text_size', {normal: 'Normal', large: 'Large', largest: 'Largest'}, 'Text size'), 1)}<h2>Widget</h2>${flip('widget', 'Show the widget')}${flip('on_top', 'Keep it above other windows')}${row('Corner', 'Or drag it anywhere.', choices('corner', {left: 'Bottom left', right: 'Bottom right'}, 'Corner', P.widget_place ? '' : P.corner), 1)}<h2>Speaking</h2>${row('Speak replies', '', choices('speak_replies', {voice: 'When I spoke', always: 'Always', never: 'Never'}, 'Speak replies'), 1)}${flip('on_it', 'Say “on it” when an answer takes a while')}${flip('send_now', 'Give Claude my message at once, also while it works')}${flip('updates', 'Tell me news during long work')}${flip('alerts', 'Tell me when Claude needs me')}${flip('quiet', 'Quiet hours', 'Then I speak only to answer you, and for your reminders.')}${P.quiet ? `<div class="r"><div>From</div>${clock('quiet_from', 'Quiet from')}<span>until</span>${clock('quiet_until', 'Quiet until')}</div>` : ''}`,
  help: () => `<h1>Help</h1><p>When I did not hear you, or something does not work.</p><h2>Did you call me just now?</h2>${mood == 'off' ? '<p>I am off, so I hear nothing. Turn me on first.</p>' : page_.missed.length ? `<p>These sounds were almost my name. Was one of them you? Then I learn it. Leave the others alone: a television, for example.</p>${page_.missed.map(([when, time]) => `<div class="item"><div class="w">${esc(time)}</div>${btn('was-me', 'That was me', 'check', '', when, `The one at ${time} was me`)}</div>`).join('')}` : '<p>In the last ten minutes nothing sounded almost like my name. Say it once more, then look here again.</p>'}${mood != 'off' && page_.refused.length ? `<h2>Did I not send your message?</h2><p>I was not certain of the voice in these. Was one of them you? Then I learn how you sounded.</p>${page_.refused.map(([when, time]) => `<div class="item"><div class="w">${esc(time)}</div>${btn('was-me', 'That was me', 'check', '', when, `The message at ${time} was me`)}</div>`).join('')}` : ''}${P.sensitivity == 'easy' ? '' : `<p>${btn('easier', 'Wake up more easily', 'ear')}</p>`}<h2>Is everything all right?</h2><p>I look at the microphone, your voice, the internet and Claude Code. The microphone opens for two seconds; nothing is sent.</p><div class="found">${(page_.check ?? []).map(([what, good, words]) => `<div class="e two-columns"><b class="${good === false ? 'bad' : ''}">${esc(what)}${good === false ? ': needs you' : ''}</b><span class="h">${esc(words)}</span></div>`).join('')}</div><p>${btn('check', page_.checking ? 'Looking…' : page_.check ? 'Look again' : 'Look now', 'shield-check', 'key')}</p><h2>Report a problem</h2><p>I write down what helps to find a fault: versions, switches, and how often something went wrong. Nothing of your voice, your words, names or projects, and I send nothing. Read it, then copy it to whoever helps you.</p>${page_.report ? `<textarea id="report" class="report" aria-label="The report" spellcheck="false">${esc(page_.report)}</textarea>` : ''}<div class="acts">${btn('report', page_.report ? 'Write it again' : 'Write a report')}${page_.report ? ` ${btn('copy-report', 'Copy it', 'check', 'key')}` : ''}</div>${updates()}`,
};
function updates() {   // the version, and a newer one
  const u = P.update, box = (title, words, more = '') => `<div class="box"><b>${title}</b><span class="h">${words}</span>${more}</div>`;
  const now = busy?.[0] == 'update' ? box('Getting the new version', esc(busy[1] || 'One moment.'), '<span class="h">I go on listening until it is here. Then this window closes for about ten seconds.</span>')
    : u.result == 'updated' ? box(`Updated to version ${esc(u.version)}`, 'Your names, voices and settings are as they were.')
    : u.result == 'failed' ? box(`Version ${esc(u.version)} could not be put in`, 'The one from before is here again, and nothing of yours is lost. Try again later.')
    : u.news ? box(`Version ${esc(u.version)} is ready`, `${Math.max(1, Math.round(u.size / 1e6))} MB. I am off for about ten seconds then. Your names, voices and settings stay.`, `<ul>${u.news.map(line => `<li>${esc(line)}</li>`).join('')}</ul><div style="margin-top:12px">${btn('update', 'Update now', 'rotate-ccw', 'key')}</div>`) : '';
  const how = u.git ? '<p>This copy was made with Git, so it gets newer versions with Git.</p>' : !u.possible ? '<p>Updates are not set up in this copy.</p>' : `<p>${btn('look-update', 'Check for updates')}</p>${flip('update_check', 'Check once a day', 'I ask GitHub for the newest version and send nothing about you. You decide when it is put in.')}`;
  return `<h2>Version ${esc(P.version)}</h2>${now}${how}`;
}
let which = 'today';
const page_ = {reminders: {waiting: [], last: ''}, finished: [], missed: [], refused: [], check: null, checking: false, report: ''};
function finished() {   // grouped by project
  if (!page_.finished.length) return '<p class="h" style="margin-top:18px">Nothing was noted. Only answers that I spoke are here.</p>';
  return page_.finished.map(([day, lines]) => {
    const projects = Map.groupBy(lines, line => line[1]);
    return `<div class="day">${dayName(day)}</div>${[...projects].map(([project, all]) => `<h2>${esc(project)}</h2>${all.map(([time, , words]) => `<div class="e"><time>${esc(time)}</time><span>${esc(words)}</span></div>`).join('')}`).join('')}`;
  }).join('');
}
const dayName = d => new Date(d + 'T12:00').toLocaleDateString('en-GB', {weekday: 'long', day: 'numeric', month: 'long'});
let counts = [0, 0, 0];
function counted() {
  const [woke, wrong, kept] = counts, times = n => `${n} ${n == 1 ? 'time' : 'times'}`;
  return `<p>Today I woke up ${times(woke)}, ${wrong} for nothing, and kept quiet ${times(kept)} for another voice.</p>`;
}
function days() {
  const found = log.filter(e => filter == 'all' || e[2] == filter);
  if (!found.length) return '<p class="h" style="margin-top:18px">Nothing here yet.</p>';
  let day = '';
  return found.map(([d, t, kind, title, words]) => { const head = d == day ? '' : `<div class="day">${dayName(d)}</div>`; day = d; return `${head}<div class="e"><time>${esc(t)}</time><b class="${kind == 'ignored' ? 'bad' : ''}">${esc(title)}</b><span class="h">${esc(words)}</span></div>`; }).join('');
}

// Turning on takes a moment. It is shown at once, and impatient presses must not hit the button that comes next in
// that place: all of them are ignored, until there were none for a moment.
const POWER = {on: 'Turning on…', off: 'Turning off…'};
const turning = () => POWER[busy?.[0]];
let homeButtons = '', changedAt = 0;
const justChanged = () => { const soon = performance.now() - changedAt < 1500; if (soon) changedAt = performance.now(); return soon; };

// Drawing the page
const EASE = 'cubic-bezier(.16,1,.3,1)';
const marks = () => new Map($$('.keys').map(k => [k.ariaLabel, $('[aria-pressed=true]', k)?.offsetLeft]));
const typing = () => {   // a form with something in it, or a time that is being set
  const at = document.activeElement;
  return $('#panel').contains(at) && (at.matches('[data-clock],textarea') || $$('input', at.closest('form') ?? document.createElement('i')).some(field => field.value));
};
let holding = false;
function draw(fresh) {
  if (!P) return;
  const p = $('#panel'), y = p.scrollTop, old = marks(), at = document.activeElement, focus = at?.dataset ?? {}, field = at?.name && at.form?.dataset.form, state = MOODS[mood];
  document.body.dataset.tab = tab; document.body.classList.toggle('busy', !!busy);
  $('#who').textContent = document.title = P.name; $('#now').textContent = state[0];
  const set = turning() ?? (mood == 'off' ? 'off' : mood == 'paused' ? 'paused' : 'on');
  if (set != homeButtons) { homeButtons = set; changedAt = performance.now(); }
  if (turning()) $('#now').textContent = turning();
  $('#home').innerHTML = turning() ? `<h1>${turning()}</h1><p aria-live="polite">One moment, please.</p>` : `<h1>${esc(state[1]())}${mood == 'waiting' && P.by_key && P.talk_key && !P.key_taken ? `<small>or press ${esc(P.talk_key)}</small>` : ''}</h1>${mood == 'off' ? `<p>The microphone is closed. I stay off until you turn me on.${P.private ? '' : '<br>In Claude Code, the Space key works your own way again.'}</p>` : ''}<div class="acts">${mood == 'off' ? btn('on', 'Turn on', 'mic', 'key') : `${btn('go', `${cap(P.voice)}, ${cap(P.language)}`, 'audio-lines', '', 'voice')}${btn('go', P.knows_you ? LISTEN[P.listen_to] : 'Everyone', 'users', '', 'people')}${mood == 'speaking' ? btn('hush', 'Stop', 'square', 'key') : btn('repeat', 'Repeat last reply', 'repeat')}${btn('off', 'Turn off', 'power')}${btn('pause', mood == 'paused' ? 'Resume' : 'Pause', mood == 'paused' ? 'mic' : 'mic-off', mood == 'speaking' ? '' : 'key')}`}</div>`;
  if (PAGES[tab]) {
    if (!fresh && (typing() || holding)) waiting = true;   // do not take away what you are typing or dragging
    else {
      waiting = false; p.innerHTML = PAGES[tab](); p.scrollTop = fresh ? 0 : y;
      const again = focus.act ? `[data-act="${focus.act}"][data-v="${CSS.escape(focus.v ?? '')}"]` : focus.set ? `[data-set="${focus.set}"][data-v="${focus.v}"]` : focus.flip ? `[data-flip="${focus.flip}"]` : focus.slide ? `[data-slide="${focus.slide}"]` : focus.choose ? `[data-choose="${focus.choose}"]` : field ? `[data-form="${field}"] [name="${at.name}"]` : '';
      if (again && !fresh) $(again, p)?.focus({preventScroll: true});
    }
  }
  if (!$('#nav').children.length) $('#nav').innerHTML = '<i></i>' + Object.entries(NAV).map(([k, t]) => `<button data-to="${k}">${t}</button>`).join('');
  $$('#nav button').forEach(e => e.dataset.to == tab ? e.setAttribute('aria-current', 'page') : e.removeAttribute('aria-current'));
  $('#nav [data-to=help]').textContent = P.update.news ? 'Help •' : 'Help';   // a newer version is ready
  const on = $('#nav [aria-current]');
  $('#nav i').style.transform = `translateX(${on.offsetLeft + 12}px) scaleX(${on.offsetWidth - 24})`;
  $('#panel').inert = tab == 'home'; $('#home').inert = tab != 'home';
  p.style.zoom = $('#home').style.zoom = {normal: 1, large: 1.12, largest: 1.25}[P.text_size];
  if (!calm()) for (const k of $$('.keys')) { const e = $('[aria-pressed=true]', k), x = old.get(k.ariaLabel); if (e && x != null && x != e.offsetLeft) e.animate([{translate: `${x - e.offsetLeft}px 0`}, {translate: '0 0'}], {duration: 420, easing: EASE}); }
  shape();
}
const arrive = () => calm() || [...$('#panel').children].forEach((e, i) => e.animate([{opacity: 0, translate: '0 26px'}, {opacity: 1, translate: '0 0'}], {duration: 620, delay: 60 + Math.min(i, 8) * 38, easing: EASE, fill: 'backwards'}));
let gone;
const say = words => { if (!words) return; const t = $('#toast'); t.textContent = words; t.classList.add('on'); clearTimeout(gone); gone = setTimeout(() => t.classList.remove('on'), 3400); };

// The wall
let showing = '';
const wall = new Wall($('#wall'), {cols: 132, rows: 96});
const EYES = {home: [0, 90, 56], today: [16, 74, 70], help: [-10, 92, 44], names: [0, 96, 40], voice: [-26, 62, 74], people: [0, 88, 58], listening: [0, 100, 26], permissions: [14, 84, 62], history: [-22, 64, 76], privacy: [18, 82, 60], general: [0, 92, 50]};
function shape() {
  const c = $('#wall'), room = tab == 'home' ? 72 : Math.min(46, 58 * c.clientWidth / c.clientHeight * .56 - 2);
  let make, key = '';
  if (tab == 'home') { key = mood + P.wake_phrase; make = shapeFor(mood, room); }
  else if (tab == 'names') { key = hoverName ?? P.wake_phrase; make = text(key.toUpperCase(), room, 24); }
  else if (tab == 'people') { key = P.friends.length + P.listen_to; make = x => { const n = Math.min(P.friends.length, 2) + (P.listen_to == 'everyone' ? 2 : 0), a = P.listen_to == 'me' ? .35 : 1; if (n > 1) person(x, 16, 17, a); if (n) person(x, -16, 17, a); person(x, 0, 27); }; }
  else make = {voice: none, today: x => tick(x, 0, 34), help: text('?', room, 34), listening: x => { x.beginPath(); x.arc(0, 0, 3.2, 0, 7); x.fill(); }, permissions: both(20), history: bars(44, 26), privacy: lock(30), general: sliders(25)}[tab];
  key = tab + key + room;
  if (key != showing) { showing = key; wall.relief(make); }
  wall.eyeTo.set(...EYES[tab]); wall.shiftTo = tab == 'home' ? 0 : Math.min(248, $('#panel').offsetWidth / 2 + 8); wall.lookTo.set(0, 0, tab == 'home' ? 7 : 3);
}
let last = 0, ratio = 1, slow = 0, poke = null, lean = [0, 0], still = 0;
$('#win').addEventListener('pointermove', e => { poke = {nx: e.clientX / innerWidth * 2 - 1, ny: 1 - e.clientY / innerHeight * 2, over: e.target.id == 'wall'}; lean = [poke.nx, -poke.ny]; });
document.addEventListener('pointerleave', () => { poke = null; lean = [0, 0]; });
const MOVES = {waiting: () => (i, x, z, d, t) => swell(x, z, t), listening: () => rings(loud), thinking: () => orbit(1), speaking: () => wave(tab == 'home' ? 1 / 42 : 1 / 25), asking: () => (i, x, z, d, t) => swell(x, z, t * 1.6)};
function loop(ms) {
  requestAnimationFrame(loop);
  const real = (ms - last) / 1000, dt = Math.min(.033, real), c = $('#wall'), quiet = calm(), sound = audible();
  last = ms;
  if (!c.clientWidth) return;
  const now = sound ? 'speaking' : mood;
  hear(sound ?? (mood == 'speaking' ? pitches : null), mood == 'listening' ? level : 0);
  wall.size(c.clientWidth, c.clientHeight, Math.min(devicePixelRatio || 1, 1.5) * ratio);
  let move = tab == 'home' || sound ? MOVES[now]?.() : tab == 'listening' ? rings({easy: .62, normal: .4, strict: .2}[P.sensitivity], .5, .05) : tab == 'voice' ? wave(1 / 24, .62) : MOVES.waiting();
  if (quiet && !sound && !(tab == 'home' && ['listening', 'speaking'].includes(now))) move = null;
  let at = null;
  if (poke?.over && !quiet) { const a = wall.under(poke.nx, poke.ny); if (a) at = {x: a.x, z: a.z, k: 1.9}; }
  const most = wall.step(dt, move, tab == 'home' ? 5.4 : 5, wall.live, at);
  still = most < .02 && !move ? still + 1 : 0;
  if (still < 40 || wall.U.front.value < 999) wall.draw(dt, wall.live, quiet ? [0, 0] : lean);
  slow = real > .024 && real < .2 ? slow + 1 : Math.max(0, slow - .25);
  if (slow > 30 && ratio > .56) { ratio -= .12; slow = 0; }   // a slower computer gets a softer picture, not a jerky one
}

// Examples of the voices
let audio, playing = null, sound, meter, bins, mark;
function audible() {
  if (!audio || audio.paused || !meter) return null;
  meter.getByteFrequencyData(bins);
  return Array.from({length: 48}, (_, i) => (bins[2 + Math.floor(i * 1.7)] / 255) ** 1.6);
}
function hush() { if (audio) { audio.pause(); URL.revokeObjectURL(audio.src); } audio = playing = null; clearInterval(mark); }
async function play(v) {
  const same = playing == v;
  hush();
  if (LIVELY.includes(v) && !P.lively_ready) return say('Press Use first: this voice then moves to this computer, 123 MB once.');
  if (same) return draw();
  const wait = setTimeout(() => say('Getting the example…'), 600), raw = await ask('sample', P.language, v);
  clearTimeout(wait);
  if (!/^[\w+/]+=*$/.test(raw)) return say(P.local_voice ? 'With “Speak without internet” on, I get no examples.' : 'I could not get the example. Is there internet?');
  if (playing) hush();   // another one was pressed meanwhile
  const mine = audio = new Audio(URL.createObjectURL(new Blob([Uint8Array.from(atob(raw), c => c.charCodeAt(0))], {type: raw.startsWith('UklGR') ? 'audio/wav' : 'audio/mpeg'})));
  if (!sound) { sound = new AudioContext(); meter = sound.createAnalyser(); meter.fftSize = 512; meter.smoothingTimeConstant = .55; bins = new Uint8Array(256); meter.connect(sound.destination); }
  sound.resume(); sound.createMediaElementSource(mine).connect(meter);
  mine.playbackRate = 1 + P.speed / 100; mine.onended = () => { if (audio == mine) { hush(); draw(); } };
  playing = v; ask('sounding'); mark = setInterval(() => ask('sounding'), 250);   // so that the assistant does not take it for you
  mine.play().catch(() => { hush(); say('The example could not be played.'); });
  draw();
}

// What you do
const change = async (k, v) => say(await ask('change', k, v));
const teach = async (what, name = '', again = false) => { teaching = null; hoverName = name || null; say(await ask('teach', what, name, again)); };
const READS = {   // what a page shows besides the settings; looked at again every few seconds
  history: async () => { const [all, now] = await Promise.all([ask('history'), ask('counts')]); log = list(all); counts = Array.isArray(now) ? now : [0, 0, 0]; return [log, counts]; },
  today: async () => { const days = which, [waiting, done] = await Promise.all([ask('reminders'), ask('finished', days)]); if (days != which) return null;   // another button was pressed meanwhile
    page_.reminders = waiting?.waiting ? waiting : {waiting: [], last: ''}; return [page_.reminders, page_.finished = list(done)]; },
  help: async () => { const [calls, messages] = await Promise.all([ask('just_missed'), ask('just_refused')]); page_.missed = list(calls); page_.refused = list(messages); return [page_.missed, page_.refused]; },
};
const list = answer => Array.isArray(answer) ? answer : [];
let seen = '';
async function read() {
  const at = tab, found = await READS[at]?.(), now = found && JSON.stringify([at, found]);
  if (now && now != seen && at == tab) { seen = now; draw(); }
}
const told = async (what, ...details) => { say(await ask(what, ...details)); read(); };
async function check() {
  if (page_.checking) return;
  page_.checking = true; draw();
  const found = await ask('check');
  page_.checking = false; page_.check = Array.isArray(found) ? found : [['The check', false, 'It did not finish.']];
  if (tab == 'help') draw();
}
function go(to) { if (to == tab || !NAV[to]) return; hush(); teaching = hoverName = null; choosing = false; tab = to; seen = ''; read(); draw(1); arrive(); }
async function turn(on) {
  if (busy) return say('One moment, I am still busy.');
  busy = [on ? 'on' : 'off', '']; draw();
  const problem = await ask('power', on);
  if (problem) { busy = null; draw(); say(problem); }
}
async function takeKey(keys) {
  const problem = await ask('choose_key', keys);
  if (problem) return say(problem);
  choosing = false; P.talk_key = keys; draw(); say(`${keys} makes me listen now.`);
}
const ACT = {
  go, play, hush: () => ask('hush'), pause: () => ask('pause'), repeat: () => ask('repeat'), on: () => turn(true), off: () => turn(false),
  name: v => teach('name', v), also: v => teach('also', v), not: v => ask('forget', 'not', v).then(say), 'name-again': v => teach('name', v, true), 'also-again': v => teach('also', v, true),
  'new-name': () => { teaching = {form: 1}; draw(); $('[name=n]').focus(); }, voice: v => change('voice', v), me: () => teach('me'), answers: () => teach('answers'),
  forget: v => ask('forget', 'forget', v).then(say), 'forget-key': () => ask('forget_key').then(say), 'forget-note': v => ask('forget_note', v).then(say), 'forget-fact': v => ask('forget_fact', v).then(say), 'forget-reminder': v => told('forget_reminder', ...JSON.parse(v)), 'forget-word': v => ask('forget_word', v).then(say),
  'new-key': () => { choosing = true; draw(); }, 'keep-key': () => { choosing = false; draw(); }, 'use-key': takeKey, 'forget-command': v => ask('forget_command', v).then(say),
  report: async () => { page_.report = String(await ask('report')); draw(); $('#report')?.focus(); },
  'copy-report': () => { const text = $('#report'); if (!text) return; page_.report = text.value; text.select(); say(document.execCommand('copy') ? 'Copied. Paste it where you want.' : 'Press Ctrl+C now.'); },
  snooze: () => told('snooze'), 'was-me': v => told('was_me', +v), check, easier: () => { P.sensitivity = 'easy'; draw(); change('sensitivity', 'easy'); }, backup: () => told('backup'), 'look-update': () => told('look_for_update'), update: () => ask('update').then(say),
};
const RECORDS = ['name', 'also', 'me', 'answers', 'friend'];
document.addEventListener('click', e => {
  const t = e.target.closest('button');
  if (!t) return;
  const d = t.dataset;
  if (['on', 'off', 'pause', 'hush'].includes(d.act) && justChanged()) return;
  if (d.to) go(d.to);
  else if (d.set == 'filter') { filter = d.v; draw(); }
  else if (d.set == 'days') { which = d.v; draw(); read(); }
  else if (d.set) { P[d.set] = d.v; if (d.set == 'material') friday.picture({...P}); else draw(); change(d.set, d.v); }
  else if (d.act) ACT[d.act]?.(d.v);
});
document.addEventListener('change', e => {
  const {dataset: d, checked, value} = e.target;
  if (d.clock) { if (value) { P[d.clock] = value; change(d.clock, value); } }
  else if (d.flip) { P[d.flip] = checked; setTimeout(draw, 300); change(d.flip, checked); }
  else if (d.choose) { hush(); change(d.choose, value); }
  else if (d.slide) { holding = false; P[d.slide] = +value; change(d.slide, +value); }
});
document.addEventListener('input', e => {
  const t = e.target, k = t.dataset.slide;
  if (k) { holding = true; t.style = fill(+t.value, +t.min, +t.max); t.nextElementSibling.textContent = reads[k](+t.value); }
  else if (t.id == 'report') page_.report = t.value;   // what you add stays when the page is drawn again
  else if (t.name == 'n' && tab == 'names') { hoverName = t.value.trim() || null; shape(); }
});
document.addEventListener('focusout', () => setTimeout(() => waiting && draw(), 200));
document.addEventListener('submit', async e => {
  e.preventDefault();
  const box = $('[name=n]', e.target), value = box.value.trim(), form = e.target.dataset.form;
  if (!value) return;
  if (['word', 'reminder', 'command'].includes(form)) {
    const problem = await (form == 'command' ? ask('add_command', value, e.target.elements.right.value) : form == 'word' ? ask('remember_word', value, e.target.elements.right.value) : ask('remind', e.target.elements.at.value, value, e.target.elements.every.value));
    if (problem) return say(problem);
    e.target.reset(); document.activeElement.blur(); say(form == 'reminder' ? 'I will remind you.' : 'Remembered.');
    return read();
  }
  box.value = '';
  if (form == 'key') { const problem = await ask('save_key', value); say(problem || 'Saved. The Sarvam voices are unlocked.'); }
  else teach(form, value, form == 'name' && P.names.includes(value));
});
$('#panel').addEventListener('pointerover', e => { if (tab != 'names' || teaching || busy) return; const n = e.target.closest('[data-show]')?.dataset.show ?? null; if (n != hoverName) { hoverName = n; shape(); } });
$('#panel').addEventListener('pointerleave', () => { if (!teaching && !busy && hoverName) { hoverName = null; shape(); } });
document.addEventListener('keydown', e => {
  if (tab == 'listening' && P?.by_key && (choosing || !P.talk_key) && !['Tab', 'Escape', 'Enter', ' '].includes(e.key) && !e.repeat && !/^(Control|Alt|AltGraph|Shift|Meta)$/.test(e.key)) { e.preventDefault(); return void takeKey(keyName(e)); }
  if (e.key == 'Escape' && choosing) { choosing = false; return draw(); }
  if (!/^Arrow(Left|Right)$/.test(e.key) || e.target.matches('input,select,textarea')) return;
  const all = Object.keys(NAV), to = all[all.indexOf(tab) + (e.key == 'ArrowRight' ? 1 : -1)];
  if (to) { go(to); $(`[data-to=${to}]`).focus(); }
});
addEventListener('resize', () => draw());
setInterval(() => document.hidden || read(), 3000);

const page = {
  begin() { draw(1); requestAnimationFrame(loop); },
  repaint(now) { paint(wall, now); },
  mood: () => draw(), picture: () => draw(),
  busy(b) { busy = b; if (b) b.at = performance.now(); draw(); },
  done(what, good, words) { busy = teaching = hoverName = null; draw(); if (!good || RECORDS.includes(what) || what == 'private' || what == 'group') say(words); },
};
