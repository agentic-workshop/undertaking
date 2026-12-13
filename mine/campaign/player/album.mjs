// ONO-069, ONO-117, ONO-122, ONO-129. Pack saved emulator frames without a running emulator or network.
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
  const { dir, data: { cards, seed, outbound, restored, saved } } = passages;
  const notes = {
    lease:['On the way to Red Abbey', 'The first journey takes one shift. A new lease waits at the far end of the road.'],
    city:['Into Saint Orra', 'The House has spent $53 on the second lease. Both pits keep working while the owner travels to the Exchange.'],
    second:['Back to Red Abbey', 'The owner takes the same route back. This time the House owns the pit and can put a steward in charge.'],
    far:['Orphan Hill', 'It takes two shifts to reach the salt claim. The pits send in money on the way, but the House still falls short of the price.'],
    home:['Home to Nine Bells', 'Two shifts later, the owner is back at the first pit. The House has $' + saved.cash + ' and the mine has another $' + saved.pit_cash + ' in its till.'],
    signing:['Signing the journal', 'A seal and quill appear as the cartridge records the two leases. The House signs at shift ' + saved.turn + '.'],
    express:['The Orphan Hill express', 'A direct line now joins Nine Bells and Orphan Hill. The coach took two shifts to come home. The train takes one to go back.'],
    reopening:['A return ticket', 'The journey starts again from a cold boot. Compare the restored accounts with the arrival at Nine Bells. Both purses are intact.'],
  };
  for (const card of cards) {
    const name = card.label;
    if (!notes[name]) continue;
    const reopening = name === 'reopening';
    const { captures } = reopening ? restored : outbound;
    // Lead with the brief loading engraving so it is visible in the filmstrip.
    const engraving = { train:'Train', coach:'Coach', book:'Journal' }[card.plate];
    if (!engraving) throw Error('Unknown passage for ' + name);
    const views = [[engraving, name],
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

// Each plate below comes from a named controller replay. Several photographs
// can come from different boots of the same deed, so retain the seed and frame
// of each LCD instead of inferring either from its position in the album.
const edition = existsSync(join(root, 'undertaking.gbc'))
  ? sha(readFileSync(join(root, 'undertaking.gbc'))) : manifest.rom_sha256;
const reviewed = {};
function survey(name, file, locate = (run, folder) => run.boots.find(b => b.name === folder), padFile) {
  const listed = manifest.suites?.[name];
  const path = listed ? join(tests, listed.report) : join(tests, name, file);
  if (!listed && !existsSync(path)) return;
  const raw = readFileSync(path);
  const data = JSON.parse(raw);
  // Some partial runs kept these reports outside the qualification set.
  if (['saturation', 'panorama', 'capital'].includes(name) && !listed && data.rom_sha256 !== edition) return;
  if (!data.rom_sha256 || data.passed === false || (edition && data.rom_sha256 !== edition)
      || (listed && (sha(raw) !== listed.sha256 || data.rom_sha256 !== manifest.rom_sha256)))
    throw Error('Check the playtest report at ' + path);
  reviewed[name] = { report:relative(root, path), sha256:sha(raw), rom_sha256:data.rom_sha256 };
  // The Exchange writes the pad traces and their native frame hashes
  // alongside its shorter comparison of orders on the same saved shift.
  let runs = data;
  if (padFile) {
    const tape = readFileSync(join(dirname(path), padFile));
    reviewed[name].pad_sha256 = sha(tape);
    runs = JSON.parse(tape);
  }
  const plates = [];
  function scene(title, caption, views, secret = false) {
    let seed;
    const shots = Object.entries(views).map(([label, address]) => {
      const [folder, key] = address.includes('/') ? address.split('/') : ['', address];
      const meta = locate(runs, folder)?.captures?.[key];
      if (!meta?.sha256 || !meta.frame || !meta.seed || (seed && seed !== meta.seed)
          || (!secret && ['WOKE', 'CLASH', 'END', 'SCORE'].includes(meta.page)))
        throw Error('Unverified album frame ' + name + '/' + address);
      seed = meta.seed;
      return capture(join(dirname(path), folder), key, label, meta);
    });
    const entry = plate([title, caption], seed, shots, secret);
    plates.push(entry);
    return entry;
  }
  return {data, plates, scene};
}

const atlas = survey('maps', 'maps.json', (data, folder) => folder === 'walks' ? data.replay : data.zoom);
if (atlas) {
  const add = atlas.scene;
  add('Twenty stations', 'The House starts with a single pit. Press A+B to pull back from Saint Orra and find the other stations. The Reach stretches across 221 hexes.',
    { Reach:'zoom/world-overview', Valley:'zoom/world-detail' });
  add('The four corners', 'Follow the survey clockwise from A1. The high crags and gorse moors pay different rates for a report. Check the survey fee and the length of the trip before leaving town.',
    { Northwest:'walks/world-detail-A1', Northeast:'walks/world-detail-A17', Southeast:'walks/world-detail-M17', Southwest:'walks/world-detail-M1' });
  add('A line in pencil', 'A proposed connection can cross half the paper before a single coin leaves the till. Check the terrain charge, then back out to the same two stops.',
    { Close:'walks/plan-0', Chart:'walks/plan-1', Quote:'walks/quote-1', Cancel:'walks/cancel-1' });
  add('One town, two scales', 'Saint Orra has 143 addresses on this street plan. Press A+B in town to see the wards, then again to find the Exchange under the same cursor.',
    { Streets:'zoom/town-detail', Plan:'zoom/town-overview' });
}

const city = survey('streets', 'neighbourhoods.json');
if (city) {
  const add = city.scene;
  add('The Exchange at F7', 'A directory inside the Exchange names every workshop and public office. On deed 51A7 the Glassworks stand at C4, across the water from Engine Hall.',
    { Street:'lease/arrival-street', Plan:'lease/arrival-plan', Directory:'lease/directory' });
  add('One door, five blocks', 'Watch the outline of House property spread from the Glassworks. The clerk keeps the cursor at C4 while each neighbouring deed changes hands.',
    { Lease:'lease/one-door-plan', First:'lease/block-1-plan', Third:'lease/block-3-plan', Fifth:'lease/block-5-plan' });
  add('A shared boundary', 'Reaching a corner of Ash Terrace buys no frontage. Grow along a shared side. Where the House surrounds a lot on two sides the price falls by $3.',
    { Corner:'lease/corner', Canal:'lease/water', Offer:'lease/deed-offer', Discount:'lease/two-fronts-3' });
  add('An expiring bid', 'The Eberl family has put a premium on Harrow Avenue. By the fifth deed their bid has expired and the House can approach the lot from two sides.',
    { Rival:'lease/rival', Later:'lease/two-fronts-5', Deeds:'lease/block-5-street' });
  add('Gaslight on Harrow Avenue', 'One Cinder and a payment from the House put lamps along the avenue. The ward pays more rent as the street fills in.',
    { Terms:'lease/lighting-contract', Lamps:'lease/lamps', District:'lease/block-3-street' });
  add('The baths at Ash Terrace', 'Only one service can hold the ward concession. Move it from the gas lamps to the public baths and a little rent buys protection for the ward vote.',
    { Street:'lease/public-baths-street', Plan:'lease/public-baths-plan', Transfer:'lease/transfer-contract', Rent:'lease/neighbourhood' });
  add('The shuttered works', 'The Glassworks fall silent. Rents and the public baths go with them. Returning the workshop to service restores the old concession.',
    { Closed:'expansion/suspended-street', Report:'expansion/halted', Repaired:'expansion/repaired', Reopened:'expansion/reopened-street' });
  add('Swan Marsh in bloom', 'The same address starts in reeds and ends in roses. Across the canal, Veil Marsh needs a larger investment before the first terrace can open.',
    { Marsh:'lease/marsh', Gardens:'expansion/gardens', Across:'expansion/other-bank', Terrace:'expansion/new-suburb' });
  add('Both banks of the Orra', 'Keep the Exchange at the centre and compare the edge of town. As leases and craft work accumulate, the marsh gives way to whole new streets.',
    { Arrival:'lease/arrival-plan', 'One bank':'expansion/one-bank-plan', Both:'expansion/both-banks-plan', Street:'expansion/both-banks-street' });
  if (city.data.boots.some(b => b.name === 'privilege')) {
    add('Five civic offices', 'The Exchange, Council, College, Bank and Cinder Club all court the House. Follow the Council’s petition from a single open frontage to a signed lighting contract.',
      { Index:'privilege/index', First:'privilege/one-side', Second:'privilege/two-sides', Petition:'privilege/petition' });
    add('Civic privileges', 'Hold two sides of the Council in open wards. Gas lamps on one of those lots cut the cost of canvassing by $4. Find the Council’s star at B5 on the plan.',
      { Street:'privilege/earned-street', Plan:'privilege/earned-plan', Benefits:'privilege/benefits', Discount:'privilege/discount' });
    add('Moving the concession', 'Follow the service as it leaves the office frontage. The House keeps its deeds, but the special terms can disappear with the concession.',
      { Before:'privilege/earned-plan', Transfer:'privilege/transfer', After:'privilege/withdrawn-plan', Terms:'privilege/full-price' });
  }
}

const panorama = survey('panorama', 'panorama.json', data => data.replay);
if (panorama) {
  panorama.scene('Over Veil Bridge', 'Follow the mint outline east from the Glassworks at C4. It crosses the canal at C6, where the House has taken a bridge in the next ward. The star marks its privilege at the Council.',
    { Arrival:'plan', Council:'privilege', Bridge:'bridge', Plan:'bridge-plan' });
}

const counter = survey('counter', 'counter.json', (runs, folder) => runs[folder], 'pad.json');
if (counter) {
  const add = counter.scene;
  const { lots, singles } = counter.data.comparison;
  add('How much Cinder?', 'The House holds 28 Cinder. On Sell one, Left quotes all 28. Right starts at one. The clerk offers $138 for 23.',
    { Counter:'surplus/counter-0', 'All 28':'controls/maximum-sell', 'Keep five':'surplus/quote-0' })
    .prompt = 'Use Left or Right for ones and Up or Down for tens. A signs the lot. B cancels.';
  add('Three lots, fifty measures', 'Three sales take ' + lots.controls + ' button presses. Selling the same goods one by one takes ' + singles.controls + '. Both leave $439 in the ledger at shift 64.',
    { Cinder:'surplus/receipt-0', Salt:'surplus/receipt-1', Ichor:'surplus/receipt-2', Ledger:'surplus-resume/ledger' });
  add('Two refused orders', 'Spend the original $116 another way. Buying eight Cinder empties the shelf. Eight Salt leave the House $4. A ninth costs $6.',
    { Cinder:'purchase/receipt-0', 'Sold out':'purchase/refusal-0', Salt:'purchase/receipt-1', 'Short $2':'purchase/refusal-1' });
}

const routesByRail = survey('route', 'route.json', (runs, folder) => runs[folder].replay);
if (routesByRail) {
  const add = routesByRail.scene;
  add('The missing link', 'Coal Hospice has no train to Saint Orra. Press Right on the $35 petition. The surveyor has found a $20 link to Dove Relay that uses two lines already in your hands.',
    { Direct:'bridge/express', Compare:'bridge/compare', Plan:'bridge/proposed-first', Close:'bridge/proposed-zoom' });
  add('Two changes in the night', 'Follow the light with the D-pad. Change at Dove Relay and Vein Abbey. The last train reaches Coal Hospice on the third shift. B returns to the unsigned estimate.',
    { Relay:'bridge/proposed-second', Abbey:'bridge/proposed-third', Hospice:'bridge/proposed-last', Terms:'bridge/offer' });
  add('The price of speed', 'The $20 link opens the branch. The line pays fares and brings Cinder into town. After reopening the journal, the House is $13 short of an express.',
    { Open:'bridge/connected', Ledger:'bridge/timetable', Express:'loop/through', Refused:'loop/refused' });
  add('Salvage the express', 'Two shifts at the quay paid for a direct train. If we sell it for scrap, will the branch still run? Look for the detour before signing the salvage order.',
    { Scrap:'loop/lift', Detour:'loop/diversion', Leg:'loop/alternate-first', After:'loop/survives' });
}

const approaches = survey('approach', 'approach.json', (runs, folder) => runs[folder].replay);
if (approaches) {
  const add = approaches.scene;
  add('The end of Harrow Avenue', 'A canal interrupts the street. A diagonal corner cannot carry a claim either. At C1 the steward offers D4, but Plan approach works backwards from the land you want.',
    { Canal:'route/canal', Corner:'route/corner', Goal:'route/destination', Survey:'route/plan-3' });
  add('Three brass pins', 'Trace C4 to C1. Amber pins mark the next deeds. The diamond marks the destination. Press A+B for a plan and compare it to the green boundary of your estate.',
    { Street:'route/mark-C3', Plan:'route/ribbon-C3', Diamond:'route/mark-C1', Edge:'route/ribbon-C1' });
  add('Buy the middle block', 'The first purchase doubles rents to $4. C2 brings no more rent this shift. It buys a shared edge with the final property.',
    { First:'route/C3-quote', Next:'route/plan-2', Price:'route/C2-quote', Signed:'route/C2-signed' });
  add('A new voice in Glassworks', 'The last $11 deed raises rents to $5 and wins a third supporter. Three shifts later, the House owns the far end of the avenue. Reopen the journal to see the title.',
    { Final:'route/plan-1', Deed:'route/C1-signed', Held:'route/arrived', Restored:'reload/restored-goal' });
}

const tenders = survey('tenders', 'tenders.json', (runs, folder) => runs[folder].replay);
if (tenders) {
  const add = tenders.scene;
  add('A letter from Eberl', 'A family wants Glass on the Night Mail to White Stair. You have two shifts. Look at the next book to see where a second line might pay.',
    { Today:'setup/now', Next:'setup/next', Stop:'setup/preview', Atlas:'setup/atlas' });
  add('Two panes, one order', 'Make two pieces. Eberl only wants one. A direct train, a working street service and a charter raise the $18 asking price to $36.',
    { Empty:'setup/empty', Workshop:'setup/stock', Offer:'invoice/offer', Terms:'setup/terms' });
  add('The price of a vote', 'Start twice from the same deed. Take $36, or accept $12 to win a third supporter at Glassworks. A rival could still undo your gain during the shift.',
    { Invoice:'invoice/confirm', Paid:'invoice/receipt', Sponsor:'sponsor/confirm', Support:'sponsor/receipt' });
  add('After the sixth bell', 'Even after closing the game and resuming, Eberl will take no more until the bell. Sign the $36 line to Vein Abbey. At the new price the second pane brings $43.',
    { Signed:'reload/still-spent', Petition:'reload/petition', Open:'reload/connected', Receipt:'reload/receipt' });
}

const recovery = survey('recovery', 'recovery.json');
if (recovery) {
  const add = recovery.scene;
  add('A vote for the Glassworks', 'Morel undoes a $12 canvass in the same shift. Spending one point of leverage raises support from one to three and wins the ward vote.',
    { Terms:'0BB0/terms', Rival:'0BB0/opposed', Favour:'0BB0/favour-spent' });
  add('A raid at D4', 'A raid shuts the Glassworks. Choose Restore service and pay $7. The ward earns $1 a shift again.',
    { Raid:'8FFF/raid', District:'8FFF/closed', Repair:'8FFF/closed-remedy', Rent:'8FFF/repaired' });
  add('The stalled lot at D5', 'One shift later the workshop stays open but support falls to zero. Follow the lot at D5 back to the workshop. A $10 canvass restores the rent.',
    { Map:'8FFF/no-support', Lot:'8FFF/stalled-lot', Canvass:'8FFF/stalled-remedy', Rent:'8FFF/collecting' });
}

const restart = survey('restart', 'restart.json', (data, folder) => data.cases[folder].replay);
if (restart) {
  const add = restart.scene;
  add('Starting over', 'Choose New deed in the paused mine. At the warning, B backs out and A confirms. On a guided deed Quill introduces himself again. Otherwise Inez speaks first.',
    { Pause:'guided-same/pause-new-deed', Warning:'guided-same/confirm', 'Tips on':'guided-same/again-note-deed', 'Tips off':'stopped/new-deed' });
  add('A different pit', 'Change the seed and stay at the pit. Quill shows where to find the drill. Ride to Saint Orra and he explains why news from the pit takes time.',
    { Drill:'guided-reroll/again-note-drill', Rider:'guided-reroll/note-rider', Station:'guided-reroll/station-quarter' });
  add('Back at Nine Bells', 'Save after the repair and choose Resume the House. The pit still has $40 in its till. Quill remembers the seven notes already read.',
    { Journal:'guided-same/journal', Resume:'resume/ticket', Pit:'resume/restored' });
}

const railway = survey('rail', 'commission.json');
if (railway) {
  const add = railway.scene;
  add('The first branch', 'The House wants a line from Vein Abbey to Coal Hospice. The surveyor charges for stations, distance and earthworks. Signing costs a shift wherever the owner happens to be.',
    { Survey:'first/branch-survey', Detail:'first/branch-detail', Petition:'first/branch-quote', Built:'first/branch-signed' });
  add('The city connection', 'A private branch carries the owner before it earns a penny in city fares. The link from Dove Relay to Saint Orra puts three destinations on the timetable.',
    { Branch:'first/spur-signed', Books:'first/timetable', Link:'first/open-city-quote', Signed:'first/open-city-signed' });
  add('Four ways to Coal Hospice', 'Between Saint Orra and Coal Hospice, the road takes four shifts. The night sleeper takes three. A change at Vein Abbey cuts the return trip to two. The express takes one.',
    { Road:'first/road', Sleeper:'first/sleeper', Change:'second/change', Direct:'second/express' });
  add('The night delivery', 'The Hospice sends Cinder to Saint Orra. Compare the five-shift order on the sleeper line with the three-shift service after the direct track opens.',
    { Arrival:'second/arrival', Charter:'second/coal-hospice', Sleeper:'second/night-delivery', Express:'second/express-delivery' });
  add('Closing the loop', 'The first two circuits in the city network each earn another dollar per shift. Inspect the rise in fares as the House adds the Abbey shortcut and the express.',
    { Abbey:'second/loop-survey', Fares:'second/loop-quote', Express:'second/direct-survey', Petition:'second/direct-quote' });
  add('The last connection', 'Lift the express and freight can still go through the Abbey. Lift that second branch and the order pauses. Reconnecting the Hospice revives it without another charter.',
    { Detour:'third/remove-express-quote', Cut:'third/cut-quote', Idle:'third/idle-order', Reopen:'third/restore-quote' });
  add('Six lines by nightfall', 'The southern spur reaches the Oratory. Four destinations and two loops now bring $4 to the House each shift. The ledger quotes a refund for any direct track.',
    { Network:'third/whole-system', South:'third/south-signed', Fares:'third/final-ledger', Rates:'third/rates-2' });
}

const allLines = survey('saturation', 'saturation.json');
if (allLines) {
  const add = allLines.scene;
  add('Every station to every other', 'In a separate playthrough the House builds all 190 possible lines. Compare the first fan of nineteen connections with the chart after the last petition.',
    { First:'build/connections-19', Branches:'build/connections-37', Crossings:'build/connections-85', All:'lift/panorama' });
  add('Seven hexes of iron', 'The fullest timetable earns $9 a shift. Pick out the line between Lacuna and the Oratory. Lifting it would refund $24 and send passengers through Nine Bells.',
    { Survey:'lift/review-chart', Detail:'lift/review-detail', Estimate:'lift/review-quote', Ledger:'build/complete' });
  add('The final sleeper', 'One petition at a time, the House lifts the entire railway. After a fresh start from the saved journal, the stations are still there and every journey is by road.',
    { Lines:'lift/connections-105', Remnant:'lift/connections-6', Empty:'verify/panorama', Accounts:'lift/empty' });
}

const enterprises = survey('frontier', 'enterprise.json',
  (data, folder) => folder === 'outward' ? data.outward : data.return_to_orra);
if (enterprises) {
  const add = enterprises.scene;
  add('Fir Cross', 'The timber camp pays $4 in rent without taking goods from the warehouse. A charter alone brings in nothing. Give it a route to Saint Orra and the first payment goes on the timetable.',
    { Map:'outward/fir-cross-map', Arrival:'outward/fir-cross-arrival', Waiting:'outward/fir-cross-no-line', Running:'outward/fir-cross-running' });
  add('White Stair', 'A field survey in the pine woods earns the House $12 and a sample of Salt. Take the freight charter and a direct train brings in another measure every three shifts.',
    { Map:'outward/white-stair-map', Survey:'outward/white-stair-grant', Charter:'outward/white-stair-deed', Freight:'outward/white-stair-running' });
  add('Linden Baths', 'The resort pays $10 above the Exchange price for Tonic. Read the standing order before signing. Each delivery takes a phial from the warehouse until the House suspends the order.',
    { Map:'outward/linden-baths-map', Resort:'outward/linden-baths-arrival', Terms:'outward/linden-baths-authority', Running:'outward/linden-baths-running' });
  add('Lacuna', 'The observatory pays $13 above the Exchange price for a Coil. Each sale brings a survey note back to the College. Something in the mountain stirs with every delivery.',
    { Map:'outward/lacuna-map', Arrival:'outward/lacuna-arrival', Terms:'outward/lacuna-authority', Running:'outward/lacuna-running' });
  add('The charter register', 'Twelve stations trade with the city. Compare the four kinds of charter in the same ledger after the House opens one of each.',
    { Freight:'return/register-1', Baths:'return/register-2', Timber:'return/register-3', Stars:'return/register-4' });
  const returning = enterprises.data.return_to_orra.captures;
  if (returning['next-loads']) {
    add('Next train loads', 'Open Run the works. Press Left once or Right twice for next shift’s deliveries and sales. Compare Need with Held. If stock runs short, the sale waits.',
      { Timetable:'return/next-loads', Lacuna:'return/no-stock', Orders:'return/register-4' });
  }
  const ticket = returning['express-ticket'] ? { Ticket:'return/express-ticket' } : {};
  add('The return express', 'With the last Coil gone, Lacuna must wait for fresh stock. Ride back to the Exchange in one shift and take the notes to Orra College.',
    { Idle:'return/no-stock', Express:'return/return-express', ...ticket, College:'return/survey-notes' });
}

const guide = survey('tutorial', 'tutorial.json', (data, folder) => data[folder].replay);
const orientation = [];
if (guide) {
  orientation.push(
    guide.scene('Mr Quill’s tutorial', 'Press B on the new deed to switch tips on before signing. Later, press Start and turn right to find Tutorial. A mark beside a lesson means Quill has already shown it to you.',
      { On:'pit/guided-deed', Off:'unguided/deed', Index:'restored/notes-index', Railway:'restored/rail-notes' }),
    guide.scene('One debt, two beginnings', 'Leave for the city or stay to inspect the drill. In one telling the news comes by horse. In the other Inez is beside you when the drum bursts. The House still owes a man a hand.',
      { Choice:'pit/deed-choice', Stay:'pit/at-the-pit', Ride:'rider/the-rider' })
  );
  // First appearances only. Reopening a lesson changes the controls in its footer.
  const byId = new Map();
  for (const folder of ['pit', 'rider', 'restored', 'mountain']) {
    for (const note of guide.data[folder].notes) {
      if (note.review || byId.has(note.id)) continue;
      byId.set(note.id, {note, folder});
    }
  }
  if (byId.size !== guide.data.contextual_lessons) throw Error('Incomplete set of field notes');
  for (let id = 1; id <= byId.size; ++id) {
    const {note, folder} = byId.get(id);
    const secret = ['CHAPEL', 'MOUNT', 'CLASH'].includes(note.lesson);
    const key = folder + '/note-' + note.lesson.toLowerCase();
    const entry = guide.scene(note.title, (note.body || note.prompt).join(' '), { '':key }, secret);
    entry.detail = 'Note ' + pad(id) + ' of ' + byId.size;
    entry.lesson = id;
    if (note.body) entry.prompt = note.prompt.join(' ');
  }
}

// One continuous industrial playthrough across a battery save. Keep the
// Council vote public, then gate everything from the awakening onwards.
const capital = survey('capital', 'capital.json');
if (capital) {
  const add = capital.scene;
  const { fares, delivered, used, saved } = capital.data.totals;
  add('Two pits and no Salt', 'Follow one House through a single deed. The bank inspection passes and the House buys Red Abbey. Between them the pits yield Ichor and Cinder. The workshops still need a source of Salt.',
    { Bank:'opening/inspection', Lease:'opening/claim', Abbey:'opening/second-pit', Mail:'opening/by-post' });
  add('Lady Vale’s advance', 'Lady Vale advances $48 against a promise of $56. A line from Saint Orra to White Stair will cost $47. Seven hexes separate the two stations, four shifts by road.',
    { Credit:'opening/rail-credit', Road:'opening/before-rail', Survey:'opening/surveyor', Quote:'opening/petition' });
  add('The White Stair express', 'The train covers the distance in one shift. A field survey brings back a first measure of Salt. The House spends another $20 on a charter to send more every three shifts.',
    { Railway:'opening/white-stair-line', Train:'opening/after-rail', Charter:'opening/white-stair-charter' });
  add('A lamp on Ash Avenue', 'Eberl has bid up the block west of the Council. Pay the premium and light the avenue. Swan Quay to the south will give the House a second frontage for $11.',
    { Avenue:'opening/avenue-offer', Lamps:'opening/one-side-lit', Quay:'opening/quay-deed' });
  add('The Council’s star', 'The Council recognises the House at shift 22. Sign the journal and open it again. The same boundary remains around the lamps, the quay and Miss Finch’s Glassworks.',
    { Street:'opening/city-control', Plan:'opening/privilege-star', Save:'opening/signed-books', Return:'election/restored' });
  add('A Seal for the election', 'A cheaper canvass wins the Glassworks vote. Two studies at the College let the House bind a Coil to a phial of Tonic. Every ingredient came through a pit or the White Stair line.',
    { Vote:'election/canvass-discount', Glass:'election/recipes', Binding:'election/binding', Seal:'election/first-seal' });
  add('A surety avoided', 'Both pits have fallen idle. The owner rides back to restore each in person. The Council will take a pair of current reports in place of a cash bond.',
    { Abbey:'election/reopened-pit-1', Bells:'election/reopened-pit-0', Return:'election/city-expanded' });
  add('A seat at the Council', 'The House holds three ward votes, two working mines and a Seal. The privilege won on Swan Quay has saved $' + saved + ' in canvassing costs. The chair is still vacant.',
    { Ward:'election/borough', Support:'election/votes', Council:'election/council' });
  add('The snow is alive', 'At shift 42 every lamp goes out. On the summit the new Lord Provost chooses to seal the mountain. The first demand is for Glass.',
    { Lamps:'election/awakening', Road:'election/ascent', Summit:'election/summit', Glass:'election/trial-1' }, true);
  add('Inez answers from below', 'The Moth Queen takes the Coil and the Seal. One line earned $' + fares + ' in fares and carried ' + delivered + ' measures of Salt. The House used ' + used + ' in the workshops. One name stays on the payroll.',
    { Coil:'election/trial-2', Seal:'election/trial-3', Warden:'election/ending', Books:'election/score' }, true);
}

const pick = (group, name) => group.find(p => p.shots[0].name === name && !p.secret);
const from = (source, name) => pick(source?.plates || [], name);
// Reuse the campaign film, with each view retaining its own deed and frame.
function compareDeeds(key, title, caption) {
  const entries = routes.map(route => from(route, key)).filter(Boolean);
  if (entries.length < 2) return;
  return plate([title, caption], '', entries.map(({seed, shots}) => ({...shots[0], seed, label:seed})));
}
const surveyTrail = [
  from(atlas, 'world-overview'),
  compareDeeds('region', 'Claims in the valley', 'Choose a seed beneath this caption. Follow the river past the first claim for sale. One deed offers Cinder at Red Abbey. Another offers Salt at Black Mill. Even the journey changes.'),
  compareDeeds('town', 'The banks at F7', 'The Exchange keeps its address. Switch seeds to watch the canal bend around different streets and the workshops take new positions on its banks.'),
  ...orientation, ...(atlas?.plates.slice(1) || []),
  from(railway, 'branch-survey'), from(enterprises, 'fir-cross-map'), from(enterprises, 'next-loads'),
  from(city, 'one-door-plan'), from(city, 'public-baths-street'), from(railway, 'whole-system'),
  from(city, 'earned-street'), from(panorama, 'plan'), from(city, 'arrival-plan'), from(allLines, 'connections-19'),
].filter(Boolean);
sections.unshift(...[
  { name:'Survey to empire', plates:surveyTrail },
  { name:'The Surveyors', plates:[...(routesByRail?.plates || []), ...(approaches?.plates || [])] },
  { name:'Saint Orra', plates:[...(city?.plates || []), ...(panorama?.plates || [])] },
  { name:'The Sixth Bell', plates:tenders?.plates },
  { name:'The Exchange', plates:counter?.plates },
  { name:'Recovery & restart', plates:[...(recovery?.plates || []), ...(restart?.plates || [])] },
  { name:'Railways', plates:[...(railway?.plates || []), ...(allLines?.plates || [])] },
  { name:'Enterprises', plates:enterprises?.plates },
  { name:'The Salt Line', plates:capital?.plates },
  { name:'Field notes', plates:guide?.plates.filter(p => p.lesson) },
].filter(s => s.plates?.length));
const start = name => pick(routes[0].plates, name);
const highlights = [
  start('title'), start('inez'), ...orientation, start('saint-orra'), start('creditor'), pick(lenses,'headframe'),
  from(atlas,'world-overview'), from(city,'one-door-plan'), from(railway,'whole-system'),
  routesByRail?.plates[0], approaches?.plates[1],
  from(city,'earned-street'), from(enterprises,'lacuna-map'), from(guide,'note-lines'),
  from(capital, 'white-stair-line'), tenders?.plates[2],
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
  reviewed, sources,
};
writeFileSync(target, html);
writeFileSync(join(tests, 'album.json'), JSON.stringify(report, null, 2) + '\n');
console.log(target, report.captures + ' captures, ' + report.unique_pngs + ' unique PNGs, ' + report.bytes + ' bytes');
