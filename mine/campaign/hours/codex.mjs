// The illustrated Hours edition retains the older catalogue and plates.
// These replacements describe the current cartridge's public rules.
import {shelves} from '../codex/catalogue/shelf.mjs';

const leaf = (art, lines, ...see) => ({art, lines, see});
const article = (key, title, aliases, icon, source, ...pages) =>
  ({key,title,aliases,icon,source:'campaign/hours/'+source+'.c',pages});

const additions = [
  article('quarter_hours','The House clock',['Quarter shift','Read a quote'],'JOURNAL','clock',
    leaf('DESK',[
      'Four quarters make a shift.',
      'Cabinet shows the quarters',
      'elapsed. Holdings, debts and',
      'post move at the shift bell.',
      '',
      'A lot at Exchange takes one',
      'quarter. A hand batch takes',
      'two. Check each order first.'
    ],'command','travel_time'),
    leaf('PAPER',[
      'A opens a quote. Look for',
      'the purse, time and result.',
      'A signs a valid order.',
      'B leaves the quote unsigned.',
      '',
      'Reading, inspecting a map',
      'and backing out are free.'
    ],'accounts','journal')),
  article('cabinets','House cabinet',['Desk tabs','House register'],'HOUSE','cabinet',
    leaf('DESK',[
      'Select returns to Cabinet.',
      'Use Left and Right for tabs.',
      'Up and Down move and scroll.',
      'A opens. B goes back.',
      '',
      'On the map the D-pad moves',
      'in space. A inspects a site.',
      'A+B folds the map.'
    ],'controls','journal'),
    leaf('PAPER',[
      'Desk has the clock and post.',
      'Staff has people and seats.',
      'Works lists mines and travel.',
      'Trade has money and goods.',
      'Deed keeps your wider aims.',
      '',
      'A on a boxed i opens a term.',
      'B returns to that same row.'
    ],'quarter_hours','posting')),
  article('bunker','Coal bunker',['Buy sacks','Hew coal'],'FUEL','fuel',
    leaf('PIT',[
      'Every pit has its own bunker.',
      'Boilers draw from this stock.',
      'The fuel gauge counts burn',
      'time. The bunker counts sacks.',
      '',
      'Open Coal bunker at the pit,',
      'or Bunker Register on Select.',
      'Buy a lot using House cash.'
    ],'fuel','accounts'),
    leaf('CAVE',[
      'Hew coal by hand when a rig',
      'is connected and staffed.',
      'A coal load adds to the stock.',
      'Check room before mining.',
      '',
      'The Boilers patent extends',
      'the burn. Account for fuel',
      'before sending a shift gang.'
    ],'crew','research')),
  article('geology','Difficult ground',['Aquifer','Hard rock','Cavern'],'DEPTH','geology',
    leaf('CAVE',[
      'Inspect the face before work.',
      'Drainage opens a wet cut.',
      'Hard rock bars the heading.',
      'Plan a different route.',
      '',
      'Caverns open as you sink.',
      'Check the floor and rail',
      'before sending a cart.'
    ],'gallery','recovery'),
    leaf('CAVE',[
      'High grades need Heavy drills.',
      'A coal seam feeds the bunker.',
      'Look for coloured veins and',
      'read each seam at the reticle.',
      '',
      'Deep workings face more',
      'danger. Take a lamp and a',
      'staffed sentry where needed.'
    ],'ore_grades','hazards')),
  article('company','The company',['Hiring hall','Tactical kit','Loyalty'],'WORKER','leaders',
    leaf('DESK',[
      'Search the hiring hall under',
      'Staff. Choose a trade that',
      'suits the work and compare',
      'authority at the actual post.',
      '',
      'Retain a leader. Then choose',
      'one post or House office.',
      'Hands for rigs hire elsewhere.'
    ],'crew','steward'),
    leaf('PAPER',[
      'Work builds experience.',
      'Review promotion and train',
      'for the work the post needs.',
      'Equip two skills in the kit.',
      '',
      'Loyalty and corruption affect',
      'service. Check conduct before',
      'leaving a busy holding.'
    ],'posting','authority')),
  article('hazards','Danger forecast',['Darkness','Wilds','Politics','Crime'],'WARNING','risk',
    leaf('CAVE',[
      'On a holding sheet open Risk.',
      'Read Darkness and Wilds,',
      'then Politics and Crime.',
      'Open the boxed i for a remedy.',
      '',
      'Unheard of, Rare, Occasional,',
      'Frequent and Constant compare',
      'the chance of an incident.'
    ],'escalation','repairs'),
    leaf('PAPER',[
      'Severity sets the bill and',
      'the authority needed to act.',
      'An officer needs both enough',
      'authority and money.',
      '',
      'At severity 5 or more, act',
      'before the post grows colder.',
      'A far report may be old.'
    ],'authority','statements'),
    leaf('RAIL',[
      'Review Defences & fittings.',
      'A patrol is temporary. Works',
      'can give lasting protection.',
      'Check fit and hazard together.',
      '',
      'A loading crane boosts output',
      'and draws notice. Compare it',
      'with lamps or locks.'
    ],'company','recovery')),
  article('standing','Public standing',['Guilds and patrons','Audience','Making amends'],'CITY','standing',
    leaf('DISTRICT',[
      'Standing is goodwill with one',
      'family or institution. It',
      'affects terms and protection.',
      'Ward support is counted apart.',
      '',
      'Review a gift or audience.',
      'The terms show what a rival',
      'may think of your choice.'
    ],'support','leverage'),
    leaf('PAPER',[
      'If a patron turns hostile,',
      'make amends at their door.',
      'Rank and work can help.',
      'Check the wait between visits.',
      '',
      'The Chapel hears you at its',
      'own steps. Others in town.'
    ],'casework','patrons')),
  article('casework','Open a case',['Casebook','Testimony','Verdict'],'REGION','cases',
    leaf('PAPER',[
      'Open Casebook from Cabinet.',
      'Read the file and its lead.',
      'It names the evidence and',
      'where you can file it.',
      '',
      'One lead may depend on an',
      'earlier file, patent or ally.',
      'Read the quote before travel.'
    ],'survey','standing'),
    leaf('SHORE',[
      'Review the accounts offered',
      'by the witnesses. Testimony',
      'can change the terms ahead.',
      'A signed verdict closes a file.',
      '',
      'An earned heirloom goes to',
      'the Treasury. Read its use',
      'before you leave for Orra.'
    ],'inheritance','ascent')),
  article('inheritance','Earned heirlooms',['Treasury','Relics','Closing account'],'TITLES','relics',
    leaf('DESK',[
      'The Treasury keeps the relics',
      'earned from signed verdicts.',
      'Open a relic to see which',
      'office or site can use it.',
      '',
      'Check the cost and effect',
      'before spending an heirloom.',
      'Some can help in a crisis.'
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
    'Title > Read Codex.',
    'Pit > Start > Info / Codex.',
    '',
    'D-pad aims the reticle.',
    'A opens local orders.',
    'A reviews, A confirms.',
    'B returns one step.'
  ],['placement','cabinets']);
  change('controls',1,[
    'A+B swaps 1x and 3x detail.',
    'Release both to swap again.',
    '',
    'Select opens the field panel.',
    'Open Mine Status, Patent',
    'Book, Crew or Bunker Register.',
    'Return to Lift finds X10 D4.'
  ],['accounts','research']);
  change('drum',1,[
    'The first drum has a quote.',
    'It uses the till when it broke.',
    'The supplier is paid when you',
    'sign. The fitter at the lift',
    'still needs $12 from the pit.',
    '',
    'Back in town, press B for',
    'Pit Station. Enter with A.',
    'Choose Return to the mine.',
    'At the lift pick Repair.',
    '',
    'After the first repair, go to',
    'Mine Status for a later fault.'
  ],['return_house','pit_credit']);
  change('command',1,[
    'Run one shift sends a gang.',
    'Cargo in carts or the lift',
    'waits for direct command.',
    '',
    'The gang needs hands, coal,',
    'a live seam and a clear route.',
    'Check Works for the plan',
    'and the crew before signing.'
  ],['crew','recovery']);
  change('guided',1,[
    'In the House press Start.',
    'Find Tutorial in Options.',
    'Resume tips or browse a',
    'chapter at your leisure.',
    '',
    'A + marks a note already',
    'shown. Saving keeps those',
    'marks and your preference.'
  ],['journal','cabinets']);
  change('crew',0,[
    'Drills and sentries need',
    'an assigned hand to work.',
    'Hands draw pit wages.'
  ],['pit_credit','bunker']);
  entries.get('crew').pages.push(leaf('PIT',[
    'Select > Crew Register.',
    'Hire a hand with House cash.',
    'Post the hand to a station.',
    'Building it leaves it vacant.',
    '',
    'Relieve before changing post.',
    'Idle hands still draw wages.',
    'Discharge a spare to cut cost.'
  ],'company','stalled_loads'));
  change('threats',0,[
    'A lit ! means creatures',
    'are active underground.',
    'Read Hostiles for the count.'
  ],['creatures','alerts']);
  change('fuel',0,[
    'Fuel counts the longest burn',
    'left. Bunker counts sacks.',
    'See Coal bunker to resupply.'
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
      'Open Patent Book from the',
      'field panel or the Cabinet.',
      'One purchase serves all mines.',
      '24 studies in six branches.',
      '',
      'Use Left or Right for a branch.',
      'A on a study shows its ranks,',
      'prices and requirements.'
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
    'A fault in the post? Ride',
    'there for a current account.',
    'Restore service uses House',
    'cash. It can pay pit arrears.',
    '',
    'A dry seam needs fresh ore.',
    'A coal shortage needs sacks.',
    'An idle rig may need a hand.'
  ],['pit_credit','recovery']);
  replace('recovery','campaign/hours/plans.c',
    {...leaf('PIT',[
      'At a spent seam, inspect',
      'the next face and its grade.',
      'Quote a route before you dig.'
    ],'geology','repairs'),plate:'GALLERY'},
    leaf('DESK',[
      'Cabinet > Works > Mine plan.',
      'Choose Thrift, Yield,',
      'Protection or Fuel. Read',
      'the planned job and budget.',
      '',
      'A steward can do one job per',
      'shift. Visit to commission',
      'one job yourself.'
    ],'crew','company'),
    leaf('CAVE',[
      'Keep $12 House and $28 pit',
      'for a plan. Check authority,',
      'hands, steam and coal when',
      'a job stops. Read its reason.',
      '',
      'Cancel an open order to stop',
      'spending. Finished work stays.'
    ],'house_cash','bunker'));
  change('stalled_loads',0,[
    'Select > Mine Status.',
    'Read Lift load and Truck load.',
    '',
    'Cage full? Check the crane.',
    'An empty cage? Look below.',
    'Check steam, fuel and the',
    'hand assigned to the drill.',
    'A cart waits for a load.'
  ],['crew','bunker']);
  change('rail',1,[
    'Haulage improves the cart',
    'run. Rank I allows Fast cart.',
    '',
    'Fit one Fast cart along',
    'a connected run. Compare',
    'the quote and travel gain.'
  ],['cart','research']);
  change('lift',1,[
    'If the cage waits at the top,',
    'look for room at the crane.',
    '',
    'Armour rank I allows a lift',
    'upgrade. Read the quote at',
    'the lift. Armour can slow',
    'wear from creature strikes.'
  ],['crane','research']);
  change('creatures',1,[
    'Deeper ground can bring waves',
    'earlier. Bigger creatures',
    'can cover more than one cell.',
    '',
    'Check Hostiles in Mine Status.',
    'Power and staff your sentries.',
    'Use the close view to check',
    'where the damage occurred.'
  ],['crew','hazards']);
  change('accounts',0,[
    'In the pit, press Select.',
    'Open Mine Status with A.',
    '',
    'Left and Right change tabs.',
    'Compare sales, wages, coal',
    'and the pit reserve. A on a',
    'note opens its explanation.'
  ],['reserve','crew']);
  change('reserve',0,[
    'Normal builds keep $24 back.',
    'A $44 till leaves $20 to spend.',
    'Pit debt can bar new builds.',
    '',
    'Check Keep and Spend in Mine',
    'Status. An order quotes its',
    'purse before confirmation.'
  ],['recovery','pit_credit']);
  change('reserve',1,[
    'Draw surplus moves spare',
    'pit cash into House cash.',
    '',
    'Send to pit moves $24 down.',
    'Clear arrears first if work',
    'has stopped. Restore service',
    'draws from the House.'
  ],['house_cash','repairs']);
  change('pit_credit',0,[
    'Wages and vital repairs use',
    'the pit float, then credit.',
    'The limit is $48 in all.',
    '',
    'Turret repairs need ordinary',
    'funds. Buy coal at the bunker',
    'with House cash.'
  ],['drum','bunker']);
  change('pit_credit',1,[
    'A wage stoppage leaves a bill.',
    'In command, sales and salvage',
    'pay arrears from the pit till.',
    '',
    'No sale? Visit the holding.',
    'Open Service & patrols.',
    'Restore service pays arrears',
    'out of House cash.'
  ],['accounts','crew']);
  change('house_cash',0,[
    'Select opens the Cabinet.',
    'House cash pays for leases,',
    'patents, coal lots and hires.',
    'Each pit pays its own wages.',
    '',
    'Draw surplus in Mine works',
    'sends all above $24 to the',
    'House. Clear arrears first.'
  ],['till','quarter_hours']);
  change('house_cash',1,[
    'Send to pit puts $24 of',
    'House cash in the local till.',
    '',
    'Short? Open Run the works.',
    'One shift pays $9 at the quay',
    'or $6 with a gang elsewhere.'
  ],['recovery','city_credit']);
  change('dividends',1,[
    'Check the wage bill and coal.',
    'Allow for the opening note',
    'and the operating reserve.',
    '',
    'No sale? Check arrears, fuel,',
    'faults or a spent seam. Read',
    'the age of the last report.'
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
    'From Cabinet > Staff, open',
    'the Company register for',
    'already retained leaders.',
    '',
    'In a vacant chair no one',
    'can sign a repair bill.',
    'Hire and appoint separately.'
  ],['posting','company']);
  change('authority',0,[
    'Authority depends on trade,',
    'rank, conduct and fitted skill.',
    'Read the value at the post.',
    '',
    'A pit hand staffs a machine.',
    'A steward signs for repairs.',
    'A House office serves the',
    'estate across holdings.'
  ],['company','posting']);
  change('authority',1,[
    'Authority must meet severity',
    'after protection. Read the',
    'bill as well as the forecast.',
    '',
    'Pits pay from the local till.',
    'Other holdings pay from',
    'the House. Restore service',
    'also uses House cash.'
  ],['escalation','hazards']);
  change('posting',1,[
    'A working party still needs',
    'hands, fuel and good plant.',
    'A steward signs for recovery.',
    '',
    'Workshops need a live steward',
    'to make a standing batch.',
    'Check authority and conduct',
    'before signing the posting.'
  ],['standing_order','crew']);
  change('escalation',2,[
    'A patrol guards the next',
    'risk check. It helps most',
    'against Wilds and Crime.',
    '',
    'A fitting or permanent works',
    'can change the forecast.',
    'Check the likely cause and',
    'price before you sign.'
  ],['hazards','authority']);
  change('regent',0,[
    'Your presence in Saint Orra',
    'helps defend ward support.',
    'A Regent lends authority',
    'while you are away.',
    '',
    'Choose the post from Staff.',
    'Check standing and Politics',
    'as well as the appointment.'
  ],['posting','standing']);
  change('journal',2,[
    'Options holds the tutorial',
    'and Return to saved shift.',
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
    'After the drum repair, 64',
    'ticks in command pass one',
    'House shift. Pit menus pause.',
    '',
    'House maps and books pause.',
    'A signed order can take a',
    'quarter or more. Four quarters',
    'ring the shift bell.'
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
    'In four shifts you collect the',
    'sum signed for and 1 leverage.',
    'Later news cannot change it.'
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
    'A on First to buy or sell',
    'opens a ticket at one unit.',
    'Left and Right alter by one.',
    'Up and Down alter by ten.',
    '',
    'Check first and last prices.',
    'A signs the exact lot shown.',
    'B backs out free.'
  ],['quarter_hours','recipe_map']);
  change('exchange',2,[
    'Prices and forecast shows a',
    'bidder, Council orders and',
    'freight pressure. Look again',
    'after the shift bell.',
    '',
    'A large lot moves the price.',
    'Raw and finished goods fill',
    'in different steps.'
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
    'Clinker used in recipes.',
    'Burn for Glass or a Coil.',
    'Coal goes in the pit bunker.'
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
    'At Exchange > Commission,',
    'deliver the requested good',
    'and collect the signed quote',
    'and 1 leverage in one shift.',
    '',
    'It uses the same ward stamp',
    'as a tender. Wait for a new',
    'book once the stamp is used.'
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
    'An open ward votes for you',
    'at 3 support. Hold up to 5.',
    'Canvass adds 1 in a shift.',
    '',
    'Compare the quote. Council,',
    'standing and support all',
    'matter. A rival can undo the',
    'gain during that same shift.'
  ],['standing','vote']);
  change('vote',1,[
    'Rivals move about every six',
    'shifts. Heat makes it worse.',
    'Patrols and a regent help.',
    'Your presence counts in town.',
    '',
    'Street services, standing',
    'and the Envoy can help',
    'hold support while away.'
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
    'Four quarters make a shift.',
    'Check time before study,',
    'travel or trade.',
    '',
    'When the mountain wakes,',
    'T at House cash shows',
    'the shifts left.'
  ],['quarter_hours','chapel']);
  change('tremors',0,[
    'Tea ripples in the cup long',
    'after the train has gone.',
    '',
    'Open Balance sheet in the',
    'Cabinet counting room.',
    'Find Tremors under Industry.'
  ],['awakening','quarter_hours']);
  entries.get('chapel').pages[1].known=[
    'Known   Extra time',
    '',
    'At T28 or below, an offering',
    'buys 5 shifts. Later visits',
    'can cost more Tonic.',
    '',
    'Chemistry extends protection.',
    'Your oath stays as it was.'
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
    'Votes and a living Regent',
    'lend resolve for the ascent.',
    '',
    'Binding, Warding and some',
    'heirlooms can help. Review',
    'the casebook before leaving.',
    'Check the terms on arrival.'
  ],['inheritance','leverage']);
  change('rail_fares',0,[
    'Cabinet > Works > Rail and',
    'roads opens the Rail ledger.',
    'Compare rates to each stop.',
    '',
    'Connect stops to Saint Orra.',
    'The first brings $1 a shift.',
    'The fourth brings it to $2.'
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
    'Open Freight tenders from',
    'Cabinet > Works, or from',
    'Exchange > Commission.',
    '',
    'Glass, Tonic, Coil and Seal.',
    'One load per family per book.',
    'Check the stop, rail route',
    'and closing shift.'
  ],['charters','quarter_hours']);
  change('house_tenders',2,[
    'Check the invoice for the',
    'rail route and charter bonus.',
    'A working street service can',
    'improve the family terms.',
    '',
    'Read recent trade and the',
    'consignment quote before',
    'buying stock or laying rail.'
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
  return [...book,...additions];
}
