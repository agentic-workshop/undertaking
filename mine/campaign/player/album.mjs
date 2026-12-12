// ONO-069. Pack saved emulator frames, with no running emulator or network.
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { skyline } from './skyline.mjs';

const root = fileURLToPath(new URL('../../build/campaign/', import.meta.url));
const tests = join(root, 'playtest');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const json = file => existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : {};
const find = name => [join(tests, name), join(root, name)].find(existsSync);
const files = dir => readdirSync(dir).sort();
const images = [], sections = [], sources = {};
const index = new Map();
const pad = n => String(n).padStart(2, '0');

// Embed the original bytes once, even if several routes share an opening.
function capture(dir, name, label, meta = {}) {
  const path = join(dir, name + '.png');
  const png = readFileSync(path);
  if (png.subarray(0, 16).toString('hex') !== '89504e470d0a1a0a0000000d49484452'
      || png.readUInt32BE(16) !== 160 || png.readUInt32BE(20) !== 144)
    throw Error('Expected a 160 × 144 PNG at ' + path);
  const hash = sha(png);
  if (meta.sha256 && meta.sha256 !== hash) throw Error('Capture hash mismatch at ' + path);
  if (!index.has(hash)) {
    index.set(hash, images.length);
    images.push(png.toString('base64'));
  }
  const image = index.get(hash);
  sources[relative(root, path)] = { image, sha256: hash };
  return { image, name, label, frame: meta.frame, shift: meta.turn };
}

function plate([title, caption], seed, shots, secret = false) {
  return { title, caption, seed, shots, secret };
}

const scenes = {
  title: ['Saint Orra at dusk', 'The winding wheel turns above the pit. Beyond the rooftops, an eye opens against the setting sun.'],
  deed: ['The first lease', 'Four figures on a deed set the seed for the town, its hinterland and the people the House will meet.'],
  inez: ['Ten years’ wages', 'Inez Shaw wants a buyer in Saint Orra. Someone has to ride into town and leave the lift in Pell’s hands.'],
  'saint-orra': ['Saint Orra', 'From the station steps, there is already a gap between the state of the pit and the last word to reach town.'],
  accident: ['A rider at dusk', 'The drum burst. Pell lost a hand. Inez rode all night to bring the news, and the price of a new fitting.'],
  creditor: ['An audience', 'The lift is broken. The first person willing to advance the money wants something in return.'],
  offer: ['Terms in writing', 'The House can sign for the advance or walk away. The price comes due once the pit can ship again.'],
  fitting: ['Back at the pit', 'The repair order shows what is in the till and how far the advance will stretch.'],
  overview: ['Below the roofs', 'In the wide view a single shaft drops through the whole town’s worth of stone. The first gallery branches away from the lift.'],
  welcome: ['A separate till', 'Inez’s advice is to keep the pit and the House accounts apart. A dividend taken too soon can leave nothing for a repair.'],
  inspection: ['The first note', 'One sale at a time, the creditor takes a share. The account shows the balance still owed.'],
  house: ['The House', 'From this desk the House can read dispatches, appoint officers and leave one operation running while it visits another.'],
  region: ['Beyond the toll road', 'The map quotes the journey in shifts. The cash beside it stays in your purse. Other holdings keep working while you travel.'],
  claim: ['A second lease', 'The next claim needs two sums of money. One buys the lease. The other stays behind to run the pit.'],
  'second-pit': ['Two pits to mind', 'The new pit has a till of its own. Its owner can take command in person or entrust the works to a steward.'],
  town: ['The Exchange', 'In the streets of Saint Orra, the Exchange sits among the workshops and institutions that trade, study and refine the haul.'],
  leases: ['The lease register', 'The House keeps the latest report on each property. A line in this book can already be several shifts old.'],
  'by-post': ['News by post', 'The pit statement carries a date. The next mail may change the value of almost every figure on the page.'],
  lender: ['The other side of the desk', 'Now someone needs an advance from the House. The return on the note includes leverage as well as money.'],
  college: ['Orra College', 'Study costs money and a shift. Private research and public knowledge both count toward the next craft.'],
  recipes: ['The four arts', 'Salt, cinder and ichor move through specialist workshops. The ledger shows which ingredients the House still lacks.'],
  exchange: ['The price of ichor', 'Prices and stock sit side by side. Buying an ingredient here may be faster than making it from the House’s own haul.'],
  binding: ['Seal Court', 'A coil and a tonic go into the binding. A single seal is now within reach.'],
  borough: ['A foothold in town', 'A workshop gives the House a place in the ward. Its neighbours also have a say in who governs Saint Orra.'],
  council: ['The council chamber', 'At the council, the ledger of mines and leases gives way to votes, appointments and influence.'],
  votes: ['Counting the wards', 'A lease gets the House into a ward. Winning its vote also takes local support.'],
  awakening: ['The awakening', 'Something under the mountain speaks at last. A countdown begins, and the House has three paths to weigh.'],
  chapel: ['Ash Chapel', 'A rival power names the price of its aid. Even on the mountain, the House is negotiating terms.'],
  ascent: ['Mount Orra', 'The route to the summit costs money and time. The map shows how many shifts remain.'],
  summit: ['At the summit', 'The choice made here sets the terms of the encounter that follows.'],
  'trial-1': ['The first demand', 'At the first trial, the stores and standing of the House become bargaining pieces.'],
  'trial-2': ['A second reckoning', 'Another answer costs another shift. The mountain is still counting.'],
  'trial-3': ['The last demand', 'One last exchange will decide what the remaining resolve of the House is worth.'],
  ending: ['The last page', 'This is the closing scene of the run, before the books are opened one last time.'],
  score: ['The final ledger', 'The closing accounts set surviving officers, goods made and receipts beside the fate of Saint Orra.'],
};
const outcomes = {
  sealed: 'The Warden', usurped: 'The Usurper', ascended: 'The Ascendant', devoured: 'The Empty Chair',
};
const routes = [];
for (const [route, outcome] of Object.entries(outcomes)) {
  const dir = join(tests, route);
  const { captures } = json(join(dir, 'run.json'));
  if (!captures) continue;
  // The deed still shows the default seed before the D-pad edits it.
  const seed = captures.inez?.seed ?? captures.deed.seed;
  const plates = [];
  let secret = false;
  for (const [name, meta] of Object.entries(captures).sort((a,b) => a[1].frame - b[1].frame)) {
    if (name === 'awakening' || ['WOKE', 'CLASH', 'END', 'SCORE'].includes(meta.page)) secret = true;
    if (!scenes[name]) continue; // Only include reviewed scenes, especially near the finale.
    const entry = plate(scenes[name], seed, [capture(dir, name, '', meta)], secret);
    if (name === 'deed' && seed !== meta.seed) entry.caption = 'The deed opens on the default seed. This run changes it to ' + seed + ' before signing.';
    if (name === 'ending') entry.title = outcome;
    plates.push(entry);
  }
  if (plates.length) routes.push({ name: 'Seed ' + seed, plates });
}
if (!routes.length) throw Error('Run campaign/playtest.py first. No campaign run.json was found.');

const lens = {
  headframe: ['The headframe', 'The winding wheel stands against the last light. Behind it, the mountain rises in layers above the factory roofs.'],
  pause: ['The shift pauses', 'The works stand still while the orders are open.'],
  quote: ['A place for steam', 'Before the order goes through, the foreman quotes the cost against the money still available.'],
  boiler: ['Steam pressure', 'The new boiler sits beside the headframe. Below it the lift runs down into the workings.'],
  gallery: ['At the railhead', 'A narrow lamp-lit gallery cuts across the shaft. The timbers, rails and machinery share the same few rows of pixels.'],
  'loaded-cart': ['A full cart', 'A load of ore makes the short trip along the gallery to the cage.'],
  'loaded-lift': ['Up the shaft', 'The cage carries the load from the railhead toward the surface.'],
  sold: ['First sale', 'The first load reaches the surface. The pit ledger records what the sale brought in.'],
  west: ['West of the wheel', 'The camera travels past the roofs at the western end of the works.'],
  east: ['East of the wheel', 'Beyond the eastern rooftops, a second line of peaks catches the last of the sun.'],
  'bottom-east': ['The eastern wall', 'The survey reaches the far edge of the lowest gallery in this excavation.'],
  'bottom-switched': ['A change of scale', 'At the edge of the workings the camera switches between survey and close view.'],
  'bottom-west': ['The western wall', 'The survey crosses the lower limit of the works, tracing the stone back toward the west.'],
  'west-returned': ['Daylight again', 'The camera rises from the rock to the western skyline.'],
  return: ['Back at the wheel', 'The survey ends where it began, beside the winding wheel.'],
};
const camera = find('camera');
const lenses = [];
if (camera) {
  const { routes: sweeps = {} } = json(join(camera, 'qualification.json'));
  for (const [name, text] of Object.entries(lens)) {
    const shots = [];
    let seed;
    for (const path of ['3x','1x']) {
      const meta = sweeps[path]?.captures?.[name];
      if (!meta) continue;
      seed = meta.seed;
      shots.push(capture(join(camera, path), name, meta.scale + '× view', meta));
    }
    if (shots.length) lenses.push(plate(text, seed, shots));
  }
}

// Matched scenes in this replay use the very same simulation tick at both scales.
const sprites = find('sprites');
if (sprites) {
  const { captures = {}, seed } = json(join(sprites, 'qualification.json'));
  const scenes = {
    surface:['The surface crew', 'The truck waits at the end of the road. A worker stands in the shadow of the winding house.'],
    sparse:['The first drill', 'One drill, an empty cart and a stretch of bare rail make the size of a new excavation easy to read.'],
    busy:['Two levels running', 'The two galleries share a lift. Above and below, the lamps show how far each crew has to haul its load.'],
    'loaded-cart':['A cart at work', 'The loaded cart crosses in front of a machine. Both views catch the same instant in the shift.'],
    'loaded-cage':['A cage at work', 'The freight has changed hands. The cage is carrying the load, leaving the cart free for another trip.'],
    dense:['The full gallery', 'The extra machinery leaves little room between the cage and the end of the line.'],
    arrival:['A visitor below', 'Something new has appeared among the machines along the lower rail.'],
  };
  for (const [name, text] of Object.entries(scenes)) {
    const shots = [];
    for (const scale of [3,1]) {
      const key = name + '-' + scale + 'x';
      if (captures[key]) shots.push(capture(sprites, key, scale + '× view', captures[key]));
    }
    if (shots.length) lenses.push(plate(text, seed, shots));
  }
}

// Weather qualification can either save its report or just print it on stdout.
const weather = find('weather') ?? find('skies');
if (weather) {
  const { visits = [] } = json(join(weather, 'weather.json'));
  const skies = {
    scarlet:'The sky behind the first winding wheel brightens from plum to scarlet. Watch the highlights on the mountain ridges.',
    aurora:'At this pit the same hours take on a green cast. The lamps remain warm against the cold light behind the roofs.',
    violet:'At night the distant ridges all but disappear into the sky. As the light returns, the peaks take on a violet edge.',
    copper:'A different deed brings the House to a pit under copper skies. By noon the edge of the mountain shines like brass.',
  };
  for (const [sky, caption] of Object.entries(skies)) {
    const visit = visits.find(v => v.sky === sky);
    for (const scale of [3,1]) {
      const shots = [];
      for (const label of ['Noon','Sunset','Night','Dawn']) {
        const name = sky + '-' + label.toLowerCase() + '-' + scale + 'x';
        if (!existsSync(join(weather, name + '.png'))) continue;
        const meta = visit?.frames.find(v => v.file === name + '.png');
        shots.push(capture(weather, name, label, meta));
      }
      if (!shots.length) continue;
      const entry = plate([sky[0].toUpperCase() + sky.slice(1) + ' sky', caption], visit?.seed, shots);
      entry.detail = scale + '× view';
      lenses.push(entry);
    }
  }
}


if (lenses.length) sections.push({ name: 'Mine views', plates: lenses });

// These two replays measure more transitions than they photograph.
// Check the reports against the complete run when available.
const manifest = json(join(tests, 'qualification.json'));
function replay(name, file) {
  const dir = find(name);
  const listed = manifest.suites?.[name];
  if (!listed && (!dir || !existsSync(join(dir, file)))) return;
  const path = listed ? join(tests, listed.report) : join(dir, file);
  const raw = readFileSync(path);
  const data = JSON.parse(raw.toString('utf8'));
  if (!data.passed || (listed && (sha(raw) !== listed.sha256 || manifest.rom_sha256 !== data.rom_sha256)))
    throw Error('Check the playtest report at ' + path);
  return { dir:dirname(path), data };
}

const switches = [];
const chord = replay('chord', 'qualification.json');
if (chord) {
  const { dir, data: { captures, seed, cases } } = chord;
  function compare(title, caption, views) {
    const shots = Object.entries(views).map(([label, name]) => capture(dir, name, label, captures[name]));
    switches.push(plate([title, caption], seed, shots));
  }
  function pair(name, title, caption, back = name + '-return') {
    compare(title, caption, { '3× view':name, '1× return':back });
  }
  // Lead with the headframe, full descent and return, then the second pit.
  pair('repaired', 'The winding house', 'Press A and B together in the mine. The worker and the repaired cage come into view beneath the wheel. Press again to see the first gallery below them.');
  switches[0].detail = cases.length + ' switches tested';
  compare('Back to the skyline', 'Follow the cursor down the eastern edge to row 63 and back. Compare the roofs and ridgeline in the two wide views. The moon has moved on.',
    { '1× start':'sky-before', '3×':'sky-detail', 'Row 63':'deep-overview', '1× back':'sky-return' });
  pair('second-mine', 'Red Abbey', 'Cold light shines through the spokes at the second pit. Pull back to see how its first gallery sits beneath the town.', 'second-return');
  compare('The shutter', 'An engraved eye closes over the works while the lens changes. The gauges stay in view. The red cross on the lift still calls for repairs.',
    { 'To 3×':'shutter-to-3x', '3×':'broken', 'To 1×':'shutter-to-1x', '1×':'broken-return' });
  pair('new-deed', 'A pause at the pit', 'The shift stops with New Deed selected. Both views leave the choice in the same place.');
  pair('seed', 'Four figures', 'The second digit of a prospective deed is under the cursor. Changing scale leaves the old House in possession.');
  pair('restart', 'One last warning', 'The deed needs a separate confirmation. The player backs out and keeps the mine.');
  pair('damaged-lift', 'A broken lift', 'The foreman has priced the repair at $12. The pit could also spend $22 on armour.');
  pair('repair', 'The repair bill', 'The $12 quote stays open across both views. Only a separate press of A puts the crew to work.');
  pair('office', 'The office shortcut', 'Select still opens the mine office. The highlighted line names the scale available from here.');
  pair('office-house', 'An open door', 'House and Town remains selected. The owner can check the pit one more time before leaving.');
  pair('accounts', 'Coal and wages', 'The second page of the accounts stays open. With $24 held back in reserve, $34 of the till is free to spend.');
  pair('research', 'The research list', 'Extraction is marked for review. The House could spend its spare cash on a faster cart or a heavier drill.');
  pair('research-order', 'A quicker drill', 'Research would cut the drilling cycle from eighteen ticks to fourteen. The quote stays on screen.');
  pair('tunnel-order', 'A tunnel at depth eight', 'At the edge of the first gallery, a $2 order would open a passage two cells high.');
  pair('inspect', 'Beside the wheel', 'There is air at the selected site. The inspection stays open while the view changes behind it.');
  pair('build', 'A site for steam', 'The same patch of ground can take a boiler. The building list stays on its first line.');
  pair('boiler-order', 'A boiler on order', 'The pit can afford the $22 boiler. The order still needs a signature.');
  pair('paused-order', 'An interruption', 'The shift pauses with the boiler order waiting. Holding both buttons changes scale once.');
  pair('resume-order', 'The quote survives', 'On resuming, the same quote is waiting. The pit only pays when the player confirms the order.');
  pair('off-center', 'East of the lift', 'In the close view the cursor sits over uncut rock. The survey puts it just beyond the end of the gallery.');
  pair('edge', 'The far corner', 'At the lower right corner of the survey the cursor comes to rest against the edge of the rock.');
  pair('house-journal', 'A bookmark underground', 'The House journal stays selected even with the cursor sixty-three rows below the skyline.');
  sections.push({ name:'A+B', plates:switches });
}

const journeys = [];
const passages = replay('passages', 'passages.json');
if (passages) {
  const { dir, data: { cards, seed, outbound, restored } } = passages;
  const notes = {
    lease:['The train to Red Abbey', 'The first journey takes one shift. A new lease waits at the far end of the line.'],
    city:['Into Saint Orra', 'The House has spent $53 on the second lease. Both pits keep working while the owner travels to the Exchange.'],
    second:['Back to Red Abbey', 'The same train takes the owner back. This time the House owns the pit and can put a steward in charge.'],
    far:['Orphan Hill', 'It takes two shifts to reach the salt claim. The pits send in money on the way, but the House still falls short of the price.'],
    home:['Home to Nine Bells', 'Two shifts later, the owner is back at the first pit. The House has $81 and the mine has another $28 in its till.'],
    signing:['Signing the journal', 'A seal and quill appear as the cartridge records the two leases. The House signs at shift nine.'],
    reopening:['A return ticket', 'The journey starts again from a cold boot. Compare the restored accounts with the arrival at Nine Bells. Both purses are intact.'],
  };
  for (const card of cards) {
    const name = card.label;
    if (!notes[name]) continue;
    const reopening = name === 'reopening';
    const { captures } = reopening ? restored : outbound;
    // Lead with the brief train or book image so it is visible in the filmstrip.
    const views = [[card.plate === 'train' ? 'Train' : 'Journal', name],
      ['Before', name + '-before'], ['After', name + '-after']];
    const shots = views.map(([label, key]) =>
      capture(join(dir, reopening ? 'return' : 'outbound'), key, label, captures[key]));
    const entry = plate(notes[name], seed, shots);
    entry.detail = card.shifts ? card.distance + ' hexes · ' + card.shifts + (card.shifts === 1 ? ' shift' : ' shifts')
      : card.lcd_frames + ' frames on screen';
    journeys.push(entry);
  }
  if (journeys.length) sections.push({ name:'Passages', plates:journeys });
}

const depths = {
  east: ['The eastern works', 'A pair of lamps picks out the drill and the waiting cart against layers of dark stone.'],
  west: ['The western works', 'The galleries widen on the far side of the shaft, each bay held up by a lattice of timber.'],
  'first-cargo': ['The first haul', 'From a distance the winding house, cage and underground rail line fit on one screen.'],
  eight: ['Moving the ore', 'From above, the two rails look like a single line. The cage is on its way back to the surface.'],
  'upper-statement': ['Counting the haul', 'The overseer returns to the pit office. The House and the mine now have very different balances.'],
  mid: ['Sinking the shaft', 'The headframe has passed out of sight. The lift now has farther to travel with each load.'],
  'middle-statement': ['The middle workings', 'Back in the pit office, the House balance has changed again. The till here belongs to the mine.'],
  deep: ['The lower galleries', 'The wide survey shows the shape of the deeper workings and the long climb back toward the town.'],
  bottom: ['At the bottom', 'At close range the load, the supports and the stone overhead compete for the light of a single lamp.'],
  foxfire: ['Foxfire', 'A cold green glimmer shows through the rock beyond the supports.'],
  'bottom-west': ['West in the dark', 'The camera follows the lowest gallery west, where bright seams interrupt the dark.'],
  violet: ['In the violet light', 'The green of the seams in the stone stands out against the violet shadows and rusted iron.'],
  breach: ['The breach', 'Something has reached the gallery. The line of rails is all that separates the breach from the rest of the pit.'],
  counterfire: ['A flash in the works', 'For a moment, a spark on the track is the brightest light below ground.'],
  impact: ['Impact', 'A handful of red pixels marks the point of impact on the rail line.'],
  after: ['The aftermath', 'The survey pulls back to show what remains in the lower workings.'],
  'gem-hoist': ['A precious load', 'The cage takes a gem from the gallery and starts the long ascent.'],
  dawn: ['The upper levels', 'From the wide survey, the lift is a pinpoint against the shaft. The roofs of Saint Orra are in sight again.'],
  'gem-crane': ['The transfer', 'At the headframe, the crane takes over the last part of the journey.'],
  'gem-truck': ['Out by road', 'The load reaches the truck waiting at the surface.'],
  payday: ['Payday', 'The haul has reached its buyer. The accounts show what came back to the pit.'],
};
const descent = [];
const deep = find('deep');
if (deep) {
  const { captures = {}, mine_views = {} } = json(join(deep, 'pad.json'));
  for (const [name, meta] of Object.entries(captures).sort((a,b) => a[1].frame - b[1].frame)) {
    const text = depths[name];
    if (!text) continue;
    const mine = mine_views[name];
    const entry = plate(text, meta.seed, [capture(deep, name, '', meta)]);
    if (mine) entry.detail = 'Depth ' + mine.depth + ' · ' + mine.view.scale + '× view';
    if (name === 'payday' && mine?.mine) {
      const { sold, extracted, revenue, cash } = mine.mine;
      entry.caption = 'The pit has sold ' + sold + ' of ' + extracted + ' units for $' + revenue.toLocaleString('en-US') + '. After the costs of running and expanding the works, $' + cash + ' remains in the till.';
    }
    descent.push(entry);
  }
}
if (descent.length) sections.push({ name: 'Deep works', plates: descent });

const officers = [];
const portraits = find('portraits');
if (portraits) {
  const data = json(join(portraits, 'portraits.json'));
  const names = ['Inez Shaw','Mlle. Voss','Herr Kurz','Dame Aster','Abbe Rill','Miss Cato',
    'Lord Fenn','Miss Finch','Sir Ames','Frau Kohl','Dr. Moss','Mme. Arno','Freiherr Eck'];
  const details = {
    inez: 'Inez knows the pit from the first day of the lease. When the machinery fails, she is the one who makes the long ride into town.',
    face0: 'Behind the scarf and goggles, the telegraph lines run to the horizon. One ear is always on the wire.',
    face1: 'The furnace lights the interview from behind. Even in the noise of the works, this officer claims to recognise iron by its scream.',
    face2: 'An invitation to tea sounds friendly enough until the word “widow” reaches the other side of the desk.',
    face3: 'Green lenses catch the candlelight. The officer in the chapel knows that every eye has a blind spot.',
    face4: 'A flash of turquoise in the glass competes with the light in this officer’s earrings.',
    face5: 'Against the rose window, a red lens flares. The story of the missing eye goes back a generation.',
  };
  const states = [['at-rest', 'Rest'], ['voice', 'Speak'], ['glint', 'Glint'], ['eyes', 'Blink']];
  for (const seed of files(portraits).filter(f => /^[a-f0-9]{4}$/i.test(f))) {
    const dir = join(portraits, seed);
    const captures = data.runs?.find(r => r.captures.inez.seed.toLowerCase() === seed.toLowerCase())?.captures;
    for (const [tag, caption] of Object.entries(details)) {
      if (!existsSync(join(dir, tag + '-at-rest.png'))) continue;
      const id = data.portraits?.find(p => p.seed === seed && p.portrait === tag)?.name_id;
      const title = names[id] ?? (tag === 'inez' ? names[0] : 'Interview ' + (officers.length + 1));
      const shots = states.map(([suffix, label]) => {
        const name = tag + '-' + suffix;
        return capture(dir, name, label, captures?.[name]);
      });
      officers.push(plate([title, caption], seed.toUpperCase(), shots));
    }
  }
}
if (officers.length) sections.push({ name: 'Officers', plates: officers });


// The industrial route forks at a battery save. Pair shots by decision, not by frame number.
const industry = [];
const works = find('industrial');
if (works) {
  const { main, trials } = json(join(works, 'industrial.json'));
  function compare(title, caption, frames, secret = false) {
    const shots = [];
    let seed;
    for (const [label, path] of Object.entries(frames)) {
      const [name, branch] = path.split('/').reverse();
      const trace = branch ? trials?.[branch]?.trace : main;
      const meta = trace?.captures?.[name];
      if (!meta) continue;
      seed = meta.seed;
      const shot = capture(branch ? join(works, branch) : works, name, label, meta);
      if (branch) shot.name = branch + '-' + name;
      shots.push(shot);
    }
    if (shots.length) industry.push(plate([title, caption], seed, shots, secret));
  }
  compare('Freight from the pit', 'While the owner rides to the Exchange, the pit keeps digging. Word of the next load arrives by post.',
    { Report:'pit-freight', Town:'first-arrival', Mail:'freight-by-post' });
  compare('What the works need', 'Cinder from the pit is only half of the first recipe. The Exchange has salt for sale.',
    { Recipes:'four-arts', Prices:'exchange' });
  compare('Four lots of salt', 'Compare the quote with the receipt. The House has spent $48, and half the market’s stock has changed hands.',
    { Before:'salt-quote', After:'salt-purchased' });
  compare('A steward for the glassworks', 'The glassworks need someone to oversee production. The House entrusts the furnaces to Sir Ames.',
    { Lease:'lease-offer', Steward:'glass-steward' });
  compare('The first batch', 'A standing order puts one cinder and one salt through the works. After a shift, the accounts show the cost and the first glass.',
    { Before:'first-batch-before', After:'first-batch-after', Accounts:'first-batch-accounts' });
  compare('The vacant post', 'Without a steward, the rent still comes in. The standing order has stopped turning raw material into glass.',
    { Vacancy:'vacant', Accounts:'idle' });
  compare('Two notes due', 'With two loans on the books the House can collect money and leverage from its rivals.',
    { Advance:'advance', Notes:'two-notes', Collected:'collected' });
  compare('A raid on the ward', 'A raid has stopped the glassworks. The ward report puts the cost of reopening beside the price of another patrol.',
    { Service:'service-halted', Repair:'repair-bill' });
  compare('Back in production', 'The works reopen with the order still in force. Sir Ames takes another batch of glass off the line.',
    { Before:'reopened-before', After:'reopened-after', Accounts:'reopened-accounts' });
  compare('A seal in three steps', 'Physic Row supplies tonic. Engine Hall turns glass and cinder into a coil. Seal Court brings the pieces together.',
    { Tonic:'tonic', Coil:'coil', Seal:'seal' });
  compare('A favour recorded', 'The mayor wants a seal. The commission pays in cash and leaves the House with a favour to call in.',
    { Offer:'mayor', Payment:'commission-paid' });
  compare('One seat on the council', 'With a single ward behind it, the House saves its position before testing two ways of leaving town.',
    { Council:'regent', Votes:'one-seat', Journal:'journal' });
  compare('Who stays behind?', 'Both journeys begin at the same saved shift. In one the House recalls its Regent. In the other Sir Ames stays in office.',
    { Recall:'recall/appointment', Regent:'regency/appointment' });
  compare('A growing town', 'A second claim takes the owner into the hills. Back in Saint Orra more windows have lit up around the square.',
    { Claim:'regency/second-claim', Town:'regency/grown-city' });
  compare('The night post', 'The owner makes the same trip twice. The dispatches show what changed when a Regent stayed behind to defend the ward.',
    { Recall:'recall/night-post', Regent:'regency/night-post' });
  compare('A vote at stake', 'Compare the two returns from the glassworks. One point of support makes the difference between keeping the ward and losing it.',
    { Recall:'recall/votes', Regent:'regency/votes' });
  compare('A majority', 'Three wards stand behind the House. The council can now hear its claim to the office of Lord Provost.',
    { Council:'regency/council', Votes:'regency/majority' });
  compare('The new Provost', 'A signature in the council chamber reaches all the way down to the roots of Mount Orra.',
    { Surety:'regency/surety', Oath:'regency/provost', Office:'regency/in-office' }, true);
}
if (industry.length) sections.push({ name: 'Industry', plates: industry });


// The customs case branches from one saved hearing on seed 51A7.
const risk = find('risk');
if (risk) {
  const evidence = json(join(risk, 'risk.json'));
  const customs = [];
  function compare(title, caption, views) {
    const shots = [];
    let seed;
    for (const [label, path] of Object.entries(views)) {
      const [folder, name] = path.split('/');
      const [branch, collection] = folder.split('-');
      const record = evidence[branch];
      const meta = (collection ? record?.collection : record)?.replay?.captures?.[name];
      if (!meta) continue;
      seed = meta.seed;
      const shot = capture(join(risk, folder), name, label, meta);
      shot.name = folder + '-' + name;
      shots.push(shot);
    }
    if (shots.length) customs.push(plate([title, caption], seed, shots));
  }
  compare('The customs clerk', 'The first theft at the bonded warehouse brings in $34 without a witness. The second pays just as well. This time the clerk sees it.',
    { Terms:'pending/second-theft-terms', First:'pending/first-theft', Second:'pending/second-theft' });
  compare('Four shifts to answer', 'The House has four shifts to find two points of leverage. The outstanding loans come due just in time.',
    { Writ:'pending/pending', Refusal:'pending/too-soon', Deadline:'quashed/hearing-1' });
  compare('One hearing, two rulings', 'Both hearings start from the same journal. Spend the leverage and the clerk loses the file. Keep it and the night post brings a bill.',
    { Terms:'quashed/quash-terms', Dismissed:'quashed/customs-letter', Charged:'charged/customs-letter' });
  compare('Five dollars a shift', 'After the first collection, $36 of the $41 writ remains. The clerk keeps taking a share until the balance reaches zero.',
    { Balance:'charged/decision', Payment:'charged-collection/day-1', Clear:'charged-collection/clear' });
  compare('The earlier fine', 'A third theft sets another hearing. Even after its dismissal, the clerk still collects on the first writ.',
    { Hearing:'overlap/both', Dismissed:'overlap/prior-fine', Payment:'overlap/prior-collected' });
  compare('The last dollar', 'When the House has only a dollar, the clerk takes it. Collection pauses on an empty till and resumes as soon as the next wages come in.',
    { Till:'shortfall/short', Paid:'shortfall/partial', Empty:'shortfall/empty', Wages:'shortfall/wages' });
  if (customs.length) sections.push({ name:'Customs', plates:customs });
}


const inquiries = [
  ['Finch', 'Cages', 'Reeds', 'Aerie', 'The canaries used in the pits have started keeping a stranger kind of watch.'],
  ['Reuss', 'Writ', 'Auction', 'Terrace', 'An official seal, a crowded auction and a row of front doors connect the bank to a change of ownership.'],
  ['Vesna', 'Bellows', 'Baths', 'Orchard', 'The pit dust gets into everything, from the miners’ lungs to the fruit in the orchard.'],
  ['Liv', 'Crypt', 'Font', 'Gate', 'An investigation into the abbey’s tithe leads from an underground vault to the night shift.'],
  ['Strix', 'Belfry', 'Lock', 'Dial', 'The clocks disagree. The question for the House is who profits from a missing hour.'],
  ['Claret', 'Barge', 'Dye vat', 'Camp', 'A red stain follows the workers from the barge to the dye house and all the way back to camp.'],
  ['Droz', 'Ropeway', 'Winch', 'Viaduct', 'Three stops trace the cost of keeping the mountain freight moving.'],
  ['Vey', 'Studio', 'Plates', 'Mirror', 'In the photographer’s hands, a face or signature can be worth as much as the goods it signs for.'],
  ['Corda', 'Hearse', 'Ferry', 'Cairn', 'A funeral train, a ferry and a heap of stones leave the House counting the dead.'],
];
const country = [];
const land = [find('country-replay'), find('country')].find(dir => dir && existsSync(join(dir, 'deed')));
if (land) {
  for (const boot of ['deed', 'resume']) {
    const dir = join(land, boot);
    if (!existsSync(dir)) continue;
    for (const file of files(dir).filter(f => /^visit-\d\d\.png$/.test(f))) {
      const n = Number(file.slice(6, 8)), site = n % 3;
      const row = inquiries[Math.floor(n / 3)];
      if (!row) continue;
      const shots = [capture(dir, 'visit-' + pad(n), 'Visit'), capture(dir, 'result-' + pad(n), 'Result')];
      if (existsSync(join(dir, 'atlas-' + pad(n) + '.png'))) shots.push(capture(dir, 'atlas-' + pad(n), 'Map'));
      const entry = plate([row[0] + ' · ' + row[1 + site], row[4]], '0000', shots);
      entry.detail = 'Stop ' + (site + 1) + ' of 3';
      country.push(entry);
    }
  }
}
if (!country.length) {
  const dir = find('country');
  if (dir && existsSync(join(dir, 'case-map.png'))) {
    const shots = [['case-map', 'Map'],['encounter','Visit'],['result','Result'],['next','Next']]
      .filter(([name]) => existsSync(join(dir, name + '.png')))
      .map(([name, label]) => capture(dir, name, label));
    country.push(plate(['Wild country','Beyond the town, an inquiry can send the House to several different sites.'], json(join(dir,'run.json')).captures?.inez?.seed, shots));
  }
}
if (country.length) sections.push({ name: 'Wild country', plates: country });

const pick = (group, name) => group.find(p => p.shots[0].name === name && !p.secret);
const start = name => pick(routes[0].plates, name);
const highlights = [
  start('title'), start('inez'), start('saint-orra'), start('creditor'), pick(lenses,'headframe'),
  pick(switches,'sky-before'), pick(lenses,'aurora-noon-3x'), pick(lenses,'loaded-cart-3x') || pick(lenses,'loaded-cart'), pick(descent,'deep'), pick(descent,'counterfire'), pick(descent,'gem-crane'), start('house'),
  start('region'), pick(journeys,'lease'), pick(industry, 'first-batch-before'), pick(industry, 'recall-night-post'), country[0], officers[1], officers[3], start('town'), start('college'),
  start('binding'), start('council'),
].filter(Boolean);
if (highlights.length) sections.unshift({ name: 'Highlights', plates: highlights });
sections.push(...routes);


// Alternative closing pages are available only through the same explicit reveal.
const afterwords = [];
const epilogues = find('epilogues');
if (epilogues) {
  const { endings = {} } = json(join(epilogues, 'epilogues.json'));
  const choices = {
    memorial:['The roll call', 'death-roll'], theft:['The warehouse', 'warehouse'],
    mill:['The key', 'standing-order'], 'broken-oath':['A broken oath', 'promise'],
    bank:['The banker', 'creditor'], late:['The last shift', 'last-shift'],
    rival:['The bells', 'chapel'], invoice:['The invoice', 'creditor'],
  };
  for (const [branch, [title, cause]] of Object.entries(choices)) {
    const run = endings[branch];
    if (!run) continue;
    const shots = [];
    for (const [name,label] of [['ending','Ending'],[cause,'Earlier'],['score','Ledger']]) {
      const meta = run.replay.captures[name];
      if (!meta) continue;
      const shot = capture(join(epilogues,branch), name, label, meta);
      shot.name = branch + '-' + name;
      shots.push(shot);
    }
    if (!shots.length) continue;
    const entry = plate([title, '“' + run.epilogue + '”'], run.seed, shots, true);
    entry.detail = run.title;
    afterwords.push(entry);
  }
}


// Keep all filenames local to the build report. Route names would spoil the ending.
const archive = JSON.stringify({ sections, afterwords, images }).replaceAll('<', '\\u003c');
const html = readFileSync(new URL('./album.html', import.meta.url), 'utf8')
  .replace('ALBUM_SKY', skyline().toString('base64')).replace('ALBUM_DATA', () => archive);
const target = join(root, 'Playtest-Album.html');
const report = {
  html_sha256: sha(html), bytes: Buffer.byteLength(html),
  afterwords: afterwords.length, captures: Object.keys(sources).length, unique_pngs: images.length,
  sections: sections.map(({name, plates}) => ({
    name, plates: plates.length, hidden: plates.filter(p => p.secret).length,
  })),
  sources,
};
writeFileSync(target, html);
writeFileSync(join(tests, 'album.json'), JSON.stringify(report, null, 2) + '\n');
console.log(target, report.captures + ' captures, ' + report.unique_pngs + ' unique PNGs, ' + report.bytes + ' bytes');
