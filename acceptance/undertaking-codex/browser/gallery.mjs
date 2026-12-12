#!/usr/bin/env node
// ONO-096. Pack only the public title crawl, without a ROM or an emulator.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { parseArgs } from 'node:util';

const { values: args } = parseArgs({ options: {
  manifest: { type: 'string' }, public: { type: 'string' }, out: { type: 'string' },
} });
if (!args.manifest || !args.public || !args.out) {
  throw Error('Usage: node gallery.mjs --manifest codex.json --public /path/to/public --out Field-Codex.html');
}
const sha = data => createHash('sha256').update(data).digest('hex');
const manifest = readFileSync(args.manifest);
const index = readFileSync(join(args.public, 'index.json'));
const tape = readFileSync(join(args.public, 'pad.json'));
const { records, leaves } = JSON.parse(manifest);
const { screens } = JSON.parse(index);
const { captures, rom_sha256: rom } = JSON.parse(tape);
const digest = sha(manifest);
assert.match(rom, /^[a-f0-9]{64}$/);
const coverage = join(args.public, '..', 'coverage.json');
if (existsSync(coverage)) {
  const evidence = JSON.parse(readFileSync(coverage));
  assert.equal(evidence.rom_sha256, rom, 'Different ROM in coverage report');
  assert.equal(evidence.manifest_sha256, digest, 'Different Codex in coverage report');
}
const report = join(args.public, 'result.json');
if (existsSync(report)) {
  const result = JSON.parse(readFileSync(report));
  assert.equal(result.rom_sha256, rom);
  assert.equal(result.index_sha256, sha(index));
  assert.equal(result.pad_sha256, sha(tape));
}

function capture(record, page, i) {
  const name = record.key + '-' + (i + 1);
  const proof = screens[name], frame = captures[name];
  assert(proof && frame, 'Missing public capture ' + name);
  assert.equal(proof.known, false, 'Revealed text in ' + name);
  assert.deepEqual([proof.id, proof.key, proof.leaf, proof.focus, proof.template],
                   [record.id, record.key, i, 0, page.template], 'Wrong page ' + name);
  assert.deepEqual([proof.art.art, proof.art.plate], [page.art, page.plate], 'Wrong art ' + name);
  const png = readFileSync(join(args.public, name + '.png'));
  assert.equal(sha(png), frame.sha256, 'Changed capture ' + name);
  assert.equal(png.readBigUInt64BE(0), 0x89504e470d0a1a0an, name);
  assert.equal(png.readUInt32BE(16), 160, name);
  assert.equal(png.readUInt32BE(20), 144, name);
  return { image: 'data:image/png;base64,' + png.toString('base64'), frame: frame.frame };
}

// Whitelist public text fields. Never serialize the conditional bodies,
// journal metadata, private variants or the crawl's extra stress frames.
let links = 0;
const clean = s => s.replace(/\s+/g, ' ').trim();
const pages = [];
const topics = records.map((r, id) => {
  assert.equal(r.id, id);
  assert.match(r.key, /^[a-zA-Z0-9_]+$/);
  assert(['contents', 'ranges', 'index', 'section', 'article'].includes(r.kind));
  if (r.kind === 'article') assert.equal(r.visibility, 'public', r.key);
  assert(r.pages.length > 0);
  const offset = pages.length;
  r.pages.forEach((p, i) => {
    const choices = p.runs.filter(t => t.role === 'item' || t.role === 'link');
    assert.equal(choices.length, p.targets.length, r.key);
    links += choices.length;
    const body = [];
    let row = -2;
    for (const run of p.runs.filter(t => t.role === 'body')) {
      const line = run.text.trim().replace(/\s{3,}/g, '\u2003');
      if (run.row > row + 1) body.push(line);
      else body[body.length - 1] += '\n' + line;
      row = run.row;
    }
    pages.push({
      id, i, body,
      labels: p.runs.filter(t => t.role === 'caption').map(t => clean(t.text)),
      links: choices.map((t, n) => {
        assert(records[p.targets[n]], 'Broken link in ' + r.key);
        return [clean(t.text), p.targets[n]];
      }),
      ...capture(r, p, i),
    });
  });
  return { id, key: r.key, kind: r.kind, home: r.home, title: clean(r.title),
           aliases: (r.aliases || []).map(clean), offset, length: r.pages.length };
});
assert.equal(pages.length, leaves);
const ids = Object.fromEntries(topics.map(t => [t.key, t.id]));
assert.equal(Object.keys(ids).length, topics.length);
assert.equal(ids.contents, 0);
assert.equal(ids.ranges, 1);
const subjects = topics.filter(t => t.kind === 'section');
const entries = topics.filter(t => t.kind === 'article');
const order = [0];
for (const subject of subjects) {
  order.push(subject.id, ...entries.filter(t => t.home === subject.key).map(t => t.id));
}
order.push(1, ...topics.filter(t => t.kind === 'index').map(t => t.id));
assert.equal(new Set(order).size, topics.length, 'Missing subject');
const data = { rom, digest, topics, pages, order };


function browse(book) {
  'use strict';
  const $ = id => document.getElementById(id);
  const { pages, topics, order } = book;
  const byKey = key => topics.find(t => t.key === key);
  const all = order.flatMap(id => {
    const t = topics[id];
    return Array.from({ length:t.length }, (_, i) => t.offset + i);
  });
  const articles = topics.filter(t => t.kind === 'article');
  const subjects = topics.filter(t => t.kind === 'section');
  const primary = id => topics[id].offset;
  const name = p => topics[p.id].key + '-' + (p.i + 1) + '.png';
  const add = (parent, tag, text, cls) => {
    const element = document.createElement(tag);
    if (text) element.textContent = text;
    if (cls) element.className = cls;
    parent.append(element);
    return element;
  };
  const option = (parent, text, click, cls) => {
    const button = add(parent, 'button', '', cls);
    add(button, 'span', text);
    button.onclick = click;
    return button;
  };
  const pad = n => String(n).padStart(2, '0');
  $('rom').textContent = book.rom.slice(0, 8);
  $('rom').title = book.rom;
  $('count').textContent = pages.length;
  $('subjects').add(new Option('Subjects', ''));
  for (const t of subjects) $('subjects').add(new Option(t.title, t.id));
  $('subjects').onchange = e => {
    if (e.target.value) visit(primary(Number(e.target.value)));
    e.target.value = '';
  };

  // A bookmark identifies the complete screenshot, including the leaf.
  // Use fragment history so the browser's own Back button works offline.
  const fromHash = () => {
    const [key, n] = location.hash.slice(1).split('/');
    const t = byKey(key);
    return t && Number.isInteger(+n) && +n >= 1 && +n <= t.length ? t.offset + +n - 1 : 0;
  };
  const trail = [fromHash()], focus = [];
  let cursor = 0, current = -1, native = false, useHistory = true;
  function remember(initial) {
    const p = pages[trail[cursor]];
    const hash = '#' + topics[p.id].key + '/' + (p.i + 1);
    try {
      if (initial) history.replaceState({ entry:cursor }, '', hash);
      else if (useHistory) history.pushState({ entry:cursor }, '', hash);
    } catch { useHistory = false; } // Some local viewers disallow history writes.
  }
  function visit(n) {
    if (n === current || !pages[n]) return;
    focus[cursor] = [...$('links').children].indexOf(document.activeElement);
    focus.length = cursor + 1;
    trail.splice(++cursor, Infinity, n);
    remember(false);
    render();
  }
  function step(delta) {
    if (trail[cursor + delta] === undefined) return;
    if (useHistory) history.go(delta);
    else { cursor += delta; render(true); }
  }
  window.onpopstate = event => {
    const n = event.state?.entry;
    if (useHistory && Number.isInteger(n) && trail[n] !== undefined) {
      cursor = n;
      render(true);
    }
  };
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  $('back').onclick = () => step(-1);
  $('forward').onclick = () => step(1);
  $('contents').onclick = () => visit(0);
  $('az').onclick = () => visit(primary(1));
  const turn = dir => visit(all[all.indexOf(current) + dir]);
  $('prev').onclick = () => turn(-1);
  $('next').onclick = () => turn(1);

  function size() {
    const space = $('stage').clientWidth - (innerWidth < 356 ? 0 : 28);
    const wide = innerWidth >= 880;
    const fit = Math.max(1, Math.min(5, Math.floor(space / 160),
      Math.max(2, Math.floor((innerHeight - (wide ? 202 : 92)) / 144))));
    const scale = native ? 1 : fit;
    $('screen').width = scale * 160;
    $('screen').height = scale * 144;
    $('native').setAttribute('aria-pressed', String(native));
    $('fit').setAttribute('aria-pressed', String(!native));
    $('fit').textContent = 'Fit ' + fit + '×';
    $('picture').title = native ? 'Fit to screen' : 'Original size';
    $('picture').classList.toggle('small', native);
  }
  function zoom(value) { native = value; size(); }
  $('native').onclick = () => zoom(true);
  $('fit').onclick = () => zoom(false);
  $('picture').onclick = () => zoom(!native);
  new ResizeObserver(size).observe($('stage'));
  window.addEventListener('resize', size);

  // This strip uses the same full, one-to-one captures as the main reader.
  function shelf(t, subject) {
    const featured = ['ore_route','creatures','steward','travel_time','bank','steam','underground','reserve'];
    const entries = subject ? articles.filter(a => a.home === subject.key)
                            : featured.map(byKey).filter(Boolean);
    $('shelf-title').textContent = subject ? subject.title : 'Illustrated entries';
    const strip = $('strip');
    if (strip.dataset.key !== (subject?.key || 'featured')) {
      strip.dataset.key = subject?.key || 'featured';
      strip.replaceChildren();
      for (const a of entries) {
        const card = option(strip, a.title, () => visit(a.offset), 'thumb');
        card.dataset.id = a.id;
        const image = add(card, 'img');
        image.width = 160;
        image.height = 144;
        image.alt = '';
        image.src = pages[a.offset].image;
      }
      strip.scrollLeft = 0;
    }
    for (const card of strip.children) {
      const selected = Number(card.dataset.id) === t.id;
      card.setAttribute('aria-current', String(selected));
      if (selected) strip.scrollLeft = card.offsetLeft - 8;
    }
    updateArrows();
  }
  function updateArrows() {
    const strip = $('strip');
    $('earlier').disabled = strip.scrollLeft <= 1;
    $('later').disabled = strip.scrollLeft + strip.clientWidth >= strip.scrollWidth - 1;
  }
  function scrollCards(by) {
    const strip = $('strip');
    strip.scrollBy({ left:by * Math.max(1, Math.floor(strip.clientWidth / 180)) * 180 });
  }
  $('strip').onscroll = updateArrows;
  new ResizeObserver(updateArrows).observe($('strip'));
  $('earlier').onclick = () => scrollCards(-1);
  $('later').onclick = () => scrollCards(1);

  function render(retrace = false) {
    current = trail[cursor];
    const p = pages[current], t = topics[p.id], no = all.indexOf(current);
    const subject = t.kind === 'section' ? t : byKey(t.home);
    const mode = t.kind === 'contents' ? 'Contents' : t.kind === 'article' ? subject.title :
      t.kind === 'section' ? 'Subject' : 'Directory';
    $('back').disabled = !cursor;
    $('forward').disabled = cursor === trail.length - 1;
    $('prev').disabled = no === 0;
    $('next').disabled = no === all.length - 1;
    $('position').textContent = 'Leaf ' + (no + 1) + ' / ' + all.length;
    const crumb = t.kind === 'article' ? subject : t.kind === 'index' ? topics[1] : null;
    $('parent').hidden = !crumb;
    $('parent').textContent = crumb?.title || '';
    $('parent').onclick = () => visit(crumb.offset);
    $('screen').src = p.image;
    $('screen').alt = [t.title, 'page ' + (p.i + 1) + ' of ' + t.length, ...p.labels].join(', ');
    $('download').href = p.image;
    $('download').download = name(p);
    $('download').title = 'Download ' + name(p);
    $('figure-label').textContent = 'Frame ' + p.frame;
    $('kind').textContent = mode;
    $('title').textContent = t.title;
    document.title = t.title + ' · Undertaking';
    const tabs = $('pages');
    tabs.replaceChildren();
    if (t.length > 1) {
      for (let i = 0; i < t.length; i++) {
        const tab = option(tabs, String(i + 1), () => visit(t.offset + i));
        tab.setAttribute('aria-label', 'Page ' + (i + 1) + ' of ' + t.length);
        tab.setAttribute('aria-current', String(i === p.i));
      }
    }
    const text = $('text');
    text.replaceChildren();
    if (t.kind === 'contents') add(text, 'p', 'Explore ' + articles.length + ' entries across ' + subjects.length + ' subjects, or look up a symptom by name.');
    for (const body of p.body) add(text, 'p', body);
    $('link-title').hidden = t.kind !== 'article';
    const links = $('links');
    links.replaceChildren();
    links.classList.toggle('many', p.links.length > 4);
    links.style.setProperty('--rows', Math.ceil(p.links.length / 2));
    p.links.forEach(([label, id], i) => {
      const button = add(links, 'a', '', 'link');
      add(button, 'span', label);
      button.href = '#' + topics[id].key + '/1';
      button.onclick = event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        visit(primary(id));
      };
      if (t.kind !== 'article') {
        const n = add(button, 'small', pad(i + 1));
        n.setAttribute('aria-hidden', 'true');
      }
    });
    shelf(t, subject);
    size();
    scrollTo(0, 0);
    const origin = retrace && links.children[focus[cursor]];
    if (origin) origin.focus();
    else $('title').focus({ preventScroll:true });
  }

  // Search the exact labels from the A to Z lists, including symptoms
  // whose spelling differs from the destination article's title.
  const normalize = s => s.toLowerCase().replace(/[^a-z0-9+$]+/g, ' ').replace(/\s*\+\s*/g, '+').trim();
  const searchable = [...subjects, ...articles].map(t => {
    const aliases = new Set(t.aliases);
    for (const p of pages) if (topics[p.id].kind === 'index') {
      for (const [label, id] of p.links) if (id === t.id) aliases.add(label);
    }
    const bodies = pages.slice(t.offset, t.offset + t.length).map(p => normalize([...p.labels, ...p.body].join(' ')));
    return { t, names:[t.title, ...aliases], bodies };
  });
  const field = $('query'), results = $('results');
  let selected = -1;
  function highlight(i) {
    if (selected >= 0) results.children[selected]?.removeAttribute('aria-selected');
    selected = i;
    const row = results.children[i];
    if (!row) { field.removeAttribute('aria-activedescendant'); return; }
    row.setAttribute('aria-selected', 'true');
    field.setAttribute('aria-activedescendant', row.id);
    row.scrollIntoView({ block:'nearest' });
  }
  function search() {
    const q = normalize(field.value);
    const hits = [];
    for (const { t, names, bodies } of searchable) {
      let best = 9, matched = '', leaf = 0;
      for (const label of names) {
        const name = normalize(label);
        const rank = !q ? (t.kind === 'section' ? 0 : 9) :
          name === q ? 0 : name.startsWith(q) ? 1 : name.includes(q) ? 2 : 9;
        if (rank < best) { best = rank; matched = label; }
      }
      if (best === 9 && q) {
        const i = bodies.findIndex(s => q.split(' ').every(word => s.includes(word)));
        if (i >= 0) { best = 3; leaf = i; }
      }
      if (best < 9) hits.push({ t, matched, leaf, best });
    }
    hits.sort((a,b) => a.best - b.best);
    results.replaceChildren();
    selected = -1;
    hits.forEach(({ t, matched, leaf }, i) => {
      const b = option(results, t.title, () => { $('find').close(); visit(t.offset + leaf); });
      b.id = 'hit-' + i;
      b.tabIndex = -1;
      b.setAttribute('role', 'option');
      const label = matched && matched !== t.title ? matched : t.kind === 'section' ? 'Subject' : byKey(t.home).title;
      add(b, 'small', label + (leaf ? ' · p.' + (leaf + 1) : ''));
    });
    $('matches').textContent = !q ? 'Subjects' : hits.length ? hits.length + (hits.length === 1 ? ' match' : ' matches') : 'No matches. Try another term.';
    results.scrollTop = 0;
    highlight(hits.length ? 0 : -1);
  }
  function find() {
    field.value = '';
    $('find').showModal();
    search();
    field.focus();
  }
  field.oninput = search;
  field.onkeydown = e => {
    const n = results.childElementCount;
    if (!n) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      highlight((selected + (e.key === 'ArrowDown' ? 1 : -1) + n) % n);
    } else if (e.key === 'Enter') {
      e.preventDefault();
      results.children[selected]?.click();
    }
  };
  $('search').onclick = find;
  $('help').onclick = () => $('keys').showModal();
  for (const dialog of document.querySelectorAll('dialog')) {
    dialog.querySelector('button.close').onclick = () => dialog.close();
  }
  document.addEventListener('keydown', e => {
    if (e.metaKey || e.altKey || e.ctrlKey || document.querySelector('dialog[open]') ||
        e.target.matches('input,select')) return;
    const key = e.key.toLowerCase();
    const links = [...$('links').children], i = links.indexOf(document.activeElement);
    if (key === '/') find();
    else if (key === '?') $('keys').showModal();
    else if (key === 'arrowleft') turn(-1);
    else if (key === 'arrowright') turn(1);
    else if (key === 'arrowup' || key === 'arrowdown') {
      const n = links.length;
      if (n) links[(i < 0 ? (key === 'arrowup' ? n - 1 : 0) : (i + (key === 'arrowup' ? -1 : 1) + n) % n)].focus();
    } else if (key === 'a' || (key === 'enter' && !e.target.matches('button,a'))) links[Math.max(0, i)]?.click();
    else if (key === 'b' || key === 'backspace' || key === 'escape') step(-1);
    else if (key === 'home' || key === 'c') visit(0);
    else if (key === 'z') zoom(!native);
    else return;
    e.preventDefault();
  });
  remember(true);
  render();
}

const shell = String.raw`<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#140e1f">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<title>Field Codex · Undertaking</title>
<style>
* {box-sizing:border-box}
[hidden] {display:none!important}
:root {
  color-scheme:dark;
  --cream:#ffe9bc; --paper:#f9ddbf; --gold:#f0b47b; --mint:#88f3ce;
  --muted:#c5a8a2; --rule:#78514a; --line:#634145; --shadow:#0b0712;
  --serif:Georgia, "Times New Roman", serif;
  --mono:ui-monospace, "SFMono-Regular", "Liberation Mono", monospace;
  background:#130d1b; color:var(--paper); font:16px/1.4 var(--serif);
}
body {
  margin:0; min-height:100vh;
  background:radial-gradient(ellipse at 19% 28%,#45203972,transparent 52%),
    radial-gradient(ellipse at 89% 68%,#1d33355c,transparent 52%),linear-gradient(170deg,#21152c,#160e20 54%,#100b17);
  background-attachment:fixed;
}
button,select,input,a {color:inherit; font:inherit}
button,select,input {background:none; border:none; padding:0}
a,button {display:inline-flex; align-items:center; justify-content:center; gap:8px; text-decoration:none}
a,button,select {cursor:pointer; min-height:42px; touch-action:manipulation}
a:hover,button:hover:enabled,select:hover {color:var(--mint)}
button:disabled {cursor:default; opacity:.34}
button:focus-visible,select:focus-visible,a:focus-visible {outline:2px solid var(--mint); outline-offset:2px}
#title:focus {outline:none}
svg {width:19px; height:19px; stroke:currentColor; fill:none; stroke-width:1.65; stroke-linecap:round; stroke-linejoin:round; flex:none}
h1,h2,p,figure,dl,dd {margin:0; font-weight:400}
img {display:block; image-rendering:pixelated}
main {max-width:1110px; width:calc(100% - 84px); margin:auto}
header,nav,.row,.turn,.brand,.buttons,.tools,.top,footer,.heading,.feature {display:flex; align-items:center}
header,nav,.tools,.top,footer,.heading,.feature {justify-content:space-between}
small,.fine,dt,#kind,#pages,#matches,#position,#figure-label,footer,label,select {
  font:12px/1.45 var(--mono); letter-spacing:.1em; text-transform:uppercase;
}
header {gap:20px; padding:19px 0; border-bottom:1px solid var(--rule)}
.brand {color:var(--cream); font-size:31px; letter-spacing:-.035em; line-height:1}
.mark {width:39px; height:40px; stroke:var(--gold); stroke-width:1.3; margin-right:13px}
.brand small {margin-left:19px; border-left:1px solid var(--rule); padding:4px 0 4px 19px; letter-spacing:.21em; color:var(--gold)}
.buttons {gap:18px; color:var(--cream)}
.box,#search,dialog {border:1px solid var(--rule); background:linear-gradient(#302031,#1b1325); border-radius:4px}
.box {min-width:42px}
.box:hover:enabled,#search:hover {border-color:var(--mint)}
#search {width:264px; padding:0 11px; gap:11px; color:var(--muted); font-size:16px}
#search span {flex:1; text-align:left}
#search svg {color:var(--gold)}
kbd {font:12px/1.3 var(--mono); color:var(--gold); border:1px solid var(--rule); padding:2px 6px; border-radius:3px}
#az {font:15px var(--mono); color:var(--gold)}
#az:hover {color:var(--mint)}
.pick {position:relative; color:var(--cream)}
.pick svg {width:15px; position:absolute; top:12px; right:1px; pointer-events:none}
select {appearance:none; width:100px; padding-right:20px; color:var(--cream)}
option {background:#20172a; color:var(--paper)}
nav {padding:9px 0 7px; border-bottom:1px solid var(--line); gap:14px}
.back svg {width:14px; height:14px}
.back {width:41px}
#back {margin-left:-9px}
#contents {padding-inline:19px 10px; position:relative}
#contents::before {content:""; position:absolute; left:0; height:20px; border-left:1px solid var(--rule)}
#parent::before {content:"/"; color:var(--rule); margin-right:3px}
#parent {color:var(--gold)}
#parent:hover {color:var(--mint)}
#position {color:var(--gold); min-width:134px; text-align:center}
.turn {gap:8px}
.turn button {min-width:42px; color:var(--cream)}
section.reading {display:grid; align-items:center; grid-template-columns:508px minmax(0,1fr);
  gap:clamp(36px,5vw,86px); padding:33px 0 28px}
figure {min-width:0; display:flex; flex-direction:column; align-items:center}
#stage {width:100%; display:grid; justify-items:center}
#picture {
  display:block; position:relative; padding:13px; border:1px solid #a6725d;
  background:#100a19; box-shadow:inset 0 0 0 4px #2a1829,inset 0 0 0 5px #673d42,0 12px 48px #0903139c;
  cursor:zoom-out;
}
#picture.small {cursor:zoom-in}
#picture:hover {border-color:var(--mint)}
#picture::before,#picture::after {
  content:""; position:absolute; inset:-2px auto -2px -2px; width:18px;
  background:linear-gradient(var(--gold),var(--gold)) left top / 100% 3px,
    linear-gradient(var(--gold),var(--gold)) left top / 3px 100%,
    linear-gradient(var(--gold),var(--gold)) left bottom / 100% 3px;
  background-repeat:no-repeat;
  clip-path:polygon(0 0,100% 0,100% 18px,0 18px,0 calc(100% - 18px),100% calc(100% - 18px),100% 100%,0 100%);
}
#picture::after {left:auto;right:-2px;transform:scaleX(-1)}
#screen {background:#100820}
.tools {margin-top:14px; width:100%; max-width:668px; color:var(--muted)}
.tools button {padding:0 14px; border:1px solid var(--line); font:13px var(--mono)}
.tools button:first-child {border-radius:3px 0 0 3px}
.tools button:last-child {border-radius:0 3px 3px 0}
.tools button[aria-pressed=true] {border-color:#679f90; color:var(--mint); background:#19312f}
#download {position:relative; font:12px var(--mono); color:var(--gold); padding:0 2px 0 8px; letter-spacing:.04em}
#download:hover {color:var(--mint)}
#figure-label {font-size:11px; text-transform:none; letter-spacing:.03em; color:var(--muted)}
article {min-width:0; width:100%; max-width:560px}
#kind {color:var(--mint); letter-spacing:.18em; display:flex; align-items:center; gap:11px}
#kind::before {content:""; width:6px; height:6px; background:var(--mint); box-shadow:0 0 8px #63feb4a8; transform:rotate(45deg)}
.heading {gap:12px; flex-wrap:wrap}
#pages {display:flex; gap:4px; flex-wrap:wrap; color:var(--muted)}
#pages button {width:36px; min-height:36px; border:1px solid transparent}
#pages button[aria-current=true] {border-color:#9b6b58; color:var(--cream); background:#422535}
h1 {color:var(--cream); font-size:clamp(38px,4.6vw,65px); line-height:1.03; margin:16px 0 16px;
  letter-spacing:-.045em; text-wrap:balance}
#text {font-size:clamp(18px,1.55vw,22px); text-wrap:pretty; line-height:1.45}
#text p {white-space:pre-line}
#text p + p {margin-top:.68em}
#link-title {color:var(--gold); margin-top:24px}
#links {margin-top:16px; display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); column-gap:22px}
.many {grid-auto-flow:column; grid-template-rows:repeat(var(--rows),auto)}
.link {gap:10px; padding:12px 0; border-top:1px solid var(--line); justify-content:flex-start;
  font-size:clamp(17px,1.4vw,21px); text-align:left; line-height:1.3; min-height:52px; color:var(--cream)}
.link::after {content:""; width:7px; height:7px; flex:none; border:solid var(--gold); border-width:1px 1px 0 0;
  transform:rotate(45deg); margin-left:auto; margin-right:5px}
.link:hover::after {border-color:var(--mint)}
.link small {order:-1; color:var(--gold); font-size:11px}
.feature {gap:10px; border-top:1px solid var(--rule); padding:14px 0 11px}
h2 {font-size:27px; color:var(--cream); letter-spacing:-.025em}
.feature .row {gap:6px}
#strip {position:relative; display:flex; gap:20px; overflow-x:auto; padding:4px; margin:0 -4px;
  scroll-snap-type:x proximity; scrollbar-width:thin; scrollbar-color:var(--rule) transparent}
.thumb {flex:none; flex-direction:column-reverse; width:160px; padding:0 0 10px; gap:10px;
  font-size:17px; text-align:left; justify-content:flex-end; align-items:flex-start; scroll-snap-align:start}
.thumb img {box-shadow:0 0 0 1px var(--line)}
.thumb:hover img,.thumb[aria-current=true] img {box-shadow:0 0 0 1px var(--mint)}
.thumb[aria-current=true] {color:var(--mint)}
footer {margin-top:22px; padding:18px 0 22px; color:var(--muted); border-top:1px solid var(--line); font-size:11px; gap:12px; flex-wrap:wrap}
#rom {color:var(--gold)}
dialog {width:min(510px,94vw); max-height:92vh; max-height:92dvh; color:var(--paper); padding:18px 22px;
  box-shadow:0 15px 80px #060511aa; overscroll-behavior:contain}
dialog::backdrop {background:#0c0617c9}
.close {width:42px}
.top {margin-bottom:10px}
dt {color:var(--gold)}
dl {display:grid; grid-template-columns:auto 1fr; gap:10px 25px; margin:16px 0; align-items:baseline}
#keys p {border-top:1px solid var(--rule); margin-top:22px; padding:16px 0 4px; color:var(--muted)}
#query {width:100%; min-height:46px; font-size:18px; padding:8px 12px; background:#140e1e;
  color:var(--cream); border:1px solid var(--rule); border-radius:3px}
#query:focus {outline:1px solid var(--mint)}
#query::placeholder {color:var(--muted)}
#matches {display:block; padding:18px 0 10px; color:var(--gold)}
#results {max-height:46vh; max-height:46dvh; overflow:auto; scrollbar-width:thin; scrollbar-color:var(--rule) transparent}
#results button {display:flex; width:100%; padding:10px; min-height:46px; justify-content:space-between; gap:15px; font-size:18px; text-align:left}
#results small {letter-spacing:.02em; font-size:12px; text-transform:none; color:var(--muted); text-align:right}
#results button[aria-selected=true],#results button:hover {background:#243336; color:var(--mint)}
@media(min-width:1380px) and (min-height:778px) {
  main {max-width:1250px}
  section.reading {grid-template-columns:668px minmax(0,1fr)}
}
@media(min-width:980px) and (max-width:1050px) {
  #links {column-gap:15px}
}
@media(max-width:1050px) {
  main {width:calc(100% - 54px)}
  .brand small,#figure-label {display:none}
  .buttons {gap:14px}
  section.reading {grid-template-columns:minmax(348px,47%) minmax(0,1fr); gap:38px}
  #text {font-size:18px}
}
@media(max-width:879px) and (orientation:portrait), (max-width:719px) {
  main {width:calc(100% - 36px); max-width:660px}
  section.reading {grid-template-columns:minmax(0,1fr); gap:23px; padding:24px 0}
  article {max-width:none; margin:auto}
  .brand {font-size:25px}
  .mark {width:30px; margin-right:9px}
  header {gap:8px; padding:9px 0}
  .buttons {gap:6px}
  #search {width:42px; padding:0; background:none; color:var(--cream); border:none}
  #search kbd,#search span {display:none}
  #az {min-width:42px; font-size:14px}
  #help {min-width:36px; border:none; background:none}
  nav {gap:6px; padding:5px 0}
  .turn {gap:0}
  #position {font-size:11px; min-width:103px; letter-spacing:.04em}
  #parent {display:none}
  .back {width:36px}
  #contents {padding:0 8px}
  .turn button {min-width:36px}
  h1 {margin:10px 0 14px}
  #pages button {min-height:40px; width:38px}
  #links {column-gap:18px}
  #links:not(.many) {grid-template-columns:1fr}
  .link {gap:7px; font-size:18px}
  .feature {padding:10px 0}
  .tools {margin-top:10px}
  footer {gap:6px; font-size:10px}
}
@media(max-width:530px) {
  .pick {width:42px; height:42px; display:grid; place-items:center}
  .pick select {position:absolute; inset:0; width:100%; opacity:0}
  .pick svg {top:10px; right:10px; width:22px; height:22px}
  .pick:focus-within {outline:2px solid var(--mint)}
  .pick .desktop {display:none}
  #links.many .link {font-size:16px}
}
@media(min-width:531px) {.pick .mobile {display:none}}
@media(max-width:393px) {
  main {width:calc(100% - 24px)}
  .brand {font-size:22px}
  .mark {width:24px;margin-right:6px}
  .buttons {gap:1px}
  #contents {font-size:15px}
  #strip {gap:16px}
}
@media(max-width:355px) {
  .mark,#picture::before,#picture::after {display:none}
  #stage {width:100vw}
  #picture {border:none; padding:0}
  #picture img {max-width:none}
  .back {width:30px}
  #position {min-width:87px; font-size:10px; letter-spacing:0}
  #links.many {grid-template-columns:1fr;grid-auto-flow:row}
  .tools button {padding-inline:10px}
  #help {min-width:30px}
  .turn button {min-width:32px}
}
@media(min-width:720px) and (max-width:879px) and (orientation:landscape) {
  #search {width:204px}
  #search kbd {display:none}
  main {width:calc(100% - 40px)}
  #links {grid-template-columns:1fr;grid-auto-flow:row}
  section.reading {align-items:start; gap:25px}
  #kind {letter-spacing:.08em}
}
@media(orientation:landscape) and (min-width:540px) and (max-height:495px) {
  main {display:grid; grid-template-columns:minmax(0,1fr) auto; column-gap:13px}
  main>section,footer {grid-column:1/-1; min-width:0}
  header,nav {padding:5px 0; gap:6px}
  .brand {font-size:21px}
  .mark {width:27px; margin-right:6px}
  .brand small,#search kbd,#search span,#parent,.pick .desktop {display:none}
  .buttons,.turn {gap:2px}
  #search,#help,#az,.turn button,.back {width:36px; min-width:36px; padding:0; border:none; background:none}
  .pick {width:36px; height:42px; display:grid; place-items:center}
  .pick select {position:absolute; inset:0; width:100%; opacity:0}
  .pick svg.mobile {display:block; top:11px; right:8px; width:20px; height:20px}
  .pick:focus-within {outline:2px solid var(--mint)}
  #position {font-size:11px; min-width:102px; letter-spacing:.03em}
  #contents {padding-inline:7px}
  section.reading {align-items:start; padding:11px 0 15px}
  .tools {max-width:348px}
  #figure-label {display:none}
}
@media(orientation:landscape) and (min-width:540px) and (max-width:719px) and (max-height:495px) {
  .brand {font-size:0}
  .brand .mark {margin-right:0}
  main {width:calc(100% - 20px)}
  .turn button,.back {width:32px; min-width:32px}
  nav,.buttons {gap:1px}
}
</style>

<svg width="0" height="0" aria-hidden="true" style="position:absolute;width:0;height:0">
  <symbol id="left" viewBox="0 0 24 24"><path d="M14 5l-7 7 7 7"/></symbol>
  <symbol id="right" viewBox="0 0 24 24"><path d="M10 5l7 7-7 7"/></symbol>
  <symbol id="close" viewBox="0 0 24 24"><path d="M5 5l14 14M5 19L19 5"/></symbol>
</svg>
<main>
  <header>
    <div class="brand">
      <svg aria-hidden="true" class="mark" viewBox="0 0 40 40">
        <path d="M20 33c-4-4-10-5-18-5V10h3M20 33c4-4 10-5 18-5V10h-3M6 6v18c6 .1 11 2 14 6 3-4 8-6 14-6V6c-4 .1-8 1-10 3M6 6c4 .1 8 1 10 3M20 19v11M20 36v1"/>
        <path fill="currentColor" stroke="none" d="M20 2l1.6 7.2L28 11l-6.4 1.8L20 20l-1.6-7.2L12 11l6.4-1.8z"/>
      </svg>Undertaking<small>Field Codex</small>
    </div>
    <div class="buttons">
      <label class="pick">
        <select id="subjects" aria-label="Browse subjects"></select>
        <svg class="desktop" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 9l7 7 7-7"/></svg>
        <svg class="mobile" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h1m4 0h13M3 12h1m4 0h13M3 18h1m4 0h13"/></svg>
      </label>
      <button id="az" title="A to Z index" aria-label="A to Z index">A–Z</button>
      <button id="search" aria-label="Search the Codex" aria-haspopup="dialog" title="Search  /">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="M16 16l5 5"/></svg>
        <span>Find a term or symptom</span><kbd>/</kbd>
      </button>
      <button id="help" aria-label="Keyboard shortcuts" aria-haspopup="dialog" class="box" title="Keyboard shortcuts  ?">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4 2.8c-.9.4-1 1-1 2M12 16.6v.2"/></svg>
      </button>
    </div>
  </header>
  <nav aria-label="Reader">
    <div class="row">
      <button class="back" id="back" title="Back  B" aria-label="Back"><svg aria-hidden="true"><use href="#left"/></svg></button>
      <button class="back" id="forward" title="Forward" aria-label="Forward"><svg aria-hidden="true"><use href="#right"/></svg></button>
      <button id="contents">Contents</button><button id="parent" hidden></button>
    </div>
    <div class="turn">
      <button id="prev" aria-label="Previous leaf" title="Previous leaf  ←"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H4m7-7l-7 7 7 7"/></svg></button>
      <span id="position" aria-live="polite"></span>
      <button id="next" aria-label="Next leaf" title="Next leaf  →"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16m-7-7l7 7-7 7"/></svg></button>
    </div>
  </nav>
  <section class="reading" aria-labelledby="title">
    <figure>
      <div id="stage"><button id="picture" aria-label="Toggle screenshot zoom"><img id="screen" width="160" height="144" alt=""></button></div>
      <figcaption class="tools">
        <div class="row" role="group" aria-label="Image scale">
          <button id="native">1× Native</button><button id="fit">Fit</button>
        </div>
        <span id="figure-label"></span>
        <a id="download" title="Download the original screenshot"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5l5 5 5-5M4 16v4h16v-4"/></svg>Save PNG</a>
      </figcaption>
    </figure>
    <article>
      <div class="heading">
        <span id="kind"></span>
        <div id="pages" role="group" aria-label="Pages in this entry"></div>
      </div>
      <h1 id="title" tabindex="-1"></h1>
      <div id="text"></div>
      <h2 id="link-title" class="fine">Related entries</h2>
      <div id="links"></div>
    </article>
  </section>
  <section aria-labelledby="shelf-title">
    <div class="feature">
      <h2 id="shelf-title"></h2>
      <div class="row">
        <button class="box" id="earlier" aria-label="Earlier entries"><svg aria-hidden="true"><use href="#left"/></svg></button>
        <button class="box" id="later" aria-label="Later entries"><svg aria-hidden="true"><use href="#right"/></svg></button>
      </div>
    </div>
    <div id="strip"></div>
  </section>
  <footer>
    <span>Undertaking · <span id="count"></span> public leaves</span>
    <span>160 × 144 captures · ROM <span id="rom"></span></span>
  </footer>
</main>
<dialog id="find" aria-labelledby="find-title">
  <div class="top"><h2 id="find-title">Search the Codex</h2><button class="close" aria-label="Close search"><svg aria-hidden="true"><use href="#close"/></svg></button></div>
  <input id="query" type="search" role="combobox" autocomplete="off" placeholder="Try Empty truck or No dividend" aria-label="Term or symptom" aria-controls="results" aria-autocomplete="list" aria-expanded="true">
  <output id="matches" aria-live="polite"></output>
  <div id="results" role="listbox" aria-label="Matches"></div>
</dialog>
<dialog id="keys" aria-labelledby="keys-title">
  <div class="top"><h2 id="keys-title">Keyboard shortcuts</h2><button class="close" aria-label="Close shortcuts"><svg aria-hidden="true"><use href="#close"/></svg></button></div>
  <dl>
    <dt>← / →</dt><dd>Previous or next leaf</dd>
    <dt>↑ / ↓</dt><dd>Choose a link</dd>
    <dt>A · Enter</dt><dd>Follow the link</dd>
    <dt>B · Esc</dt><dd>Go back</dd>
    <dt>C · Home</dt><dd>Open Contents</dd>
    <dt>/</dt><dd>Search by subject or symptom</dd>
    <dt>Z</dt><dd>Switch between 1× and fit</dd>
    <dt>?</dt><dd>Open these shortcuts</dd>
  </dl>
  <p>Each image is a still captured from the cartridge. Use the links beside it to read on. Save PNG keeps the original 160 × 144 pixels.</p>
</dialog>
<script>/* BOOK */</script>
</html>`;

const encoded = JSON.stringify(data).replaceAll('<', '\\u003c');
const html = shell.replace('/* BOOK */', () => '(' + browse.toString() + ')(' + encoded + ');');
mkdirSync(dirname(args.out), { recursive:true });
writeFileSync(args.out, html);
console.log(JSON.stringify({
  rom_sha256:rom, manifest_sha256:digest, gallery_sha256:sha(html),
  subjects:subjects.length, articles:entries.length, leaves:pages.length, links,
  bytes:Buffer.byteLength(html),
}, null, 2));
