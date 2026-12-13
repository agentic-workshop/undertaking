// ONO-090. The running example follows one House from its first bank
// visit to a guest bench. Quotes vary. No live ledger enters the book.
const entry = (key, title, aliases, icon, source, ...pages) =>
  ({key, title, aliases, icon, source, pages});
const leaf = (art, lines, ...see) => ({art, lines, see});
const founding = 'house/story.c';
const council = 'campaign/council.c';
const trade = 'campaign/trade.c';
const fittings = 'campaign/socket.c';

export default [
  entry('first_note', 'Opening agreement', ['First note', 'Two debts', 'Founding loan'],
    'JOURNAL', founding,
    leaf('PAPER', [
      'The lift is still. In town,',
      'choose the Bank, Club or',
      "Saint's Well. The supplier takes",
      'the drum price at signature.',
      'The rest goes to the pit.',
      'Example. Of a $64 advance,',
      'a $52 drum leaves $12 for',
      'the fitter at the lift.'
    ], 'drum', 'bank'),
    leaf('DESK', [
      'The first pit pays from sales.',
      'Round each cash share down,',
      'at least $1 up to the balance.',
      'To pay early, visit the first',
      'pit. In Opening agreement,',
      'Settle now spends House cash.',
      'The Well takes cargo alone.'
    ], 'till', 'tithe'),
    leaf('DESK', [
      'Two debts on the books?',
      'Wages, vital coal and repairs',
      'can leave up to $48 in pit',
      'arrears. The drum needs its',
      'own agreement. In Saint Orra',
      'a later city loan draws on',
      'the House. Lend to a family',
      'and the debt runs your way.'
    ], 'pit_credit', 'city_credit'),
    leaf('EXCHANGE', [
      'What can the pit spare?',
      'On a $15 sale with plenty',
      'still owed, the Bank takes',
      '$3, the Club $7, the Well',
      'all $15. Running costs still',
      'fall on the pit. Read the',
      'deed before signing.'
    ], 'club', 'tithe')),

  entry('bank', 'Exchange Bank', ['Growth note', 'Repair note', 'Inspection'],
    'MONEY', founding,
    leaf('BANK', [
      'Lady Vale asks what the',
      'money is for. An answer can',
      'cost more than the drum.'
    ], 'first_note', 'city_credit'),
    leaf('PAPER', [
      'Founding rates vary by deed.',
      'Repairs bring $64. Return',
      '$72, $76 or $84. Expansion',
      'brings $80. Return $84, $88',
      'or $96. The Bank takes a',
      'quarter of first pit sales.',
      'Check the offer for the sum',
      'your House must repay.'
    ], 'first_note', 'club'),
    {...leaf('PIT', [
      'Sale two may test Growth.',
      'Have more drills installed',
      'than at signing or owe $40 more.'
    ], 'drill', 'first_note'), plate:'DRILL'}),

  entry('club', 'Cinder Club', ['Club note', 'Mr Bell', 'Theft'],
    'MONEY', founding,
    leaf('CLUB', [
      'Mr Bell offers $88 for the',
      'broken lift. He takes half',
      'of each first pit sale.'
    ], 'first_note', 'bank'),
    leaf('DISTRICT', [
      'The first debt is $112,',
      '$128 or $136 by deed.',
      'Later, his city loan brings',
      '$90 and 2 Heat. Return $126.',
      'A third offer, theft, brings',
      '$34 and 4 Heat in one shift.',
      'After three thefts the door',
      'to the warehouse is barred.'
    ], 'city_credit', 'heat')),

  entry('tithe', "Saint's Well", ['Tithe', 'Old Well', 'Missing sample', 'Payment in kind'],
    'FREIGHT', founding,
    leaf('CAVE', [
      'The Well advances $80.',
      'It takes the first three',
      'shipments from the first pit,',
      'samples and all. A full truck',
      'counts as one load. Cash cannot',
      'buy out the vow. Keep money',
      'for wages until the fourth',
      'sale brings in coin.'
    ], 'first_note', 'truck_sales')),

  entry('city_credit', 'City loans', ['City credit', 'Borrowing', 'Missed payment', 'Settle city debt'],
    'MONEY', council,
    leaf('EXCHANGE', [
      'In Saint Orra, seek financing.',
      'One city loan at a time, even',
      'with a founding note open.',
      'Bank   $48 in, $56 due.',
      '$4 each shift. Term 16.',
      'Club   $90 in, $126 due.',
      '$7 each shift. Term 19.',
      'The Marquis takes one sum.'
    ], 'patrons', 'first_note'),
    leaf('DESK', [
      'Example. The Bank lifts $32',
      'of House cash to $80. After',
      'four full payments you owe',
      '$40. Fourteen pay it off.',
      'City debts and customs take',
      'cash before family notes pay.',
      'To pay early, use Settle city',
      'debt in town under Debts.'
    ], 'lending', 'heat'),
    leaf('PAPER', [
      'Short of an instalment?',
      'The lender waits for the',
      'full amount. Miss one at',
      'term and the Bank or Club',
      'adds $5 and 1 Heat, then',
      'allows three more shifts.',
      'Watch Term left. Work the',
      'quay for $9 in a shift.'
    ], 'exchange', 'patrons')),

  entry('patrons', 'The Marquis', ['Patron', 'Political debt'],
    'CITY', council,
    leaf('CROWN', [
      'His lordship advances $70.',
      'In twelve shifts he calls',
      'for $84 from the House.',
      'If short, lose all support',
      'in your strongest ward to',
      'clear the debt. You keep the',
      'lease. With no support left,',
      'expect fees and more Heat.'
    ], 'city_credit', 'support')),

  entry('lending', 'Family advances', ['Lending', 'Renewal', 'Buy a favour'],
    'MONEY', trade,
    leaf('DESK', [
      'In a ward, lend to its family',
      'even as a guest. Or press',
      'Right in Debts & advances.',
      'Pay $26 from House cash.',
      'One note per family at once.',
      'In four shifts collect the',
      'sum signed for and 1 leverage.',
      'Later news cannot change it.'
    ], 'leverage', 'house_cash'),
    leaf('PAPER', [
      'First note? Each family pays',
      '$34 to $41. A $37 example',
      'leaves $11 profit on $26.',
      'To renew at that rate, check',
      'the latest signed reports.',
      'Any pit or this very ward',
      'must be open with output.',
      'Rent alone buys no credit.'
    ], 'statements', 'standing_order'),
    leaf('DISTRICT', [
      'No signed output? The family',
      'still takes $26 but returns',
      'just $22 in four shifts.',
      'That buys 1 leverage for $4.',
      'If you need a profit instead,',
      'wait for fresh figures before',
      'signing the next note.'
    ], 'support', 'statements')),

  entry('leverage', 'Leverage', ['Call in a debt', 'Favours'],
    'TITLES', council,
    leaf('CROWN', [
      'A favour owed to your House.',
      'Earn 1 when a family pays,',
      'on a commission or a pact.',
      'With a Proof die each Seal',
      'made by hand earns 1 too.',
      'Hold up to 99. Use 1 to call',
      'in a debt, 2 to quash a writ',
      'or 1 to ease the climb.'
    ], 'lending', 'support'),
    leaf('DISTRICT', [
      'If the clerk has a writ,',
      'weigh the time left against',
      'the four shifts to collect',
      'a note. A commission earns',
      'leverage at once but costs',
      'a shift before you can act.'
    ], 'heat', 'commission')),

  entry('heat', 'Heat', ['Writ', 'Garnishment', 'Customs', 'Hearing'],
    'WARNING', council,
    leaf('DISTRICT', [
      'How closely the city watches.',
      'At 4 Heat rivals press harder.',
      'At 6 the next prices rise $2',
      'and sellers get $3 below ask',
      'instead of $2. Lose 1 Heat',
      'each seventh shift. A repeat',
      'theft at 8 or more can start',
      'a hearing in five shifts.'
    ], 'club', 'exchange'),
    leaf('PAPER', [
      'In Debts, count from the theft.',
      'In town, Quash writ costs 2',
      'leverage before the hearing.',
      'Too late? The bill is three',
      'times Heat plus $20 per theft',
      'after the first. Customs takes',
      'up to $5 each shift. A writ',
      'quashed leaves old fines due.'
    ], 'leverage', 'city_credit')),

  entry('exchange', 'The Exchange', ['Market', 'Sold', 'Buy inputs', 'Prices', 'Trade lots', 'Sell in bulk', 'Quantity'],
    'GOODS', trade,
    leaf('EXCHANGE', [
      'At the heart of Saint Orra,',
      'pick a good. For sale counts',
      'their stock. Held counts yours.',
      'Sold means their shelf is bare.',
      'Buy one spends House cash.',
      'Sell one pays $2 below the ask,',
      'or $3 below at 6 Heat or more.',
      'Neither takes a shift.'
    ], 'heat', 'privileges'),
    leaf('DOCK', [
      'On Buy one or Sell one, A',
      'trades one. Left quotes the',
      'largest lot. Right starts at 1.',
      'Left or Right changes by 1.',
      'Up adds 10. Down takes 10 off.',
      'Check Held and Cash. A signs',
      'the whole lot. B cancels or',
      'closes the receipt.'
    ], 'charters', 'heat'),
    leaf('DOCK', [
      'Prices move with the deed,',
      'local trade, stock and shocks.',
      'Raw goods restock by shift.',
      'Later, public mills send goods',
      'on even shifts. Check again.',
      'Each shelf holds 99 of a kind.',
      'Sell to make room. Excess by',
      'post fetches only $2 apiece.'
    ], 'college', 'recipe_map')),

  entry('cinder', 'Cinder', ['Black grit'],
    'CINDER', trade,
    {...leaf('PIT', [
      'Hot clinker from the seam.',
      'It ticks in the coal scuttle.',
      'Burn it for Glass or a Coil.'
    ], 'glass', 'coil'), plate:'CINDER'},
    leaf('PIT', [
      'Find the Cinder pit by Source',
      'on the Recipe map. Its name',
      'varies by deed. Freight sends',
      'samples. Or buy at Exchange',
      'for the ask, no study or fee.',
      'Keep up to 99. Burn one with',
      'Salt at Glassworks for Glass',
      'or Glass at Engine Hall for Coil.'
    ], 'glass', 'coil')),

  entry('salt', 'Salt', ['Salt crystals'],
    'SALT', trade,
    {...leaf('DOCK', [
      'Pale crystals cut from rock.',
      'They weep in a sealed jar.',
      'Glass and Tonic both need Salt.'
    ], 'glass', 'tonic'), plate:'SALT'},
    leaf('DOCK', [
      'Read Source on the Recipe map',
      'for this deed. The Salt pit',
      'sends freight samples. Or pay',
      'the Exchange ask, no study',
      'or fee. Keep up to 99. Add one',
      'to Cinder at Glassworks for',
      'Glass or to Ichor at Physic Row',
      'for Tonic.'
    ], 'glass', 'tonic')),

  entry('ichor', 'Ichor', ['Pit blood'],
    'ICHOR', trade,
    {...leaf('CAVE', [
      'Pit blood. A thick red seep',
      'that climbs the sides of a',
      'glass. Salt binds it in Tonic.'
    ], 'tonic', 'salt'), plate:'ICHOR'},
    leaf('CAVE', [
      'The red seam moves with the',
      'deed. Read Source on the Recipe',
      'map. Its pit sends samples by',
      'freight. Or pay the Exchange',
      'ask, no study or fee. Keep up',
      'to 99. At Physic Row, bind one',
      'Ichor with one Salt for Tonic.'
    ], 'tonic', 'salt')),

  entry('glass', 'Glass', ['Glassworks'],
    'GLASS', trade,
    {...leaf('MILL', [
      'Fire Cinder with Salt. Even',
      'a cup holds the shadow of',
      'the last man to raise it.'
    ], 'cinder', 'salt'), plate:'GLASS'},
    leaf('MILL', [
      'At Glassworks use 1 Cinder',
      'and 1 Salt. No study needed.',
      'Make one by hand. Guests pay',
      '$4, owners work free. A Twin',
      'mould can yield two. Keep up',
      'to 99. A steward can make a',
      'batch each shift for $1.'
    ], 'cinder', 'salt'),
    leaf('DOCK', [
      'Short of Glass? Look for',
      'stock at the Exchange after',
      'public study reaches rank 1.',
      'Engine Hall needs a pane for',
      'every Coil. Glass also fits',
      'both twin machines and the',
      'Governor. Sell spare panes',
      'or fill a commission.'
    ], 'coil', 'no_glass')),

  entry('tonic', 'Tonic', ['Physic Row'],
    'TONIC', trade,
    {...leaf('LAB', [
      'A cordial of Ichor and Salt.',
      'You sleep like the dead.',
      'A Seal takes one phial.'
    ], 'salt', 'ichor'), plate:'TONIC'},
    leaf('LAB', [
      'At Physic Row use 1 Salt and',
      '1 Ichor. No study needed.',
      'Make one by hand. Guests pay',
      '$4, owners work free. A Twin',
      'phial can yield two. Keep up',
      'to 99. A steward pays $1 per',
      'batch unless a Cold still',
      'cools the works.'
    ], 'salt', 'ichor'),
    leaf('CHAPEL', [
      'Look for Tonic at Exchange',
      'from public rank 1. Keep a',
      'phial for a Seal at Seal Court,',
      'a Cutting wheel at Glassworks',
      'or an offering at Ash Chapel.',
      'A buyer may ask for a phial',
      'by commission.'
    ], 'seal', 'chapel')),

  entry('coil', 'Coil', ['Engine Hall'],
    'COIL', trade,
    {...leaf('MILL', [
      'Wire wound on dark Glass.',
      'Left alone it hums the tune',
      'you meant to whistle.'
    ], 'glass', 'cinder'), plate:'COIL'},
    leaf('MILL', [
      'Engine Hall needs College',
      'rank 1 and a pane of Glass.',
      'Add 1 Cinder to make 1 Coil.',
      'By hand, guests pay $4 and',
      'owners work free. A steward',
      'pays $1 per batch unless the',
      'Governor is fitted. Store 99.'
    ], 'glass', 'cinder'),
    leaf('DOCK', [
      'At public rank 2 look for',
      'Coils at the Exchange. Take',
      'one to Seal Court with Tonic',
      'for a Seal. Other buyers want',
      'Coils by commission. They fit',
      'the Cold still, Scrap press',
      'and Crown stamp too.'
    ], 'seal', 'sockets')),

  entry('seal', 'Seal', ['Seal Court'],
    'SEAL', trade,
    {...leaf('CROWN', [
      'The Court stamps a wax oath.',
      'The wax beats once when the',
      'clerk takes his hand away.'
    ], 'coil', 'tonic'), plate:'SEAL'},
    leaf('CROWN', [
      'At Seal Court use 1 Coil and',
      '1 Tonic. Study to rank 2 at',
      'College. Make 1 Seal by hand.',
      'Guests pay $4, owners work',
      'free. A steward can make one',
      'each shift for $1. Store 99.'
    ], 'coil', 'tonic'),
    leaf('EXCHANGE', [
      'Public rank 3 may bring a',
      'Seal to market if your own',
      'rank is at least 1. Council',
      'asks to see a Seal and lets',
      'you keep it. A commission or',
      'a Proof die takes the Seal,',
      'even the last one.'
    ], 'election', 'factory')),

  entry('commission', 'Trade commission', ['Deliver one', 'Wanted'],
    'MONEY', council,
    leaf('EXCHANGE', [
      'Read Commission at Exchange.',
      'Bring one of the named goods.',
      'Buy it or make it. Collect',
      'the asking price plus $12',
      'and 1 leverage. Delivery',
      'advances one shift. Check the',
      'next request before making',
      'another batch. It changes.'
    ], 'recipe_map', 'leverage')),

  entry('recipe_map', 'Recipe map', ['Pipes', 'Missing input', 'Held', 'Refinery recipes'],
    'INDEX', 'campaign/borough.c',
    leaf('LAB', [
      'At College open Recipe map.',
      'Follow pipes with the D-pad.',
      'Source names the pit for each',
      'raw good. Surveys can yield',
      'samples too. Held counts what',
      'has reached your warehouse.',
      'In town, press A on a finished',
      'good to open its workshop.'
    ], 'exchange', 'batch'),
    leaf('NONE', [
      'One of each input per batch.',
      '',
      'Cinder + Salt makes Glass.',
      'Salt + Ichor makes Tonic.',
      'Glass + Cinder makes a Coil.',
      'Coil + Tonic makes a Seal.',
      '',
      'From raw stock, a single Seal',
      'by hand on plain gear needs',
      '2 Cinder, 2 Salt and 1 Ichor.',
      'Four guest fees cost $16.',
      'Study to College rank 2 first.'
    ], 'coil', 'seal')),

  entry('no_glass', 'No Glass', ['Inactive workshop', 'No room', 'Works closed'],
    'WARNING', trade,
    leaf('MILL', [
      'Open Refine at Glassworks.',
      'Read Held beside both inputs.',
      'One Cinder and one Salt must',
      'already be in your warehouse.',
      'Missing either? Buy inputs',
      'at Exchange or wait for post.',
      'At 99 Glass, use or sell one',
      'before trying another batch.'
    ], 'cinder', 'salt'),
    leaf('DISTRICT', [
      'Closed? Restore service in',
      'the ward. A guest needs $4',
      'of House cash for Make one.',
      'As owner, try a hand batch',
      'free. No study or officer',
      'needed. A working hand bench',
      'can still sit idle on orders.',
      'Check the next leaf.'
    ], 'batch', 'house_cash'),
    leaf('DESK', [
      'For a standing order, lease',
      'the works, post a living',
      'steward and choose Order each',
      'shift. Leave $1 in the House.',
      'Check for a new posting or',
      'a death. Cargo on the road',
      'counts towards 99. Wait for',
      'the signed report and goods.'
    ], 'posting', 'standing_order')),

  entry('batch', 'Hand batch', ['Make one', 'Guest fee', 'Refine', 'Use and Yield'],
    'GOODS', trade,
    leaf('MILL', [
      'Visit an open ward and choose',
      'Refine. Use is the amount',
      'spent. Held is your stock.',
      'Yield is the output. Make one',
      'and Make 2 both spend one of',
      'each input and finish at once.',
      'Guests pay $4 per batch from',
      'the House. Owners work free.'
    ], 'recipe_map', 'sockets'),
    leaf('NONE', [
      'Example from a guest book',
      '',
      'House after Bank loan      $80',
      'Advance to a family         -$26',
      'Buy 1 Cinder                  -$11',
      'Buy 1 Salt                       -$9',
      'Make one at Glassworks    -$4',
      '',
      'Left   $30 and 1 Glass.',
      'The pane cost $24 in all.',
      'On another deed, $10 Cinder',
      'and $15 Salt make it $29.',
      'Check the asks before buying.'
    ], 'lending', 'exchange')),

  entry('standing_order', 'Standing orders', ['Order each shift', 'Idle steward'],
    'WORKER', trade,
    leaf('MILL', [
      'Lease the workshop. Appoint',
      'a steward and meet its study',
      'rank. In Refine press Right.',
      'Choose Order each shift.',
      'A living officer at open works',
      'tries one batch per shift.',
      'Stop standing order ends it.',
      'Fittings stay in place.'
    ], 'posting', 'college'),
    leaf('DESK', [
      'Allow 1 of each input, room',
      'and $1 House cash per batch.',
      'The Cold still and Governor',
      'waive that fee in their works.',
      'Mail reserves shelf space.',
      'With 98 stored or on the way,',
      'even twin gear makes one.',
      'At 99 the order waits.'
    ], 'no_glass', 'sockets'),
    {...leaf('EXPRESS', [
      'The House pays on making.',
      'Output and any bonus travel',
      'with the signed report.'
    ], 'statements', 'dividends'), plate:'TRAIN'}),

  entry('sockets', 'Machine sockets', ['Fittings', 'Workshop upgrades'],
    'RESEARCH', fittings,
    leaf('MILL', [
      'Lease an open workshop.',
      'Choose Refine, then Machine',
      'sockets. Read the price, part',
      'and private rank on each plate.',
      'Each fit uses House cash and',
      'one part. It takes no shift.',
      'Both sockets can be filled.',
      'Each fitting is permanent.'
    ], 'refinery', 'factory'),
    leaf('LAB', [
      'A twin fitting can give two',
      'goods for one pair of inputs.',
      'Each unit stirs a tremor.',
      'The Cold still and Governor',
      'silence their own works.',
      'Premiums pay once per batch',
      'by hand or by post. Fitting',
      'a machine buys no inputs.'
    ], 'tremors', 'standing_order')),

  entry('refinery', 'Glass and Tonic gear', ['Twin mould', 'Cutting wheel', 'Twin phial', 'Cold still'],
    'RESEARCH', fittings,
    leaf('MILL', [
      'Glassworks',
      'Twin mould   $16 + 1 Glass.',
      'No study. Up to 2 Glass for',
      '1 Cinder and 1 Salt.',
      'Cutting wheel   $9 + 1 Tonic.',
      'Rank 1. The optician pays',
      '$4 per batch for the chips,',
      'even on a double casting.'
    ], 'glass', 'sockets'),
    leaf('LAB', [
      'Physic Row',
      'Twin phial   $18 + 1 Glass.',
      'No study. Up to 2 Tonic for',
      '1 Salt and 1 Ichor.',
      'Cold still   $9 + 1 Coil.',
      'Rank 1. No Tonic tremors.',
      'The steward works without',
      'the usual $1 batch fee.'
    ], 'tonic', 'sockets')),

  entry('factory', 'Coil and Seal gear', ['Governor', 'Scrap press', 'Proof die', 'Crown stamp'],
    'RESEARCH', fittings,
    leaf('MILL', [
      'Engine Hall',
      'Governor   $12 + 1 Glass.',
      'Rank 1. No Coil tremors or',
      '$1 standing order charge.',
      'Scrap press   $14 + 1 Coil.',
      'Rank 2. The tramway buys',
      'the ends for $6 per batch.'
    ], 'coil', 'sockets'),
    leaf('CROWN', [
      'Seal Court. Both need rank 2.',
      'Proof die   $10 + 1 Seal.',
      'It can take your last Seal.',
      'Hand batches alone earn 1',
      'leverage with this die.',
      'Crown stamp   $12 + 1 Coil.',
      'The Mint pays $10 per batch',
      'for the crest.'
    ], 'seal', 'leverage')),

  entry('college', 'Orra College', ['Private rank', 'Public study', 'Survey saving'],
    'RESEARCH', trade,
    leaf('LAB', [
      'Each private study takes one',
      'shift. Learn Coils for $20',
      'at rank 1, then Seals for',
      '$35 at rank 2. Save $6 if',
      'public rank is ahead of yours.',
      'A survey note, if held, is',
      'spent to save another $4.',
      'Read the price at College.'
    ], 'survey', 'recipe_map'),
    leaf('EXCHANGE', [
      'Public study feeds Exchange.',
      'Check stock on even shifts.',
      'Rank 1 at shift 5 allows Glass',
      'and Tonic. Rank 2 at shift 13',
      'adds Coils. Rank 3 at 24 can',
      'add Seals with private rank 1.',
      'Public study alone unlocks',
      'no recipe at your own bench.'
    ], 'exchange', 'seal')),

  entry('wards', 'Ward leases', ['Rent', 'Take the lease'],
    'CITY', 'campaign/estates.c',
    leaf('DISTRICT', [
      'Enter a workshop ward in',
      'Saint Orra. Take the lease',
      'at the price shown. Pay from',
      'the House. Prices vary.',
      'Start with 1 support, a free',
      'hand bench and the right to',
      'fit machines, post a steward',
      'and canvass for a vote.'
    ], 'support', 'sockets'),
    leaf('DESK', [
      'An open ward sends rent each',
      'shift. A new lease at grade 1',
      'earns $2. Add $1 per grade',
      'gained and $1 more with at',
      'least 2 support. The money',
      'comes by post. A steward can',
      'add workshop output with a',
      'standing order.'
    ], 'dividends', 'standing_order'),
    leaf('DISTRICT', [
      'Choose Neighbourhood. Find',
      'a block beside the workshop.',
      'Follow the price, the change',
      'in rent and the name of the',
      'service that will fit there.',
      '',
      'The right address can win',
      'you a civic privilege.'
    ], 'blocks', 'privileges')),

  entry('support', 'Ward support', ['Canvass', 'Influence'],
    'CITY', trade,
    leaf('DISTRICT', [
      'An open ward votes for you',
      'at 3 support. Hold up to 5.',
      'Canvass adds 1 in a shift.',
      'Pay $10 plus $2 for each',
      'point already held. From 1,',
      'the next point costs $12.',
      'A rival can undo the gain',
      'during that same shift.'
    ], 'wards', 'vote'),
    leaf('CROWN', [
      'Call in a debt on your lease.',
      'Use 1 leverage to gain up to',
      '2 support at once. A fresh',
      'lease can reach 3 in one',
      'stroke. At 4, gain only 1.',
      'A closed ward can owe you a',
      'favour but its vote must wait',
      'for service to return.'
    ], 'leverage', 'privileges')),

  entry('vote', 'Ward votes', ['No vote', 'Raid', 'Lost support'],
    'CITY', council,
    leaf('CROWN', [
      'At Council read Ward support.',
      'Each open leased ward with',
      '3 or more support has 1 vote.',
      'A raid suspends it. Restore',
      'service and check support.',
      'A rival can take a point.',
      'An unpaid Marquis can strip',
      'your best ward bare.'
    ], 'support', 'patrons'),
    leaf('DISTRICT', [
      'Rivals make a move about',
      'every six shifts. At 4 Heat',
      'they press harder. A steward',
      'and patrols help. Your own',
      'presence in town counts too.',
      'Before leaving, visit Council',
      'to appoint a city regent to',
      'defend your interests.'
    ], 'regent', 'election')),

  entry('surety', 'Council surety', ['Bond', 'Working pits'],
    'MONEY', 'campaign/sleeper.c',
    leaf('DESK', [
      'A bond paid to stand for office.',
      'Council counts open pits by',
      'the last signed reports, even',
      'without a shipment. Each pit',
      'short of two open costs $18.',
      'A Bank privilege cuts it to',
      '$12. Repairs count when the',
      'news reaches your books.'
    ], 'statements', 'election'),
    leaf('NONE', [
      'Example without a privilege',
      '',
      'Last reports       Bond due',
      'All stopped                 $36',
      'One open                    $18',
      'Two open                      $0',
      'All open                        $0',
      '',
      'Two working statements are',
      'enough. The third may be idle.',
      'The bond cannot replace the',
      'second lease itself.'
    ], 'election', 'privileges')),

  entry('election', 'Election', ['Lord Provost', 'Council', 'Stand for office'],
    'TITLES', 'campaign/sleeper.c',
    leaf('CROWN', [
      'At Council in Saint Orra,',
      'choose Stand for Lord Provost.',
      'Own at least two pits. Secure',
      'three ward votes at the poll.',
      'Hold one Seal. You keep it.',
      'Pay the bond shown from House',
      'cash. Check the warning on',
      'the paper before you sign.'
    ], 'vote', 'surety'),
    leaf('DISTRICT', [
      'Pits may be stopped if you',
      'can cover the surety. A ward',
      'must be open to count. Even',
      '5 support buys just 1 vote.',
      'If your Seal is gone, check',
      'the Exchange or take a Coil',
      'and Tonic to Seal Court.'
    ], 'seal', 'support')),

  entry('blocks','Neighbourhoods',['Frontage','Two fronts','Buy a block','Rival bid'],
    'CITY','campaign/streets.c',
    leaf('DISTRICT',[
      'Start with a workshop lease.',
      'Buy where your colour meets',
      'a block along a whole side.',
      'You need that local lease,',
      'open and with some support.',
      '',
      'Two sides save $3. A rival',
      'bid adds $4 on a lone side.'
    ],'wards','services'),
    leaf('DESK',[
      'Pay from the House. It takes',
      'a shift. Each pair of blocks',
      'earns $1, rounded up. Stop',
      'at $2 per point of support.',
      '',
      'Blocks two and five each win',
      '1 support. At two, also add',
      '1 to the ward vote defence.'
    ],'support','privileges'),
    leaf('SHORE',[
      'Marsh opens at shift end.',
      'Count new leases beyond',
      'your first pit, or goods made.',
      'A double batch counts as 2.',
      '2 leases or 1 good open one.',
      '5 leases or 6 goods open both.',
      'Goods made by a steward',
      'count on the next check.'
    ],'city_map','batch')),
  entry('services','Street services',['Sponsor service','Public baths','Night tram','Gas lamps',
      'Letterpress','Bell watch','Arcade'],
    'CITY','campaign/blocks.c',
    leaf('DISTRICT',[
      'On your block pick Sponsor',
      'service. Pay $6 plus one',
      'good. A ward funds one site.',
      'Moving it costs the same.',
      '',
      'If support falls to zero or',
      'the works close, rents and',
      'services stop. Deeds remain.'
    ],'blocks','privileges'),
    leaf('RAIL',[
      'A tram takes a Coil. Earn $1',
      'a shift, or $3 if a train',
      'links the first pit to Orra.',
      '',
      'Gas lamps use Cinder for $1.',
      'At three blocks, earn $2.',
      'An arcade takes Glass. Same',
      'terms, but count support.'
    ],'rail_petition','support'),
    leaf('MILL',[
      'Public baths take Salt. Add',
      '$1 rent and 1 vote defence.',
      'Bell watch takes Tonic.',
      'Add 2 vote defence.',
      '',
      'A letterpress takes Glass.',
      'Earn $4 per standing batch.',
      'Twin mould pays once.'
    ],'standing_order','vote')),
  entry('privileges','Civic privileges',['Sides held','Gold star','Privilege active'],
    'CITY','campaign/streets.c',
    leaf('DISTRICT',[
      'Exchange > Street directory',
      'Choose Civic privileges and',
      'then an office. A shows you',
      'a neighbouring lot.',
      '',
      'Hold two sides. Fund a local',
      'service on one. A gold star',
      'marks your privilege.'
    ],'services','city_map'),
    leaf('DESK',[
      'The Exchange pays $1 more',
      'when you sell a finished good.',
      'Council cuts $4 from the',
      'price of every canvass.',
      'College saves $3 per fitting.',
      '',
      'Moving the service can cost',
      'you one favour to win another.'
    ],'exchange','sockets'),
    leaf('CROWN',[
      'The Bank cuts surety to $12',
      'per pit short of two open.',
      'You still need two leases.',
      '',
      'The Club cools Heat by one',
      'on shifts 4, 11, 18 and on',
      'every seventh shift after.',
      'Ordinary cooling still runs.'
    ],'surety','heat'))
];
