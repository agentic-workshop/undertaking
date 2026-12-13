// ONO-116 / ONO-127. Prices are examples or fixed published rates. A chart in
// this book never reveals a station or a hidden power from a live deed.
const entry=(key,title,aliases,icon,source,...pages)=>({key,title,aliases,icon,source,pages});
const leaf=(art,lines,...see)=>({art,lines,see});
const rail='campaign/rail.c', frontier='campaign/frontier.c';
export default [
  entry('rail_petition','Build a railway',['Plot a line','Railway petition','Commission this line'],
    'RAIL',rail,
    leaf('ATLAS',[
      'Select opens the House desk.',
      'Pick Regional map. Press A',
      'on a station, then choose',
      'Plot a line from here.',
      '',
      'Move to a second station.',
      'A+B shows all twenty stops.',
      'A opens the petition.'
    ],'regional_map','rail_costs'),
    leaf('EXPRESS',[
      'Read the before and after',
      'figures. Check which orders',
      'will start. Commission this',
      'line costs cash and a shift.',
      '',
      'B leaves the quote unsigned.',
      'B again puts the pencil away.',
      'No call to travel in person.'
    ],'rail_fares','rail_trips')),
  entry('rail_costs','Earthworks',['Terrain charge','Bridges','Cost of track'],
    'MONEY',rail,
    leaf('ATLAS',[
      'Stations cost $10 together.',
      'Pay $3 for each hex moved.',
      'Only ground between stops',
      'adds to the price.',
      '',
      'Woods and fens add $2 each.',
      'A crag, a river crossing or',
      'a split in the earth adds $4.'
    ],'rail_petition','rail_lift'),
    leaf('PAPER',[
      'Orra to the northern spa',
      '',
      'Two stations            $10',
      'Four hexes                $12',
      'One wood                    $2',
      'One river                     $4',
      'Total                          $28',
      'A bridge can save a detour.'
    ],'rail_fares','charters')),
  entry('rail_trips','Connections',['Express','Sleeper train','Change trains'],
    'TRAVEL',rail,
    leaf('EXPRESS',[
      'A direct train takes 1 shift.',
      'Change once and it takes 2.',
      'Longer routes take 3.',
      'You can still use a faster',
      'road. Read Trip to compare.',
      '',
      'Tracks must meet at a stop',
      'to exchange passengers.'
    ],'travel_time','rail_petition'),
    leaf('RAIL',[
      'A distant mine writes by',
      'the fastest road or train.',
      'Then allow a shift to put',
      'the letter in your hands.',
      '',
      'Relay saves time on top.',
      'A letter already on the way',
      'keeps its arrival date.'
    ],'relay','statements')),
  entry('rail_fares','Passenger fares',['Railway ledger','Orra loops','Orra stops'],
    'RAIL',rail,
    leaf('DESK',[
      'Select, then Railway ledger.',
      'Turn right for rates to each',
      'station. A line can pay you',
      'even while you are away.',
      '',
      'Connect stops to Saint Orra.',
      'The first brings $1 a shift.',
      'The fourth brings it to $2.'
    ],'rail_petition','rail_trips'),
    leaf('EXPRESS',[
      'Count up to three stops per',
      'dollar. Leave Orra itself out.',
      'Join two stops already on',
      'that network to make a loop.',
      '',
      'The first two loops each add',
      '$1 a shift. All 19 stops and',
      'two loops bring $9 a shift.'
    ],'rail_lift','house_tenders')),
  entry('rail_lift','Lift a line',['Sell track','Scrap value','Cut off'],
    'RAIL',rail,
    leaf('RAIL',[
      'Plot between two stations',
      'with a direct line. Check',
      'the fares, the new route and',
      'the orders you will lose.',
      '',
      'Lift track spends a shift.',
      'One third of its cost comes',
      'back. Drop any fraction.'
    ],'rail_fares','freight_orders'),
    leaf('PAPER',[
      'An isolated stop keeps its',
      'charter but sends no goods.',
      'A new connection can wake',
      'an old order immediately.',
      '',
      'Visit the Charter register',
      'and suspend any sale you',
      'cannot afford to resume.'
    ],'rail_petition','charters')),
  entry('outlying','Outer survey',['Open ground','File report','The Reach'],
    'REGION','campaign/reach.c',
    leaf('SHORE',[
      'Outside the old survey lie',
      '186 hexes. A previews the',
      'road. Set out, then choose',
      'File report on arrival.',
      '',
      'A report takes one shift.',
      'The fee is $5 to $8, plus',
      '$4 at an outer station.'
    ],'survey','charters'),
    leaf('CAVE',[
      'Ash fields and crags yield',
      'Cinder. River and fen yield',
      'Salt. A split yields Ichor.',
      'A freight siding gives its',
      'own particular sample.',
      '',
      'A full shelf? The clerk buys',
      'that sample for another $3.'
    ],'salt','freight_orders')),
  entry('charters','Station charters',['Charter register','Take a charter','Local charter'],
    'JOURNAL',frontier,
    leaf('DOCK',[
      'Balance sheet opens from',
      'the House desk. Choose the',
      'Charter register. Turn pages',
      'to compare twelve ventures.',
      '',
      'Each gives a map address.',
      'Pick one to see terms or',
      'price the journey there.'
    ],'outlying','freight_orders'),
    leaf('PAPER',[
      'Go there and file a report.',
      'Take the charter for its',
      'listed fee and one shift.',
      'To work it, lay a route to',
      'Saint Orra. Branches count.',
      '',
      'From then on, manage orders',
      'in the register from afar.'
    ],'rail_petition','rail_trips')),
  entry('freight_orders','Freight orders',['Timber rent','Spa','Observatory','Suspend this order'],
    'FREIGHT',frontier,
    leaf('DOCK',[
      'Freight sidings send Cinder,',
      'Salt or Ichor, one at a time.',
      'Timber yields $4 per train.',
      'Both start when you sign.',
      '',
      'A direct line serves a stop',
      'every 3 shifts. One change',
      'takes 4. Any longer takes 5.'
    ],'charters','rail_trips'),
    leaf('LAB',[
      'A spa buys one Tonic at the',
      'Exchange price plus $10.',
      'An observatory buys a Coil',
      'at the asking price plus $13.',
      '',
      'Every glass turned to the',
      'night earns a College note',
      'and stirs one more tremor.'
    ],'college','tremors'),
    leaf('DESK',[
      'Sales require your order.',
      'Run the works, then Left.',
      'Next train loads compares',
      'orders with stock on hand.',
      'Empty? The buyer waits.',
      '',
      'Suspend to keep a Coil or',
      'Tonic for a Seal or tender.'
    ],'house_tenders','rail_lift')),
  entry('house_tenders','House tenders',['Night Mail orders','Sixth bell','Sponsor'],
    'FREIGHT','campaign/tenders.c',
    leaf('EXPRESS',[
      'Select > Railway ledger or',
      'Exchange > Commission.',
      'Choose House tenders.',
      'Glass, Tonic, Coil and Seal.',
      'One family each. One load',
      'per family per book. Stops',
      'change every sixth shift.',
      'Right shows the next book.'
    ],'commission','freight_orders'),
    leaf('ATLAS',[
      'A on a family shows terms.',
      'Find the stop or pick Quote',
      'direct line. Build at shift 11',
      'and the offer expires at 12.',
      'Ship by rail from Saint Orra.',
      'A reviews. A signs. B cancels.',
      'Either order takes one good',
      'and one shift. No favour.'
    ],'rail_petition','recipe_map'),
    leaf('PAPER',[
      'Invoice adds a train bonus',
      'to the current Exchange ask.',
      'Direct $12, one change $8,',
      'longer routes $4.',
      '',
      'Add $2 for your charter there',
      'and $4 for a working street',
      'service in the family ward.'
    ],'charters','services'),
    leaf('NONE',[
      'Sponsor in the family ward',
      'if you lease it, it is open',
      'and support is below 5.',
      'Take the ask less $6 and',
      '1 support. No bonuses.',
      '',
      'One Tonic, one vote short.',
      'Say the ask is $22. Direct',
      'with both extras pays $40.',
      'Sponsor for $16 to lift',
      'support from 2 to 3. Check',
      'the receipt. A rival can',
      'undo it in that same shift.'
    ],'support','vote'))
];
