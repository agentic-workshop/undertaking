// ONO-083 / ONO-092. Compile the player-visible graph before assigning ROM
// offsets. All data is public unless an explicitly gated *body* replaces it.
import {existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {shelves, banners, portraits, ranges, legacy, lanes} from '../catalogue/shelf.mjs';
import {icons, specimens} from '../specimens/plates.mjs';
import {layout, measure} from '../pages/layout.mjs';

export const root = fileURLToPath(new URL('../../../', import.meta.url));
export async function articles() {
  return (await Promise.all(lanes.map(async lane => {
    const entries = (await import('../entries/'+lane+'/index.mjs')).default;
    const keys = shelves.filter(s => s.lane === lane).flatMap(s => s.entries);
    if (entries.some(e => !keys.includes(e.key))) fail('wrong section in '+lane);
    return entries;
  }))).flat();
}

function fail(error) { throw new Error('Codex: '+error); }
function fields(object, allowed, where) {
  for (const key of Object.keys(object))
    if (!allowed.includes(key)) fail('unexpected '+where+' field '+key);
}
function unique(pairs, what) {
  const map = new Map();
  for (const [key,value] of pairs) {
    if (map.has(key)) fail('duplicate '+what+' '+key);
    map.set(key,value);
  }
  return map;
}
// Do not index private outcomes, even via a public article's alternative
// title. Mr Bell is the public lender. The three names below are powers.
const privateNames = /\b(?:bell below|hollow stag|moth queen|the bell|the stag|the queen|the warden|the usurper|the ascendant|the empty chair|ascended|usurped|devoured)\b/i;
function safe(text) {
  if (typeof text !== 'string' || privateNames.test(text.replace(/[^a-z0-9]+/gi,' ')))
    fail('private or invalid reference '+text);
  return text;
}
function label(text) {
  if (text !== safe(text).trim() || !text || measure(text)>130) fail('invalid label '+text);
  return text;
}
function badge(icon) {
  if (!Object.hasOwn(icons,icon) || icon==='NONE') fail('invalid icon '+icon);
  return icon;
}

const sheets = (list,limit=8) => Array.from({length:Math.max(1,Math.ceil(list.length/limit))},
  (_,i) => list.slice(i*limit,(i+1)*limit));
function spoken(name) {
  const key = name.toUpperCase().replace(/^\$48 /,'FORTY EIGHT ').replace(/^1X /,'ONE TIMES ');
  if (!/^[A-Z]/.test(key)) fail('no index range '+name);
  return key;
}

function resolve(node, page, index, lookup, vertical) {
  const list = node.kind !== 'article';
  if (!list) fields(page,['art','plate','lines','see','requires','known'],'page');
  const targets = list ? page.items.map(i => i.key) : page.see;
  if (!Array.isArray(targets) || new Set(targets).size !== targets.length && !list)
    fail('invalid related links on '+node.key);
  for (const key of targets) {
    if (!lookup.has(key) || (!list && lookup.get(key).kind!=='article')) fail('unresolved link '+node.key+' to '+key);
  }
  const art=page.art, plate=page.plate ?? 'NONE';
  const portrait=portraits.includes(art);
  if (!portrait && art!=='NONE' && !banners.includes(art)) fail('invalid art '+art);
  if (!Object.hasOwn(specimens,plate) || (plate!=='NONE' && !banners.includes(art)))
    fail('invalid plate '+plate+' with '+art);
  const {labels:captions,compact}=specimens[plate];
  if (plate!=='NONE' && !captions.length) fail('missing specimen caption '+plate);
  const directory = list && node.kind!=='index';
  const items = list ? page.items.map(i => label(i.title)) : [];
  const links = list ? [] : targets.map(k=>lookup.get(k).title);
  const template = list ? directory ? 'section' : 'index' :
    portrait ? 'portrait' : plate!=='NONE' ? 'specimen' : art==='NONE' ? 'text' : 'article';
  const geometry = {
    template,title:node.title,parent:node.parent,page:index+1,pages:node.pages.length,
    items,links,captions,compact,vertical,aside:directory && items.every(x => measure(x)<=72),
  };
  function draw(lines) {
    if (!list) {
      if (!Array.isArray(lines) || !lines.some(Boolean)) fail('missing body on '+node.key);
      for (const s of lines) safe(s);
      safe(lines.join(' '));
    }
    return layout({...geometry,lines:lines ?? []});
  }
  const view=draw(page.lines);
  const known = Object.hasOwn(page,'known');
  if (Object.hasOwn(page,'requires')!==known || (known && (page.requires!=='crisis' || node.home!=='summit')))
    fail('invalid visibility '+node.key);
  const out={
    template,art,plate,aside:geometry.aside,start:view.start,
    targets:targets.map(k=>lookup.get(k).id),
    icons:directory ? page.items.map(i => badge(i.icon)) : [],
    runs:view.runs,
  };
  if (known) {
    out.known=draw(page.known).runs;
    if (!/^(Known|Spoilers) /.test(page.known[0]) ||
        (page.known[0].startsWith('Spoilers ') && page.lines[0]!=='Spoiler warning'))
      fail('missing disclosure label '+node.key);
  }
  if (view.markers.length !== targets.length) fail('missing selector on '+node.key);
  return out;
}

export function link(entries, sections=shelves, previous=legacy, vertical=false) {
  for (const s of sections) {
    if (typeof s.key!=='string' || !/^[a-z][a-z0-9_]*$/.test(s.key)) fail('invalid section key');
    safe(s.key);
    if (!Array.isArray(s.entries) || !s.entries.length) fail('empty section '+s.key);
  }
  const source=unique(entries.map(e=>[e.key,e]),'article');
  const homes=unique(sections.flatMap(s=>s.entries.map(k=>[k,s])),'home');
  for (const k of homes.keys()) if (!source.has(k)) fail('missing article '+k);
  const names=[];
  for (const [key,e] of source) {
    if (!homes.has(key)) fail('orphan '+key);
    fields(e,['key','title','aliases','icon','source','pages','visibility'],'article');
    if (typeof key!=='string' || !/^[a-z][a-z0-9_]*$/.test(key)) fail('invalid key '+key);
    safe(key);
    if (!/^(?:src|house|campaign(?:\/hours)?)\/[a-z_0-9]+\.[ch]$/.test(e.source) || !existsSync(root+e.source))
      fail('unknown rule '+e.source);
    if (!Array.isArray(e.pages) || !e.pages.length || e.pages.length>99) fail('invalid leaf count '+key);
    if (!Array.isArray(e.aliases) || !e.aliases.length) fail('no aliases '+key);
    if (Object.hasOwn(e,'visibility') && e.visibility!=='public') fail('private entry '+key);
    badge(e.icon);
    for (const title of [e.title,...e.aliases]) names.push({key,title:label(title),sort:spoken(title)});
  }
  const aliases=unique(names.map(n=>[n.title.toUpperCase(),n.key]),'index term');
  for (const [old,id] of Object.entries(previous))
    if (aliases.get(old.toUpperCase())!==id) fail('missing former heading '+old);
  names.sort((a,b) => a.sort<b.sort ? -1 : a.sort>b.sort ? 1 : 0);
  const directory=(key,title,parent,kind,art,chunks)=>({key,title,parent,kind,
     pages:chunks.map(items=>({art,items}))});
  const index={key:'ranges',title:'A to Z',icon:'INDEX'};
  const nodes=[
    directory('contents','Field Codex','Contents','contents','PAPER',
      vertical ? sheets([index,...sections]) : sheets(sections,7).map(part=>[index,...part])),
    directory(index.key,index.title,'Contents','ranges','DESK',
      [ranges.map(set=>({key:'index_'+set,title:set.split('').join('   '),icon:'JOURNAL'}))]),
    ...sections.map(s=>directory(s.key,s.title,'Contents','section',s.art,
      sheets(s.entries.map(k=>source.get(k))))),
    ...ranges.map(set=>directory('index_'+set,'Index   '+set,'A to Z','index','PAPER',
      sheets(names.filter(n=>set.includes(n.sort[0]))))),
    ...Array.from(homes,([key,s])=>({...source.get(key),kind:'article',home:s.key,
      parent:s.title,visibility:'public'})),
  ];
  if (nodes.length>255) fail('too many records');
  const lookup=unique(nodes.map((n,id)=>[n.key,{...n,id}]),'record');
  const records=Array.from(lookup.values(), n => {
    try {
      return {...n,pages:n.pages.map((p,i)=>resolve(n,p,i,lookup,vertical))};
    } catch (error) { fail(n.key+' '+error.message); }
  });
  // Either path must lead to all the same facts. A related-article shortcut
  // never substitutes for a missing menu item.
  for (const [name,kind] of [['contents','section'],['ranges','index']]) {
    const children=records[lookup.get(name).id].pages.flatMap(p=>p.targets).map(i=>records[i]);
    const found=new Set(children.filter(r=>r.kind===kind).flatMap(r=>r.pages.flatMap(p=>p.targets)));
    if (found.size!==homes.size || [...found].some(i=>records[i].kind!=='article'))
      fail(name+' has unreachable articles');
  }
  const seen=new Set([0]);
  for (const id of seen) for (const p of records[id].pages) for (const i of p.targets) seen.add(i);
  if (seen.size!==records.length) fail('unreachable record');
  return records;
}
