// The illustrated Hours edition retains the older catalogue and plates.
// These replacements describe the current cartridge's public rules.
import {shelves} from '../codex/catalogue/shelf.mjs';

const leaf = (art, lines, ...see) => ({art, lines, see});
const article = (key, title, aliases, icon, source, ...pages) =>
  ({key,title,aliases,icon,source:'campaign/hours/'+source+'.c',pages});

const additions = [
  article('quarter_hours','The House clock',['Quarter shift','Read a quote'],'JOURNAL','clock',
    leaf('DESK',[
      'Each signed order shows time.',
      'A market lot takes 1 quarter.',
      'A workshop batch takes 2.',
      '',
      'Four paid quarters close a',
      'shift. Holdings, debts and post',
      'move at the shift bell. The',
      'mine has its own live clock.'
    ],'command','travel_time'),
    leaf('PAPER',[
      'Press A to open an order quote.',
      'Check the cash, time and result.',
      'Press A again to sign it.',
      'Tap B to leave it unsigned.',
      '',
      'You can read and look at maps',
      'without using time.'
    ],'accounts','journal')),
  article('cabinets','Core menu',['House cabinet','House register'],'HOUSE','cabinet',
    leaf('DESK',[
      'Press Select to open Core.',
      'Go, Staff, Work, Trade, Guide.',
      'Left and Right switch tabs.',
      'Up and Down move the selection.',
      'A opens the selected row.',
      'Tap B to go back one step.',
      'Hold B for half a second to',
      'return to the last mine or map.'
    ],'controls','journal'),
    leaf('PAPER',[
      'Go lists House, Holdings,',
      'City, Region, Mine books',
      'and the Street directory.',
      '',
      'Up and Down scroll articles.',
      'Press A on a marked word.',
      'Tap B to return to that word',
      'at the same reading position.'
    ],'quarter_hours','posting')),
  article('bunker','Coal bunker',['Buy sacks','Hew coal'],'FUEL','fuel',
    leaf('PIT',[
      'Every pit has a coal bunker.',
      'Boilers burn 1 sack at a time.',
      'Fuel counts the ticks left.',
      'The bunker counts sacks.',
      '',
      'At the mine, open Coal orders',
      'on Core\'s Work tab. An order',
      'uses House cash and 1 quarter.'
    ],'fuel','accounts'),
    leaf('CAVE',[
      'A sound, connected and staffed',
      'coal drill can work by hand.',
      'Order it to cut and carry up',
      'to 4 sacks into the bunker.',
      '',
      'Each Boilers rank adds 8 ticks',
      'per sack. Check coal before',
      'leaving the pit to the crew.'
    ],'crew','research')),
  article('geology','Difficult ground',['Aquifer','Hard rock','Cavern'],'DEPTH','geology',
    leaf('CAVE',[
      'Drainage I lets you cut wet',
      'ground. Hard rock blocks the',
      'heading. Choose another route.',
      '',
      'A shaft can open a cavern as',
      'you sink. Check the floor and',
      'the rail before sending a cart.'
    ],'gallery','recovery'),
    leaf('CAVE',[
      'Grades 2 and 3 need a heavy',
      'drill. A coal seam supplies',
      'the local bunker when worked.',
      '',
      'Aim at the seam. Press A and',
      'choose Info for grade and ore.',
      'Check defence before extending',
      'a deep working.'
    ],'ore_grades','hazards')),
  article('company','The company',['Hiring hall','Tactical kit','Loyalty'],'WORKER','leaders',
    leaf('DESK',[
      'In Core, open the Staff tab',
      'and choose Hiring hall.',
      'Compare candidates for the',
      'post you want to fill.',
      '',
      'Hire an officer first, then',
      'assign a post or House office.',
      'Hire mine hands at their pit.'
    ],'crew','steward'),
    leaf('PAPER',[
      'An officer gains experience',
      'at an open post that earns cash.',
      'Promotion can open a skill.',
      'Equip one Order and one Drill.',
      '',
      'Check loyalty and corruption',
      'before posting an officer.',
      'Both can change authority.'
    ],'posting','authority')),
  article('hazards','Danger forecast',['Darkness','Wilds','Politics','Crime'],'WARNING','risk',
    leaf('CAVE',[
      'Open a holding and read its',
      'hazard forecast. Each check',
      'draws one ticket from 64.',
      '',
      'Darkness, Wilds, Politics and',
      'Crime share that draw. A quiet',
      'ticket gives no incident.',
      'Open a term for its effect.'
    ],'escalation','repairs'),
    leaf('PAPER',[
      'Severity helps set the repair',
      'bill. To pay it, a steward',
      'needs enough authority and cash.',
      '',
      'A severe fault can worsen',
      'while a report is on its way.',
      'Visit for a current reading',
      'and restore service in person.'
    ],'authority','statements'),
    leaf('RAIL',[
      'A patrol lasts for a limited',
      'number of checks. Defence',
      'works stay. A holding can',
      'have one fitting at a time.',
      '',
      'A loading crane raises Crime',
      'pressure. Check the forecast',
      'before fitting lamps or locks.'
    ],'company','recovery')),
  article('standing','Public standing',['Guilds and patrons','Audience','Making amends'],'CITY','standing',
    leaf('DISTRICT',[
      'Each faction rates your House',
      'from 0 to 100. Its standing',
      'can change loan terms, votes',
      'and trade. Support is tracked',
      'for each ward on its own.',
      '',
      'An audience quote shows the',
      'gain and any rival loss.'
    ],'support','leverage'),
    leaf('PAPER',[
      'A hostile patron first asks',
      'you to make amends. Visit the',
      'patron and read the terms.',
      'Check when you may visit again.',
      '',
      'Meet the Chapel at Ash Chapel.',
      'Meet the other factions in',
      'Saint Orra.'
    ],'casework','patrons')),
  article('casework','Open a case',['Casebook','Testimony','Verdict'],'REGION','cases',
    leaf('PAPER',[
      'In House, open the Politics',
      'tab and choose Casebook.',
      'Read the lead and evidence.',
      '',
      'A step may need an earlier',
      'file, a patent or standing.',
      'Check its terms before you',
      'travel or spend goods.'
    ],'survey','standing'),
    leaf('SHORE',[
      'Read the witnesses. Earlier',
      'verdicts can change the cost',
      'of a step. Sign a verdict to',
      'close the case.',
      '',
      'The Treasury then shows the',
      'heirloom you earned. Open it',
      'to read its one use.'
    ],'inheritance','ascent')),
  article('inheritance','Earned heirlooms',['Treasury','Relics','Closing account'],'TITLES','relics',
    leaf('DESK',[
      'The Treasury holds heirlooms',
      'from closed cases. Open one to',
      'read where and when it works.',
      '',
      'Some claims take a quarter.',
      'Certain items apply when you',
      'sign for election or begin a',
      'rite. Each has one use.'
    ],'casework','resolve')),
];

export const hoursShelves=[
  {lane:'house',key:'hours',title:'House of Hours',art:'DESK',icon:'HOUSE',
    entries:additions.map(entry=>entry.key)},
  ...shelves
];

export const hoursInputs=['campaign/hours/codex.mjs'];

export function hoursArticles(source) {
  const book=structuredClone(source);
  const entries=new Map(book.map(entry=>[entry.key,entry]));
  function change(key,index,lines,see) {
    const page=entries.get(key).pages[index];
    page.lines=lines;
    if (see) page.see=see;
  }
  function replace(key,source,...pages) {
    const entry=entries.get(key);
    entry.source=source;
    entry.pages=pages;
  }

  change('controls',0,[
    'Aim with the D-pad and press A',
    'for orders on that square.',
    'Staff a rig, order coal or fit',
    'an upgrade where available.',
    'Choose Info last to inspect.',
    'On an order, A shows the quote',
    'and A again signs it. B cancels.',
    'On the mine, B opens its books.'
  ],['placement','creatures']);
  change('controls',1,[
    'Select opens Core.',
    'Start opens the Journal.',
    'Fit the first drum to save.',
    'A+B switches the lens in a',
    'working mine, city or region.',
    'Tap B to go back one step.',
    'Hold B for half a second to',
    'return to the last mine or map.'
  ],['cabinets','guided']);
  change('drum',0,[
    'On tick 32 the drum bursts.',
    'Pit or town, the same clock',
    'runs. Wages and sales stop.',
    'A signed loan buys the drum.',
    '',
    'In town, compare the Bank,',
    "the Club and Saint's Well.",
    'A opens the marked place.'
  ]);
  change('drum',1,[
    'The first drum has a quote.',
    'It uses the till when it broke.',
    'The supplier is paid when you',
    'sign. The fitter at the lift',
    'still needs $12 from the pit.',
    '',
    'From Central Station, choose',
    'the first action to ride home.',
    'At the lift, press A and pick',
    'Repair. Check the $12 and sign.'
  ],['return_house','pit_credit']);
  change('command',1,[
    'Run shifts and paid jobs is',
    'in Core under Work.',
    'Ore in carts or the cage waits',
    'for your return.',
    '',
    'The crew needs wages, coal,',
    'and a staffed drill with ore.',
    'Check the report for sales.'
  ],['crew','recovery']);
  change('guided',0,[
    'On a fresh deed, press B to',
    'turn Tutorial on. A signs.',
    'With a saved House, choose',
    'New deed with tutorial.',
    '',
    'Quill waits while you read.',
    'Tap B to close the note.'
  ]);
  change('guided',1,[
    'Browse the chapters in',
    'Core, Guide, Tutorials.',
    'Use Resume tips to turn on tips.',
    '',
    'A plus mark means you have',
    'already read a note. Saving',
    'keeps the marks and option.'
  ],['journal','cabinets']);
  change('crew',0,[
    'Crew reads 1 at work, 0 idle.',
    'The mine pays $4 per hand',
    'every 96 field work ticks.'
  ],['pit_credit','bunker']);
  entries.get('crew').pages.push(leaf('PIT',[
    'In Core, open Work, then Crew',
    'and stations. The House pays',
    '$3 to hire a hand. Assign them',
    'to a drill or sentry.',
    '',
    'Idle hands still earn wages.',
    'Relieve a hand before you',
    'move or discharge them.'
  ],'company','stalled_loads'));
  change('threats',0,[
    'Threats counts live creatures.',
    'A lit ! warns of danger below.',
    'Read Cave creatures to inspect.'
  ],['creatures','alerts']);
  change('fuel',0,[
    'Fuel shows the most burn ticks',
    'left on any boiler. The bunker',
    'counts sacks still in store.'
  ],['boiler','bunker']);
  change('lamp',1,[
    'On a dark gallery floor,',
    'press A and choose Lamp.',
    'Quote the depth and price.',
    '',
    'Extend the lit route before',
    'placing a drill on a new seam.'
  ],['geology','rail']);
  change('boiler',1,[
    'A sheltered surface boiler',
    'gives 8 steam. One below',
    'gives 10. Firing draws notice.',
    '',
    'Boilers in standby save coal.',
    'Restock the bunker if empty.',
    'The Boilers patent makes',
    'each sack burn longer.'
  ],['bunker','research']);
  replace('research','campaign/hours/research.c',
    leaf('LAB',[
      'The Patent Book has 24 studies.',
      'Find it in Core under Work.',
      '',
      'Use Left or Right to choose',
      'a branch. Open a study for',
      'its effect, cost and required',
      'rank. The House pays once for',
      'each rank across all holdings.'
    ],'college','controls'),
    leaf('PAPER',[
      'From rank 0 to V. Advanced',
      'rank I needs its foundation.',
      'Study also sharpens work on',
      'gear you already own.',
      '',
      'Engineering rank I unlocks',
      'new gear. Buy and build the',
      'gear separately at the mine.'
    ],'placement','geology'));
  change('repairs',1,[
    'Visit the mine for a current',
    'reading. Under Service and',
    'patrols, Restore service uses',
    'House cash to pay the bill.',
    '',
    'A dry seam needs fresh ore.',
    'A coal shortage needs sacks.',
    'An idle rig may need a hand.'
  ],['pit_credit','recovery']);
  change('repairs',0,[
    'Aim at the machine. Press A',
    'and choose Info. If a picker',
    'opens, pick Ground and plant.',
    'At zero health, a machine stops.',
    '',
    'Tap B and choose Repair.',
    'An ordinary repair with 6 HP',
    'missing costs $2 + $3 = $5.'
  ],['drum','pit_credit']);
  replace('recovery','campaign/hours/plans.c',
    {...leaf('PIT',[
      'At a spent seam, inspect',
      'the next face and its grade.',
      'Quote a route before you dig.'
    ],'geology','repairs'),plate:'GALLERY'},
    leaf('DESK',[
      'Open Plans and budget in Work.',
      'One project ends when the',
      'steward finishes that project.',
      'Press Right for Standing.',
      '',
      'Standing can repair and open',
      'more faces under one limit.',
      'Visit to order one job yourself.'
    ],'crew','company'),
    leaf('CAVE',[
      'Choose Thrift, Yield, Safer',
      'mining or Fuel. Read the job,',
      'location and spending limit.',
      'One job each shift.',
      '',
      'The House keeps $12. Hire',
      'hands and order coal separately.',
      'The mine pays its own wages.'
    ],'house_cash','bunker'),
    leaf('PAPER',[
      'A steward uses an idle hand',
      'or a hand from a spent rig.',
      'If none are free, open Crew',
      'and hire a hand or free a post.',
      '',
      'Read Work orders for the latest',
      'job or a reason for waiting.',
      'Withdraw to stop future work.'
    ],'crew','bunker'));
  change('stalled_loads',0,[
    'Open Mine Status for its loads.',
    'If the cage is full, check for',
    'room at the crane and truck.',
    '',
    'For an empty cage, follow a',
    'cart. Check rail and steam,',
    'then check the drill has ore',
    'and an assigned hand.'
  ],['crew','bunker']);
  change('rail',1,[
    'At Haulage I, fit Fast cart',
    'track on a connected rail.',
    'The fast track doubles speed',
    'on that stretch.',
    '',
    'Each Haulage rank also adds',
    '10% of base speed, even on',
    'ordinary rail.'
  ],['cart','research']);
  change('lift',1,[
    'If the cage waits at the top,',
    'check room at the crane.',
    '',
    'Armour I unlocks the armoured',
    'lift. Fit it at the shaft.',
    'It shaves 1 damage from a hit',
    'that would deal 2 or more.'
  ],['crane','research']);
  change('creatures',1,[
    'If a list opens, use Up or Down',
    'to choose the creature. Press A',
    'to open its card. Ground and',
    'plant shows the site instead.',
    '',
    'The mine pauses while you read',
    'how it attacks and what helps.',
    'Tap B to return to the reticle.'
  ],['crew','hazards']);
  change('accounts',0,[
    'From the mine, tap B for the',
    'books. Open Mine Status, then',
    'press Right for Accounts.',
    '',
    'Compare sales and costs.',
    'Due adds unpaid bills and the',
    'next field payday.'
  ],['reserve','crew']);
  change('reserve',0,[
    'The expense line marks unpaid',
    'mine bills plus $4 per hand',
    'for the next field payday.',
    'Red below the line. Amber from',
    'the line through $5 above.',
    'Yellow at $6 or more above.',
    'If an order leaves a shortfall,',
    'the game asks you to confirm.'
  ],['recovery','pit_credit']);
  change('reserve',1,[
    'In Mine works, Send spare cash',
    'leaves the next field payroll',
    'plus $6 in the mine.',
    '',
    'Send all to House leaves $0.',
    'Clear unpaid mine bills before',
    'either transfer. The quote shows',
    'what stays in the mine.'
  ],['house_cash','repairs']);
  change('pit_credit',0,[
    'Wages and vital repairs can',
    'use the mine cash, then credit.',
    'Arrears can reach $48 in all.',
    '',
    'Turret repairs use mine cash.',
    'The House pays for coal lots.'
  ],['drum','bunker']);
  change('pit_credit',1,[
    'Arrears are unpaid mine bills.',
    'Live sales and salvage can',
    'pay those arrears in the pit.',
    '',
    'At the mine, open Service and',
    'patrols, then Restore service.',
    'The House can pay the bill',
    'from its own cash.'
  ],['accounts','crew']);
  change('house_cash',0,[
    'The House pays for leases,',
    'patents, hiring and coal orders.',
    'The mine pays wages and field',
    'orders from its own till.',
    '',
    'With 1 hand, $52 and no debt,',
    'Send spare cash sends $42 to',
    'the House and leaves $10.'
  ],['till','quarter_hours']);
  change('house_cash',1,[
    'In Mine works, House to mine',
    'moves $24 to the mine till.',
    '',
    'Short? Open paid jobs in Work.',
    'One shift pays $9 at the quay',
    'or $6 with a gang elsewhere.'
  ],['recovery','city_credit']);
  change('dividends',1,[
    'The crew needs wages and fuel',
    'before it can sell ore. At the',
    'first pit, allow for any share',
    'owed under the opening note.',
    '',
    'No sale? Check arrears, fuel,',
    'faults or a dry seam. Visit',
    'if the last report is old.'
  ],['bunker','recovery']);
  change('statements',1,[
    'Example     Orphan Hill',
    '',
    'Report 32       Now 34',
    'Ore under drills       68',
    'Next mail in 2 shifts.',
    '',
    'At 35 the report still says 32.',
    'At 36 the mail arrives.',
    '',
    'Report 33       Now 36',
    'Ore under drills       62',
    'Read costs before counting',
    'sales as a dividend.'
  ]);
  change('steward',0,[
    'Interview Inez in the hall.',
    'Read her authority for each',
    'post before you retain her.'
  ],['company','authority']);
  change('steward',1,[
    'Open Staff in House. Check the',
    'officers you have hired.',
    '',
    'Hire and appoint in separate',
    'orders. Read the current post',
    'and how much authority the',
    'officer has at that holding.'
  ],['posting','company']);
  change('authority',0,[
    'Vocation, rank, experience',
    'and conduct affect authority.',
    'Read the value for the post.',
    '',
    'A mine hand staffs a machine.',
    'A steward serves a holding.',
    'An officer in a House office',
    'helps across the estate.'
  ],['company','posting']);
  change('authority',1,[
    'The steward needs authority',
    'at least as high as severity',
    'and cash to pay for repair.',
    '',
    'An automatic pit repair uses',
    'mine cash. Elsewhere repairs',
    'use House cash. So does',
    'Restore service.'
  ],['escalation','hazards']);
  change('posting',1,[
    'A pit steward can act on a',
    'fault. The crew still needs',
    'hands, fuel and working gear.',
    '',
    'A workshop needs a living',
    'steward to run standing',
    'batches. Check their conduct',
    'and authority before posting.'
  ],['standing_order','crew']);
  change('escalation',2,[
    'A patrol gives temporary guard',
    'at one holding. It helps most',
    'against Wilds and Crime.',
    '',
    'At Service and patrols, press',
    'Right for hire and permanent',
    'works. Review the odds',
    'and price before you sign.'
  ],['hazards','authority']);
  change('regent',0,[
    'In Saint Orra you add 3 guard',
    'to a ward against rival bids.',
    'While away, the regent adds',
    'their authority instead.',
    '',
    'Choose a regent in Staff.',
    'Check vote guard before you',
    'leave town.'
  ],['posting','standing']);
  change('journal',2,[
    'Loading a saved shift',
    'takes you back to that record.',
    'Restoring gives up unsaved',
    'work once you confirm.',
    '',
    'A new deed leaves the old',
    'journal intact until you save',
    'the new House.'
  ],['guided','quarter_hours']);
  change('regional_map',1,[
    'Pits, Depot, Relay, Orra,',
    'Chapel and the mountain lie',
    'near the heart of the map.',
    'Survey leads are filed in',
    'the Casebook.',
    '',
    'Outer stations await a',
    'railway and a charter.'
  ],['casework','outlying']);
  change('survey',0,[
    'Read the Casebook to find',
    'a lead and its evidence.',
    'Visit the named location.',
    'Read any offered terms.',
    '',
    'A site survey can still bring',
    'a sample or money. A report',
    'is different from a verdict.'
  ],['casework','regional_map']);
  change('survey',1,[
    'The receipt shows what you',
    'found or spent. A signed',
    'account may open a new lead.',
    '',
    'Return to the file to check',
    'what to follow next. Allow',
    'time for the journey.'
  ],['quarter_hours','casework']);
  change('travel_time',2,[
    'After the drum repair, 16',
    'live ticks fill a mine quarter.',
    'At 64 ticks, a shift ends.',
    '',
    'Signed orders use a separate',
    'clock. Four paid quarters',
    'close a shift. Reading the',
    'books pauses the live mine.'
  ],['command','quarter_hours']);
  change('depot',0,[
    'Lease Iron Depot. Keep it',
    'open to save one shift on',
    'roads over two hexes.',
    '',
    'A working link helps freight.',
    'Read the route and terms',
    'in the Railway ledger.'
  ],['travel_time','freight_orders']);
  change('first_note',2,[
    'Two debts on the books?',
    'Wages and vital repairs can',
    'leave up to $48 in pit arrears.',
    'The drum has its own note.',
    '',
    'A later city loan draws on',
    'the House. Family advances',
    'come back to the House.'
  ],['pit_credit','city_credit']);
  change('city_credit',0,[
    'In Saint Orra, open Letters',
    'of credit. One city loan at',
    'a time plus a founding note.',
    'Bank   $48 in, $56 due.',
    '$4 each shift. Term 16.',
    'Club   $90 in, $126 due.',
    '$7 each shift. Term 19.',
    'The Marquis takes one sum.'
  ]);
  change('city_credit',2,[
    'Short of an instalment?',
    'A late Bank or Club term adds',
    '$5 and 1 Heat. You gain three',
    'shifts and can lose standing.',
    '',
    'Check Debts & advances before',
    'travel or a new lot. Work the',
    'quay for $9 in one shift.'
  ],['standing','quarter_hours']);
  change('lending',0,[
    'In a ward, lend to its family.',
    'Or open Debts & advances.',
    'Pay $26 from House cash.',
    'One note per family at once.',
    '',
    'After four shifts the family',
    'pays automatically. You can',
    'also gain 1 leverage.'
  ],['leverage','quarter_hours']);
  change('heat',0,[
    'At 4 Heat rivals press harder.',
    'At 6, the next prices rise.',
    'Politics and Crime pressures',
    'rise with Heat.',
    '',
    'Lose 1 Heat each seventh shift.',
    'Repeat theft at 8 or more can',
    'start a hearing in five shifts.'
  ],['exchange','hazards']);
  change('exchange',0,[
    'For sale counts their stock.',
    'Held counts your own goods.',
    'Sold means no stock for sale.',
    '',
    'Ask is the price to buy one.',
    'Bid is the price to sell one.',
    'Each signed lot takes one',
    'quarter from the House clock.'
  ],['quarter_hours','heat']);
  change('exchange',1,[
    'Open a buy or sell quote for',
    'one unit. Left or Right changes',
    'the lot by 1. Up or Down changes',
    'it by 10.',
    '',
    'Check the first and last price,',
    'then the total. A signs the lot.',
    'B leaves it unsigned.'
  ],['quarter_hours','recipe_map']);
  change('exchange',2,[
    'Read the forecast for the',
    'bulletin, Council orders and',
    'demand from recent freight.',
    '',
    'A sale lot fills the shelves',
    'unit by unit. Later units can',
    'bring less cash. A buy lot can',
    'cost more per unit as stock falls.'
  ],['freight_orders','standing']);
  entries.get('exchange').pages.push(leaf('DOCK',[
    'The seven goods keep their',
    'marks beside their names.',
    'Ore, crystals and a drop',
    'mark Cinder, Salt and Ichor.',
    '',
    'A pane, bottle, helix and',
    'wafer mark Glass, Tonic,',
    'Coil and Seal.'
  ],'recipe_map','bunker'));
  change('cinder',0,[
    'Glass and Coil recipes use',
    'Cinder. The boiler burns',
    'coal from the mine bunker.'
  ],['glass','bunker']);
  change('coil',1,[
    'Engine Hall needs Metallurgy',
    'I and one Glass. Add Cinder',
    'to make a Coil. Guests pay',
    '$4. Owners work free by hand.',
    '',
    'A steward pays $1 per batch',
    'unless the Governor is fitted.',
    'Store up to 99.'
  ]);
  change('seal',1,[
    'At Seal Court use 1 Coil and',
    '1 Tonic. Learn Binding I in',
    'the Patent Book first.',
    '',
    'Guests pay $4. Owners work',
    'free. A steward can make one',
    'each shift for $1. Store 99.'
  ]);
  change('commission',0,[
    'Open Commission in the city.',
    'Deliver 1 of the named good.',
    'The Club pays the quote and',
    'adds 1 leverage, up to 99.',
    '',
    'The order takes 1 shift. It uses',
    'the same stamp as freight.',
    'A new book renews the stamp.'
  ],['house_tenders','quarter_hours']);
  change('recipe_map',1,[
    'One of each input per batch.',
    '',
    'Cinder + Salt makes Glass.',
    'Salt + Ichor makes Tonic.',
    'Glass + Cinder makes a Coil.',
    'Coil + Tonic makes a Seal.',
    '',
    'A plain Seal from raw stock',
    'needs 2 Cinder, 2 Salt, 1 Ichor.',
    'Four guest fees cost $16.',
    'Study Metallurgy, then Binding.'
  ],['college','seal']);
  change('standing_order',0,[
    'Lease the workshop. Appoint',
    'a steward and meet the study',
    'requirement for its goods.',
    'Choose Order each shift.',
    '',
    'A living officer at open works',
    'tries one batch per shift.',
    'Stop the order to save inputs.'
  ],['company','college']);
  change('sockets',0,[
    'Lease an open workshop.',
    'Choose Refine, then Machine',
    'sockets. Check the part',
    'and study on each plate.',
    '',
    'A fit spends House cash,',
    'one part and a quarter.',
    'Each fitting stays in place.'
  ],['refinery','factory']);
  change('refinery',0,[
    'Glassworks',
    'Twin mould   $16 + 1 Glass.',
    'No study. Up to 2 Glass for',
    '1 Cinder and 1 Salt.',
    'Cutting wheel   $9 + 1 Tonic.',
    'Metallurgy I. The optician',
    'pays $4 for chips per batch.'
  ]);
  change('refinery',1,[
    'Physic Row',
    'Twin phial   $18 + 1 Glass.',
    'No study. Up to 2 Tonic for',
    '1 Salt and 1 Ichor.',
    'Cold still   $9 + 1 Coil.',
    'Metallurgy I. Quiet Tonic.',
    'It waives the $1 batch fee.'
  ]);
  change('factory',0,[
    'Engine Hall',
    'Governor   $12 + 1 Glass.',
    'Metallurgy I. No Coil tremors',
    'or $1 standing order charge.',
    'Scrap press   $14 + 1 Coil.',
    'Binding I. The tramway buys',
    'the ends for $6 per batch.'
  ]);
  change('factory',1,[
    'Seal Court needs Binding I.',
    'Proof die   $10 + 1 Seal.',
    'It can take your last Seal.',
    'Hand batches earn 1 leverage',
    'with the die fitted.',
    'Crown stamp   $12 + 1 Coil.',
    'The Mint pays $10 per batch',
    'for the crest.'
  ]);
  change('college',0,[
    'At College, open Patent Book.',
    'The Industry branch has',
    'Metallurgy and Binding.',
    '',
    'Metallurgy I opens Coils.',
    'Binding I opens Seals and',
    'needs Metallurgy I. Study the',
    'terms before paying.'
  ],['research','recipe_map']);
  change('college',1,[
    'Public mills stock Exchange',
    'as the city grows. Check',
    'prices and forecast.',
    '',
    'Public study alone unlocks',
    'no recipe at your own bench.'
  ],['exchange','commission']);
  change('support',0,[
    'An open ward you lease gets',
    'one vote at 3 support. It can',
    'hold up to 5 support.',
    '',
    'Canvass buys 1 support in a',
    'shift. Base fee is $10 plus $2',
    'per point you hold. Check ward',
    'standing and the quote first.'
  ],['standing','vote']);
  change('vote',1,[
    'Every six shifts a rival tests',
    'one ward with support. A bid',
    'is 2 to 5, or 3 to 6 at Heat 4.',
    '',
    'Match the bid with vote guard',
    'to keep the support point.',
    'Patrols, frontage, standing',
    'and the Envoy can help.'
  ],['standing','services']);
  change('surety',0,[
    'Council counts open pits by',
    'the last signed reports.',
    'It requires surety for each',
    'open statement short of two.',
    '',
    'Bank standing, Banking study,',
    'frontage and some heirlooms',
    'affect the quote.'
  ],['statements','inheritance']);
  change('surety',1,[
    'Example at the base rate',
    '',
    'Last reports       Bond due',
    'All stopped                 $36',
    'One open                    $18',
    'Two open                      $0',
    '',
    'Two working statements are',
    'enough. The third may be idle.',
    'The bond cannot replace the',
    'second lease itself.'
  ]);
  change('blocks',1,[
    'One shift buys a block.',
    'Rent pays $1 per pair or',
    'part, up to $2 per support.',
    'Blocks 2 and 5 add support.',
    '',
    'Idle wards with more than',
    'three blocks pay upkeep.',
    'A working batch waives it.'
  ],['services','standing_order']);
  change('services',0,[
    'On your block pick Sponsor',
    'service. Pay $6 plus one good.',
    'A ward funds one local site.',
    '',
    'No support or a closure?',
    'Rents and service stop.',
    'Review the price and result',
    'before moving a service.'
  ],['privileges','standing']);
  change('privileges',2,[
    'Bank frontage lowers surety.',
    'Standing and the Banking',
    'patent can change it further.',
    'Council still needs two leases.',
    '',
    'Club frontage cools Heat.',
    'Look at the service and',
    'standing before changing it.'
  ],['surety','standing']);
  change('clock',0,[
    'Check the crisis clock before',
    'you study, trade or travel.',
    '',
    'The House counts paid quarters.',
    'In live command the mine has',
    'its own 64-tick shift clock.'
  ],['quarter_hours','chapel']);
  change('tremors',0,[
    'Tremors rise as shifts pass.',
    'Mining and workshop batches',
    'can raise them faster.',
    '',
    'Check Tremors when planning',
    'more work. The awakening',
    'also needs new leases and',
    'live Council votes.'
  ],['awakening','quarter_hours']);
  entries.get('chapel').pages[1].known=[
    'Known   Extra time',
    '',
    'At 28 shifts or fewer, an',
    'offering buys 5 shifts plus',
    '1 for each Chemistry rank.',
    '',
    'Check the Tonic due on the',
    'quote. An oath costs 1 Tonic.'
  ];
  change('ascent',0,[
    'Only a Lord Provost passes',
    'the lock at the summit.',
    'Check the path before travel.',
    '',
    'Case evidence and heirlooms',
    'can help at the summit.',
    'Check your supplies and time',
    'before leaving Saint Orra.'
  ],['casework','election']);
  change('resolve',0,[
    'A rite starts with 4 resolve.',
    'Add your filed Council votes,',
    'Binding rank and 1 for a living',
    'regent. An heirloom may add more.',
    '',
    'Warding can lower harm. Check',
    'starting resolve and tolls',
    'before you begin a rite.'
  ],['inheritance','leverage']);
  change('rail_fares',0,[
    'Central Station (G7) has',
    'the timetable and rail tools.',
    '',
    'Connect stops to Saint Orra.',
    'The first brings $1 a shift.',
    'The fourth raises it to $2.'
  ]);
  change('rail_lift',0,[
    'Plot between two stations',
    'with a direct line. Check',
    'the fares, the new route and',
    'the orders you will lose.',
    '',
    'Lifting track takes one shift.',
    'You get one third of its',
    'current price, rounded down.'
  ]);
  change('freight_orders',2,[
    'Sales require your order.',
    'Compare current stock and',
    'Next train loads. Empty?',
    'The buyer waits.',
    '',
    'Suspend to keep a Coil or',
    'Tonic for a Seal or tender.'
  ],['house_tenders','recipe_map']);
  change('house_tenders',0,[
    'Open Freight tenders. Each',
    'ward offers a load of Glass,',
    'Tonic, Coil or Seal.',
    'A family has one stamp per book.',
    '',
    'Check the destination, route',
    'and closing shift before you',
    'buy goods or build a railway.'
  ],['charters','quarter_hours']);
  change('house_tenders',2,[
    'A working ward service can',
    'raise the pay for a port sale.',
    'A service suited to the buyer',
    'adds the most.',
    '',
    'Check the charter, fee and',
    'current produce bonus before',
    'you buy stock or lay rails.'
  ],['exchange','services']);
  change('house_tenders',3,[
    'Sponsor in the family ward',
    'if you lease it, it is open',
    'and support is below 5.',
    '',
    'Read the cash, support and',
    'standing on the quote. A',
    'rival may undo support in',
    'the same shift.'
  ],['standing','vote']);
  change('command',0,[
    'Enter the mine to work it.',
    'The live dial advances one',
    'quarter every 16 field ticks.',
    'At 64 ticks, a shift ends.',
    '',
    'Menus pause the live mine.',
    'Signed orders have their own',
    'quarter clock in the books.'
  ]);
  change('till',0,[
    'The cash bar shows the mine till.',
    'Its line marks unpaid bills',
    'plus $4 per hand for payday.'
  ],['reserve','accounts']);
  change('alerts',0,[
    'A ! by cash means unpaid bills.',
    'A ! at Threats means one or',
    'more creatures are active.'
  ]);
  change('dividends',0,[
    'Live truck sales pay the pit.',
    'After a sale while you are away,',
    'the mine keeps the next field',
    'payroll plus $6 if it can.',
    '',
    'With 1 hand and $52 after costs,',
    'the mine keeps $10. The House',
    'gets $42 with the report.'
  ]);
  change('city_map',0,[
    'Choose City in Core under Go.',
    'Sign a visit if you need to',
    'travel to Saint Orra.',
    '',
    'Move the map pointer with the',
    'D-pad. A inspects a lot or',
    'opens a door from the street.',
    'Walking in town costs no time.'
  ]);
  change('city_map',1,[
    'Go has the Street directory.',
    'A+B switches the city lens.',
    '',
    'Central Station is at G7.',
    'Find timetables and rail there.',
    "Visit Saint's Well (E7) for",
    'Bell, Stag and Moth cases.'
  ]);
  change('journal',0,[
    'Start opens the Journal.',
    'After fitting the drum, choose',
    'Save to cartridge when ready.',
    'Wait for the seal to turn off.',
    '',
    'Next time, choose Enter and',
    'Resume the House to start',
    'from the saved record.'
  ]);
  change('rail_petition',0,[
    'Find Region in Core under Go.',
    'Press A on a station for',
    'its rail options.',
    '',
    'Choose Plot a line from here.',
    'Move to a second station.',
    'A opens the route quote.',
    'A+B changes map scale.'
  ]);
  change('rail_petition',1,[
    'Read the fare and route changes.',
    'Pay $10 for both ends, $3 per',
    'hex and any works on the route.',
    '',
    'Each Logistics rank saves $1',
    'on a line to Saint Orra.',
    'Building takes one shift.',
    'B leaves the quote unsigned.'
  ]);
  change('charters',0,[
    'Open the Charter register.',
    'Compare the twelve ventures.',
    '',
    'Each entry gives a map address.',
    'Open a stop to see its stock,',
    'charter terms and the time',
    'to get there.'
  ]);
  change('house_tenders',1,[
    'Open an offer and check the',
    'rail route. Direct tenders use',
    '1 unit. A port sale uses 2.',
    '',
    'The quote shows work, fees',
    'and time in advance. Check',
    'the receipt when you sign.',
    'B leaves the quote unsigned.'
  ]);
  change('relay',1,[
    'A letter keeps its arrival day',
    'unless you visit the holding.',
    'Check Next mail for the date.',
    '',
    'An owned and open Dove Relay',
    'adds 3 guard against Wilds',
    'and Crime at other holdings.'
  ]);
  change('creatures',0,[
    'Aim at a living creature.',
    'Press A for the square orders.',
    'Choose Info and press A.'
  ]);
  change('fungus',0,[
    'The squat cap moves every',
    '4 ticks. A blow deals 2 damage.',
    'Read Info for its target.'
  ]);
  change('vine',0,[
    'The vine can move every',
    '3 ticks. A blow deals 1 damage.',
    'Read Info for its target.'
  ]);
  change('ooze',0,[
    'The ooze can move every',
    '6 ticks. A blow deals 4 damage.',
    'Read Info for its target.'
  ]);
  change('first_shift',0,[
    'Sign the deed. Follow a cart',
    'from the drill to the lift.',
    'Watch the mine cash grow.',
    '',
    'Before the first repair, tap B',
    'for the introduction and a ride',
    'to Saint Orra. The first',
    'drum can break while away.'
  ]);
  change('first_shift',1,[
    'Use the D-pad to pick a place.',
    'A opens the highlighted place.',
    'Central Station takes you home.'
  ]);
  change('return_house',0,[
    'Before the first repair, tap B',
    'in the pit for the introduction',
    'and a ride to Saint Orra.',
    '',
    'In town, use the D-pad to mark',
    'Central Station. Press A to',
    'enter. Choose the first action',
    'to ride back to the pit.'
  ]);
  change('return_house',1,[
    'Aim at the lift and press A.',
    'Choose Repair. Confirm the $12.',
    'Start opens the Journal to save.'
  ]);
  entries.get('town_street').aliases = ['Central Station','First town map','Rider'];
  change('town_street',0,[
    'Use the D-pad to pick a place.',
    'Press A to enter your choice.',
    '',
    'Exchange Bank, the Cinder Club',
    "and Saint's Well offer credit.",
    'To ride home, enter Central',
    'Station and choose its first',
    'action.'
  ]);
  change('town_street',1,[
    'The pit keeps working as you',
    'look around at first. At mine',
    'tick 32, the drum breaks.',
    '',
    'Wait on the city map for news',
    'from Inez. Select opens Core.',
    'Start opens the Journal.'
  ]);
  change('gallery',0,[
    'On a gallery row, choose Tunnel.',
    'At row 8, a cut 2 cells from',
    'the shaft costs $2. At row 16,',
    'a cut 3 cells out costs $4.',
    '',
    'Depth adds $1 in this example.',
    'The third cell adds $1 more.',
    'Check the quote before A.'
  ]);
  change('posting',0,[
    'Open the officer or the holding',
    'to pick a post. See who holds',
    'it and compare authority',
    'before you sign.',
    '',
    'Moving an officer leaves the',
    'old post empty. Recalling them',
    'keeps them on the staff.'
  ]);
  change('statements',2,[
    'Use Left and Right to change',
    'tabs on a statement. On file',
    'shows the steward at the last',
    'report.',
    '',
    'Read Dispatches for new mail.',
    'Opening the Codex leaves any',
    'unread mail in place.'
  ]);
  change('glass',2,[
    'Exchange can stock Glass from',
    'shift 5. Engine Hall uses one',
    'Glass per Coil.',
    '',
    'Glass also fits both twin',
    'machines and the Governor.',
    'Check your stock before you',
    'take a commission.'
  ]);
  change('tonic',2,[
    'Exchange can stock Tonic from',
    'shift 5. Keep some for a Seal,',
    'a Cutting wheel or Ash Chapel.',
    '',
    'A commission can ask for',
    'one Tonic. Check what the',
    'Chapel or summit still needs.'
  ]);
  change('coil',2,[
    'Exchange can stock Coil from',
    'shift 13. Seal Court uses one',
    'Coil with one Tonic.',
    '',
    'Coil also fits a Cold still,',
    'Scrap press or Crown stamp.',
    'Check the recipe before',
    'selling a Coil in a commission.'
  ]);
  change('seal',2,[
    'Exchange can stock Seals from',
    'shift 24 if you know Metallurgy',
    'or Binding. The Council checks',
    'that you hold a Seal at election.',
    '',
    'A commission or Proof die',
    'uses up a Seal. Keep one for',
    'the third summit trial.'
  ]);
  change('batch',0,[
    'Open Refine at a workshop.',
    'Use tells what the batch needs.',
    'Held is the stock you have.',
    'Yield is what the batch makes.',
    '',
    'A batch takes 2 quarters.',
    'Guests pay $4. Owners can',
    'make a hand batch for free.'
  ]);
  change('lending',1,[
    'A first note pays $34 to $41.',
    'A $37 note earns $11 over the',
    '$26 you lend.',
    '',
    'To back a renewal, the last',
    'signed report from that ward',
    'or any pit needs open works',
    'and output. Banking adds pay.'
  ]);
  change('awakening',0,[
    'The mountain wakes at 95',
    'Tremors once you have four',
    'new leases and two live votes.',
    '',
    'Election as Lord Provost also',
    'wakes it. When that happens,',
    'you have 28 shifts to act.'
  ]);
  return [...book,...additions];
}
