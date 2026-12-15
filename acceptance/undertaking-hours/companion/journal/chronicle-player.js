'use strict';
const $ = (id) => document.getElementById(id);
const data = JSON.parse($('content').textContent);
const pictures = JSON.parse($('pictures').textContent);
const books = JSON.parse($('books').textContent);
const { routes, choices, features } = data;
const tabs = { journey: 'Journeys', choice: 'Decisions', feature: 'Features' };
const starts = { journey: 'depths-check', choice: '0', feature: 'ONO-212' };
const groups = {
  journey: ['Start', 'Mines', 'House', 'City', 'Civic', 'Appeals', 'Bell', 'Stag', 'Moth', 'Summit'],
  feature: ['House', 'Mines', 'Trade', 'Stories', 'Books', 'Platform', 'Tests'],
};
const model = {
  journey: routes,
  choice: Object.fromEntries(
    choices.map((c, i) => [String(i), { ...c, group: routes[c.parent].group, id: String(i) }])
  ),
  feature: features,
};
const names = { journey: 'Journey', choice: 'Decision', feature: 'Feature' };
const el = (s) =>
  String(s ?? '').replace(
    /[&<>"']/g,
    (x) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[x]
  );
const img = (x) => 'data:image/png;base64,' + pictures[x];
const grade = (x) => ['', '¼', '½', '¾'][x] ?? '';
const when = (v) => v.shift + grade(v.quarter);
const money = (v) => '$' + v.toLocaleString('en-US');
const shot = (r, id) => r.captures.find((x) => x.id === (id || r.frame));
const snap = (r, id, cl = '') =>
  `<img class="${cl}" width="160" height="144" alt="${el(r.title)} · ${el(shot(r, id).label)}" src="${img(shot(r, id).png)}">`;
const getChoice = (id) =>
  choices.findIndex((q) => q.parent === id || q.a.stage === id || q.b.stage === id);
const navLink = (type, id, label, cl = 'plain') =>
  `<button class="${cl}" data-go="${type}/${el(id)}">${el(label)}</button>`;
const pathButton = (id, prefix) => {
  const r = routes[id];
  return `<button data-go="journey/${id}">${snap(r)}<span><b>${el(prefix)} · ${when(r.state)}</b>${el(r.title)}</span></button>`;
};
const chip = (id) => `<button data-go="feature/${id}"><b>${id}</b> ${el(features[id].short)}</button>`;
const dirs = Object.keys(tabs);
let mode = 'journey',
  id = starts.journey,
  frame = 0,
  queue = [],
  historyLog = [],
  bookPlayer = null;
const position = {},
  state = {};
for (const key of dirs) state[key] = { q: '', filter: '', id: starts[key], offset: 0 };
function entry(type, key) {
  const x = model[type][key];
  if (type === 'journey')
    return {
      label: x.title,
      meta: `${x.group} · Shift ${when(routes[x.parent || 'deed'].state)}`,
      r: x,
      terms: [x.id, x.blurb, ...x.features.map((f) => features[f].short)],
    };
  if (type === 'feature')
    return {
      label: x.short,
      meta: `${x.id} · ${x.group}`,
      r: routes[x.routes[0]],
      terms: [x.id, x.title, x.brief, x.finding],
    };
  return {
    label: x.title,
    meta: `${x.group} · Shift ${when(routes[x.parent].state)}`,
    r: routes[x.a.stage],
    view: x.a.frame,
    terms: [x.intro, x.a.label, x.b.label, x.a.outcome, x.b.outcome],
  };
}
const searchKey = (value) =>
  value
    .normalize('NFKD')
    .replace(/[^\p{L}\p{N}]/gu, '')
    .toLowerCase();
function filtered() {
  const sel = state[mode],
    target = searchKey(sel.q);
  return Object.keys(model[mode]).filter((key) => {
    const s = model[mode][key];
    if (sel.filter && s.group !== sel.filter) return false;
    const e = entry(mode, key);
    return !target || searchKey([e.label, e.meta, ...e.terms].join(' ')).includes(target);
  });
}
function sidebar(reveal = true) {
  const sel = state[mode];
  $('find').placeholder = 'Search ' + tabs[mode].toLowerCase();
  $('find').value = sel.q;
  $('group').innerHTML =
    '<option value="">All subjects</option>' +
    (groups[mode] || groups.journey)
      .filter((name) => Object.values(model[mode]).some((item) => item.group === name))
      .map((name) => `<option>${name}</option>`)
      .join('');
  $('group').value = sel.filter;
  queue = filtered();
  $('count').textContent = queue.length + ' / ' + Object.keys(model[mode]).length;
  $('list').innerHTML =
    queue
      .map((k) => {
        const x = entry(mode, k);
        return `<button data-go="${mode}/${k}" class="entry" ${k === id ? 'aria-current="true"' : ''}>${snap(x.r, x.view)}<span><span class="minor">${el(x.meta)}</span><b>${el(x.label)}</b></span></button>`;
      })
      .join('') ||
    '<div class="empty">No matches. <button class="plain" data-action="clear">Clear filters</button></div>';
  $('list').scrollTop = sel.offset;
  if (reveal) {
    const active = $('list').querySelector('[aria-current]');
    if (active) {
      const list = $('list'),
        a = active.getBoundingClientRect(),
        b = list.getBoundingClientRect();
      if (a.y < b.top || a.bottom > b.bottom) list.scrollTop += a.y - b.y - (b.height - a.height) / 2;
    }
  }
  const i = queue.indexOf(id);
  $('folio').textContent =
    names[mode] + (i >= 0 ? ` ${String(i + 1).padStart(2, '0')} / ${queue.length}` : '');
  document.querySelector('[data-action=prev]').disabled = i <= 0;
  document.querySelector('[data-action=next]').disabled = i < 0 || i + 1 >= queue.length;
  $('back').disabled = !historyLog.length;
  document.querySelectorAll('[data-mode]').forEach((b) => {
    if (b.dataset.mode === mode) b.setAttribute('aria-current', 'page');
    else b.removeAttribute('aria-current');
  });
}
function changeFilter() {
  const s = state[mode];
  s.q = $('find').value;
  s.filter = $('group').value;
  s.offset = 0;
  sidebar(false);
}
$('find').addEventListener('input', changeFilter);
$('group').addEventListener('change', changeFilter);
$('find').addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && queue.length) {
    open(mode, queue[0]);
    $('page').focus({ preventScroll: true });
  }
});
function showFrame(i) {
  const r = routes[id],
    max = r.captures.length - 1;
  frame = Math.max(0, Math.min(i, max));
  position[id] = frame;
  const c = r.captures[frame];
  $('lcd').src = img(c.png);
  $('lcd').alt = r.title + ' · ' + c.label;
  $('slide').value = frame;
  $('stepL').disabled = frame === 0;
  $('stepR').disabled = frame === max;
  $('counter').textContent = `${frame + 1} / ${max + 1}`;
  $('cap').textContent = c.label;
  const first = frame ? r.captures[frame - 1].frame : 0;
  const input = r.keys.filter(([at]) => at >= first && at < c.frame);
  const grouped = [];
  for (const [at, key] of input) {
    const last = grouped.at(-1);
    if (last && last.key === key && at - last.last < 23) {
      last.n++;
      last.last = at;
    } else grouped.push({ key, last: at, n: 1 });
  }
  const keys = {
    a: 'Z',
    b: 'X',
    up: '↑',
    down: '↓',
    left: '←',
    right: '→',
    start: 'Enter',
    select: 'Shift',
  };
  $('keyPath').innerHTML =
    grouped.map((g) => `<kbd>${keys[g.key]}${g.n > 1 ? ' × ' + g.n : ''}</kbd>`).join(' ') ||
    '<span>No buttons pressed.</span>';
  $('pathStart').textContent = frame ? 'After ' + r.captures[frame - 1].label : 'From power on';
  $('jump').setAttribute('aria-label', 'Play this screen · ' + c.label);
  $('at').textContent = 'Frame ' + c.frame.toLocaleString('en-US');
  $('exact').textContent =
    c.offset === 0
      ? 'Both emulators matched on this frame.'
      : 'The matching browser screen was one frame ' + (c.offset > 0 ? 'later.' : 'earlier.');
  $('words').hidden = !c.lines.length;
  $('words').querySelector('ul').innerHTML = c.lines.map((w) => `<li>${el(w)}</li>`).join('');
}
function playback(key, caption) {
  const b = routes[key];
  return `<div class="heroButtons"><button class="play" data-play="${key}">${el(caption || 'Play from shift ' + when(b.state))}</button><button class="get" data-save="${key}">Starting save ↓</button></div>`;
}
const section = (title, note = '') => `<div class="sectionHead"><h2>${el(title)}</h2>${note}</div>`;
function routePage() {
  const r = routes[id],
    start = routes[r.parent || 'deed'],
    v = r.state,
    k = start.state,
    guide = start.preview;
  let comparison = getChoice(id);
  if (comparison < 0 && r.parent) comparison = getChoice(r.parent);
  const metric = (name, key, fmt = String) => {
    const a = fmt(k[key]),
      b = fmt(v[key]);
    return `<div class="metric"><dt>${name}</dt><dd>${a === b ? b : `${a} <span>→</span> ${b}`}</dd></div>`;
  };
  const special = {
    'depths-check':
      'Take command, tap Right once and hold Down to depth 24. Use Shift to select Zoom to 3×. Wait in the field for about 20 seconds.',
    gallery:
      'Use the mine plan to inspect Shaw’s fuel order. The first paid step depends on the ground she finds.',
    'market-exchange':
      'Trade → Exchange and College → Trade at the Exchange → Glass. Choose First to sell, then Right once.',
    'market-express':
      'Works → Rail and roads → Consignment Office → Eberl → Express. Read the fee and the quarter of arrival.',
    'market-visit':
      'The visit begins before the railway and Glass purchase. Follow the frames to see the Express offer.',
    deed: 'The opening screens show the new deed. The playable copy begins after the repair.',
  };
  const how =
    special[id] ||
    guide?.route ||
    'Resume the House to start here. Use the arrows below the picture to follow the recorded decisions.';
  $('page').innerHTML = `<div class="journey">
 <section class="scene" aria-label="Recorded screens">
  <div class="screen"><img id="lcd" width="160" height="144" alt=""></div>
  <div class="slider"><button id="stepL" data-action="less" aria-label="Previous screen">←</button><input type="range" id="slide" min="0" max="${r.captures.length - 1}" aria-label="Recorded screen"><button id="stepR" data-action="more" aria-label="Next screen">→</button><span class="pos" id="counter"></span></div>
  <div class="metaRow"><b id="cap" aria-live="polite"></b><span class="meta" id="at"></span></div>
  <div class="playMoment"><button id="jump" class="moment" data-action="jump">Play this screen</button>
  <details id="replayKeys"><summary>Recorded keys</summary><p id="pathStart"></p><div id="keyPath"></div><p>The keys are in order. Timing and waits vary. Play this screen repeats the recorded inputs.</p></details></div>
  <details class="frameText" id="words"><summary>Read screen text</summary><ul></ul></details>
 </section>
 <section class="narrative">
  <p class="kicker">${el(r.group)}  /  Shift ${when(k)}</p>
  <h1>${el(r.title)}</h1>
  <p class="lead">${el(r.blurb)}</p>
  ${playback(start.id, r.parent ? null : 'Play the first pit')}
  <p class="instruction">${el(how)}</p>
  <dl class="totals">
   <div class="metric"><dt>Recorded shift</dt><dd>${when(k)}${when(k) === when(v) ? '' : ` <span>→</span> ${when(v)}`}</dd></div>
   ${metric('House cash', 'cash', money)}
   ${k.clock || v.clock ? metric('Crisis time', 'clock') : metric('Ore extracted', 'extracted')}
   ${k.debt || v.debt ? metric('Debt', 'debt', money) : metric('Goods made', 'crafted')}
  </dl>
  <p class="hint">The ledger covers the recorded visit. Play this screen takes you to the picture. You play a fresh copy.</p>
  ${comparison >= 0 ? `<div class="sourceLinks">${navLink('choice', String(comparison), 'Compare both choices →')}</div>` : ''}
 </section></div>
 ${section('The signed journals', `<span class="meta">${r.pad.toLocaleString('en-US')} presses</span>`)}
 <div class="lineage">
 ${r.parent ? pathButton(r.parent, 'From') : ''}
 ${r.children.map((key) => pathButton(key, 'Then')).join('')}
 ${!r.children.length && !r.ending && r.book !== start.book ? `<button data-play="${r.id}"><span><b>After this visit</b>Play the next shift</span></button>` : ''}
 ${r.ending ? `<button data-go="journey/${r.parent}"><span><b>End of this path</b>${el(r.ending)} · Try another answer</span></button>` : ''}
 </div>
 ${section('Connected features', `<span class="meta">${r.features.length} packets</span>`)}
 <div class="linkset">${r.features.map(chip).join('')}</div>
 <details class="detail"><summary>Replay evidence</summary><p class="instruction" id="exact"></p><p class="instruction">This visit lasted ${r.frames.toLocaleString('en-US')} LCD frames. The campaign data came from PyBoy and the same inputs were replayed in Chromium. Reading a screenshot never changes your game.</p><p class="instruction">Journal at the end of the recording · ${r.book.slice(0, 16)}</p></details>`;
  $('slide').oninput = (e) => showFrame(Number(e.target.value));
  showFrame(position[id] ?? r.captures.findIndex((c) => c.id === r.frame));
}
function choicePage() {
  const c = model.choice[id],
    start = routes[c.parent];
  const option = (
    x,
    num
  ) => `<div class="option"><div class="splitcap">Choice ${num}</div><h2>${el(x.label)}</h2>
 ${snap(routes[x.stage], x.frame, 'smallShot')}<p>${el(x.outcome)}</p><div class="takeChoice"><button class="moment" data-stop="${x.stage}/${x.meet}">Play at the decision</button>${navLink('journey', x.stage, 'Follow this outcome →')}</div></div>`;
  $('page').innerHTML = `<section class="chapter">
 <p class="kicker">Same starting journal  /  Shift ${when(start.state)}</p>
 <h1>${el(c.title)}</h1><p class="lead">${el(c.intro)}</p>
 ${playback(start.id, 'Try the decision')}
 <div class="duel">${option(c.a, 'A')}${option(c.b, 'B')}</div>
 <p class="note">${el(c.note)}</p>
 ${section('Before the choice')}<div class="lineage">${pathButton(c.parent, 'Starting book')}</div>
 ${section('Connected features')}<div class="linkset">${[...new Set([start, ...[c.a, c.b].map((v) => routes[v.stage])].flatMap((v) => v.features))].map(chip).join('')}</div>
 </section>`;
}
function featurePage() {
  const f = features[id],
    r = routes[f.routes[0]];
  const frameHint = { 'ONO-212': 'patent-9', 'ONO-214': 'patent-11', 'ONO-236': 'veteran' }[id];
  const view = r.captures.some((c) => c.id === frameHint) ? frameHint : r.frame;
  const stack = (title, keys) =>
    keys.length
      ? section(title, `<span class="meta">${keys.length} direct</span>`) +
        `<div class="linkset">${keys.map(chip).join('')}</div>`
      : '';
  $('page').innerHTML =
    `<div class="featureTop"><div><p class="kicker">${f.id} · ${el(f.group)} · Completed</p><h1>${el(f.title)}</h1>
 <p class="lead">${el(f.finding)}</p>
 <div class="sourceLinks"><button class="plain" data-source="${el(f.packet)}">Feature packet ↗</button><button class="plain" data-source="${el(f.evidence)}">Original evidence ↗</button></div>
 <details class="detail"><summary>Acceptance criteria</summary><ul>${f.checks.map((c) => `<li>${el(c)}</li>`).join('')}</ul></details></div>
 <div>${snap(r, view, 'smallShot')}${navLink('journey', r.id, r.title + ' →')}</div>
 </div>
 ${section('Explore in play')}<div class="lineage">${f.routes.map((n) => pathButton(n, routes[n].group)).join('')}</div>
 <p class="hint" style="margin-top:12px">These are related moments in play. The evidence link records the specific test, build and any controlled setup.</p>
 ${stack('Depends on', f.requires)}
 ${stack('Supports', f.enables)}
 <p class="hint" style="margin-top:22px">The links show the immediate dependencies inside the 69-feature Hours build. This feature joined in revision ${f.rev}. The packet and the evidence open here. Press B to return.</p>`;
}
function open(next, key, remember = true, fromList = false) {
  if (!model[next] || !Object.hasOwn(model[next], key)) return;
  if ($('index').offsetHeight) state[mode].offset = $('list').scrollTop;
  if (remember && (mode !== next || id !== key))
    historyLog.push({
      mode,
      id,
      top: $('reading').scrollTop,
      filterState: { ...state[mode] },
      frame,
      expanded: [...$('page').querySelectorAll('details')].map((d) => d.open),
    });
  mode = next;
  id = key;
  state[mode].id = id;
  if (!filtered().includes(id)) {
    state[mode].filter = '';
    state[mode].q = '';
  }
  document.body.classList.remove('showIndex');
  sidebar(!fromList);
  if (mode === 'journey') routePage();
  else if (mode === 'choice') choicePage();
  else featurePage();
  $('reading').scrollTop = 0;
  document.title = model[mode][id].title + ' · Undertaking';
}
function rewind() {
  const s = historyLog.pop();
  if (!s) return;
  state[s.mode] = s.filterState;
  open(s.mode, s.id, false);
  if (s.mode === 'journey') showFrame(s.frame);
  $('page')
    .querySelectorAll('details')
    .forEach((d, i) => (d.open = !!s.expanded[i]));
  $('reading').scrollTop = s.top;
}
function jump(n, capture) {
  const r = routes[n],
    c = shot(r, capture);
  const scene = {
    stop: c.frame + c.offset,
    pad: r.keys.filter(([at]) => at < c.frame),
    image: img(c.png),
  };
  play(r.parent || 'deed', { title: r.title + ' · ' + c.label, scene, slug: n, fresh: !r.parent });
}
function play(n, pick = null) {
  const r = routes[n],
    host = $('session'),
    fr = document.createElement('iframe');
  $('sessionTitle').textContent =
    pick?.title || 'Shift ' + when(r.state) + ' · ' + (r.preview?.title || r.title);
  document.querySelector('.sessionTip').innerHTML = pick
    ? 'The cartridge replays the recorded inputs. Choose <b>Take over</b> when the screen matches. Save and export before closing.'
    : 'Press <b>Z</b> on the title, then choose <b>Resume the House</b>. Save and export before closing to keep your branch.';
  fr.title = 'House of Hours · playable copy';
  fr.setAttribute('sandbox', 'allow-scripts allow-downloads');
  fr.setAttribute('allow', 'gamepad *');
  fr.addEventListener(
    'load',
    () => {
      if (host.open) fr.focus();
    },
    { once: true }
  );
  bookPlayer ??= JSON.parse($('player').textContent);
  fr.srcdoc = bookPlayer.replace('FIELD_BOOK_ENTRY', () =>
    JSON.stringify({
      id: pick?.slug || n,
      battery: pick?.fresh ? null : books[r.book],
      scene: pick?.scene,
    })
  );
  $('game').replaceChildren(fr);
  host.showModal();
  $('sessionTitle').focus();
}
$('session').addEventListener('close', () => $('game').replaceChildren());
function save(n) {
  const a = document.createElement('a');
  a.download = 'undertaking-' + n + '.sav';
  a.href = 'data:application/octet-stream;base64,' + books[routes[n].book];
  a.click();
}
function about() {
  $('story').innerHTML = `<p class="kicker">House of Hours · 51A7</p>
 <p>The recorded House began with a broken lift at Nine Bells. Each journey follows one branch of the same deed. Browse the original cartridge screens, compare eleven pairs of decisions, or choose a feature to find its dependencies and test evidence.</p>
 <h3>Start a visit</h3><p>Pick a journey and press <b>Play from shift</b>. Each visit loads an independent copy of its starting journal. The founding visit begins just after the lift repair. At the title, press <kbd>Z</kbd> and choose <b>Resume the House</b>.</p>
 <p>Use the arrows. <kbd>Z</kbd> is A and <kbd>X</kbd> is B. <kbd>Shift</kbd> opens your Cabinet or Mine Command. <kbd>Enter</kbd> opens the journal or pauses a mine. Press <kbd>Z + X</kbd> together to change zoom or fold a map.</p>
 <h3>Play from any screen</h3><p>Use the arrows below the picture to choose a moment. <b>Play this screen</b> repeats the controller inputs in a temporary copy and pauses when the live display matches. Select <b>Take over</b> to play. Long visits take a little longer to load. A receipt shows a choice already made, so move back one picture to try a different answer.</p>
 <p>Each side in Decisions has a <b>Play at the decision</b> button. It puts you at the offer or trial with the original funds, gear and witnesses. You can still change your mind.</p>
 <h3>Keep your own branch</h3><p>In the House books, press Enter and choose <b>Save to cartridge</b>. Use the book icon to export a visit save before closing. Reopening begins from the original. Each Starting save link downloads the original 8 KiB starting image.</p>
 <h3>Explore the records</h3><p>In this journal, Left and Right browse screens. Up and Down choose the preceding or following entry. Use Back or <kbd>B</kbd> to retrace. The hundred journeys contain 1,017 native screens, 67 distinct battery images and all four endings. The 69 feature entries have 333 internal dependencies.</p>
 <p>Every journey includes the cartridge and a copy of the game record. In Features you can read the original packets and evidence offline. Some records describe earlier cartridges or controlled tests. Paths in the reports refer to the development project.</p>
 <div class="sourceLinks"><button class="plain" data-source="${el(data.review)}">Commission index ↗</button><button class="plain" data-source="${el(data.proof)}">Cartridge checks ↗</button></div>
 <p class="hash">ROM SHA-256<br>${data.rom}</p>`;
  $('guide').showModal();
}
function closeList() {
  state[mode].offset = $('list').scrollTop;
  document.body.classList.remove('showIndex');
  document.querySelector('[data-action=index]').focus({ preventScroll: true });
}
function adj(n) {
  const j = queue.indexOf(id);
  if (j >= 0 && queue[j + n]) open(mode, queue[j + n]);
}
document.addEventListener('click', (event) => {
  const b = event.target.closest('button');
  if (!b) return;
  if (b.dataset.go) {
    const [type, key] = b.dataset.go.split('/');
    open(type, key, true, b.classList.contains('entry'));
    return;
  }
  if (b.dataset.mode) {
    const type = b.dataset.mode;
    open(type, state[type].id);
    return;
  }
  if (b.dataset.stop) {
    jump(...b.dataset.stop.split('/'));
    return;
  }
  if (b.dataset.play) {
    play(b.dataset.play);
    return;
  }
  if (b.dataset.save) {
    save(b.dataset.save);
    return;
  }
  switch (b.dataset.action) {
    case 'jump':
      jump(id, routes[id].captures[frame].id);
      break;
    case 'about':
      about();
      break;
    case 'clear':
      $('find').value = $('group').value = '';
      changeFilter();
      break;
    case 'index':
      document.body.classList.add('showIndex');
      sidebar();
      $('find').focus();
      break;
    case 'closelist':
      closeList();
      break;
    case 'back':
      rewind();
      break;
    case 'more':
      showFrame(frame + 1);
      break;
    case 'less':
      showFrame(frame - 1);
      break;
    case 'next':
      adj(1);
      break;
    case 'prev':
      adj(-1);
      break;
  }
});
document.addEventListener('keydown', (e) => {
  if (document.querySelector('dialog[open]') || e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key === 'Escape' && document.body.classList.contains('showIndex')) {
    closeList();
    return;
  }
  if (e.target.closest('input,select,summary')) return;
  if (e.key === 'ArrowLeft' && mode === 'journey') showFrame(frame - 1);
  else if (e.key === 'ArrowRight' && mode === 'journey') showFrame(frame + 1);
  else if (e.key === 'ArrowUp') adj(-1);
  else if (e.key === 'ArrowDown') adj(1);
  else if (e.key.toLowerCase() === 'b') rewind();
  else return;
  e.preventDefault();
});
// An offline link may point directly to a feature or decision. It never
// starts playback or opens a file for the reader.
function followLink() {
  const [type, key, capture] = location.hash.slice(1).split('/');
  if (!dirs.includes(type) || !Object.hasOwn(model[type], key)) return;
  open(type, key);
  if (type === 'journey' && capture) {
    const i = routes[key].captures.findIndex((c) => c.id === capture);
    if (i >= 0) showFrame(i);
  }
}
open(mode, id, false);
addEventListener('hashchange', followLink);
followLink();
