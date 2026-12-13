// ONO-088. The diagrams, prices and readings below are public examples.
// A leaf never consults the working pit or a letter still on the road.
export default [
  // First shift
  {key:'first_shift', title:'First shift', aliases:['New deed','Find a buyer','Next objective'],
   icon:'JOURNAL', source:'house/story.c', pages:[
     {art:'PIT', lines:[
       'Sign the deed. Follow a cart',
       'from the drill to the lift.',
       'Watch the till. B opens the',
       'deed for a ride to Saint Orra.',
       '',
       'Time passes at the pit and',
       'on the town map. Away from',
       'home, news comes by rider.'], see:['town_street','drum']},
     {art:'MASTER', lines:[
       'B on the map finds Pit Station.',
       'A opens the station doors.',
       'A again takes you home.'], see:['return_house','guided']}
   ]},
  {key:'controls', title:'Field controls', aliases:['Zoom','A+B','1x and 3x','Controls & time'],
   icon:'WORKER', source:'src/ui.c', pages:[
     {art:'PAPER', lines:[
       'At the title, pick Read Codex.',
       'In the pit, press Start and',
       'choose Info / Codex.',
       '',
       'D-pad moves the reticle.',
       'A opens orders at that spot.',
       'A reviews, A confirms.',
       'B backs out of an order.'], see:['placement','return_house']},
     {art:'PIT', lines:[
       'Press A+B together to swap',
       'the 1x view for 3x detail.',
       'Release both to swap again.',
       'An open quote stays open.',
       '',
       'Select opens Mine Office.',
       'Choose Zoom there, or Surface',
       'to find the lift again.'], see:['depth','accounts']}
   ]},
  {key:'drum', title:'Broken lift', aliases:['Drum','Fitting','Ride for credit'],
   icon:'CAGE', source:'house/story.c', pages:[
     {art:'PIT', lines:[
       'On tick 32 the drum bursts.',
       'Pit or town, the same clock',
       'runs. Wages and sales stop.',
       'A signed loan buys the drum.',
       '',
       'Ride to town. Up from the',
       'station finds the Bank. The',
       'Club and Well offer terms.'], see:['first_note','return_house']},
     {art:'NONE', lines:[
       'The quote uses the pit till',
       'when the drum broke. Start',
       'at $42. Add half the cash',
       'over $22, rounded down.',
       'The drum tops out at $52.',
       '',
       'Example with $42 in the pit',
       'Repair advance            +$64',
       'Drum paid on signing     -$52',
       'Till on arrival                $54',
       'Fitting at the lift          -$12',
       'That leaves $42 before',
       'the boiler calls for coal.'], see:['return_house','pit_credit']}
   ]},
  {key:'return_house', title:'Back to the House', aliases:['How to return','Back to town'],
   icon:'HOUSE', source:'house/screen.c', pages:[
     {art:'PIT', lines:[
       'Before the first repair, B',
       'in the pit opens the deed',
       'or the ledger. Ride to town.',
       '',
       'Signed and still in town?',
       'B on the map, then A at the',
       'station. Choose Return to',
       'the mine.'], see:['drum','town_street']},
     {art:'RIDER', lines:[
       'At the lift, press A. Pick',
       'Repair and confirm the $12.',
       'Now B opens the House.'], see:['posting','house_cash']}
   ]},
  {key:'command', title:'Command and shifts', aliases:['Take command','Run one shift','Direct command','Time'],
   icon:'DRILL', source:'campaign/shifts.c', pages:[
     {art:'PIT', lines:[
       'Take command to work a pit',
       'in person. Time runs as you',
       'watch the carts. Orders and',
       'the pause menu stop the clock.',
       '',
       'After the first repair, each',
       '64 ticks in command pass one',
       'shift across the House.'], see:['controls','travel_time']},
     {art:'DESK', lines:[
       'Choose Run one shift to send',
       'a crew to the same seams.',
       'Cargo in the lift or carts',
       'stays put until you return.',
       '',
       'Shift limit is 3 plus pit',
       'grade. A second working',
       'drill adds 2 to that limit.'], see:['dividends','recovery']}
   ]},

  {key:'guided',title:'Quill and the tutorial',aliases:['Tutorial','New deed with tutorial','Resume tips'],
   icon:'JOURNAL',source:'campaign/tutorial.c',pages:[
     {art:'PAPER',lines:[
       'On a fresh deed press B to',
       'turn Tutorial on. A signs.',
       'With a saved House, choose',
       'New deed with tutorial.',
       '',
       'Quill waits as you read.',
       'A or B closes the note.',
       'Start turns the tips off.'],see:['first_shift','controls']},
     {art:'DESK',lines:[
       'In House books press Start.',
       'Turn right to Tutorial.',
       'Resume tips or browse the',
       'seven chapters at leisure.',
       '',
       'A + marks a note already',
       'shown. Saving keeps those',
       'marks and your preference.'],see:['journal','city_map']}
   ]},
  // Gauges, in the order they appear at the foot of the pit.
  {key:'till', title:'Till', aliases:['Pit cash'],
   icon:'TILL', source:'src/hud.c', pages:[
     {art:'PIT', plate:'GAUGES_TOP', lines:[
       'The first figure is pit cash.',
       'A lit ! means running costs',
       'are overdue. Read Accounts.'], see:['accounts','alerts']}
   ]},
  {key:'ore_mined', title:'Ore mined', aliases:['Extracted ore','Unsold ore'],
   icon:'ORE', source:'src/sim.c', pages:[
     {art:'PIT', plate:'GAUGES_TOP', lines:[
       'Ore counts every unit cut.',
       'Subtract Ore sold in Accounts',
       'to find the unsold stock.'], see:['accounts','ore_route']}
   ]},
  {key:'crew', title:'Crew', aliases:['Wages','Idle crew'],
   icon:'CREW', source:'src/sim.c', pages:[
     {art:'PIT', plate:'GAUGES_TOP', lines:[
       'Crew reads 1 at work, 0 idle.',
       'Digging and hauling cost $4',
       'per 96 ticks of crew time.'], see:['pit_credit','drill']}
   ]},
  {key:'threats', title:'Threats', aliases:['Hostiles','Threat warning'],
   icon:'THREATS', source:'src/hud.c', pages:[
     {art:'CAVE', plate:'GAUGES_TOP', lines:[
       'Up to 3 creatures can be',
       'active. The ! lasts until',
       'the last one goes.'], see:['creatures','alerts']}
   ]},
  {key:'steam', title:'Steam', aliases:['Power','Steam demand'],
   icon:'STEAM', source:'src/sim.c', pages:[
     {art:'PIT', plate:'GAUGES_BASE', lines:[
       'Steam shows supply / demand.',
       '8/2 means 8 made, 2 needed.',
       'At 0/0 the boilers can rest.'], see:['boiler','fuel']},
     {art:'PIT', lines:[
       'The lift and crane take',
       'steam first. Each needs 2.',
       'Leave 2 for a drill, or 3',
       'for a heavy drill.',
       '',
       'If demand outruns supply,',
       'check the boiler for coal',
       'and damage before building.'], see:['boiler','repairs']}
   ]},
  {key:'fuel', title:'Fuel', aliases:['Coal','Burn time'],
   icon:'FUEL', source:'src/sim.c', pages:[
     {art:'PIT', plate:'GAUGES_BASE', lines:[
       'Fuel shows the longest burn',
       'left on a firing boiler.',
       'A $2 sack lasts 32 ticks.'], see:['boiler','pit_credit']}
   ]},
  {key:'depth', title:'Depth', aliases:['Cursor row','Reticle'],
   icon:'DEPTH', source:'src/world.h', pages:[
     {art:'PIT', plate:'GAUGES_BASE', lines:[
       'Depth follows the reticle.',
       'Top row 0. Surface 4.',
       'The first gallery is at 8.'], see:['shaft','controls']}
   ]},
  {key:'truck_load', title:'Truck load', aliases:['Truck capacity'],
   icon:'TRUCK', source:'src/sim_freight.c', pages:[
     {art:'RAIL', plate:'GAUGES_BASE', lines:[
       '6/8 means 6 ore aboard,',
       'room for 2. A truck can',
       'leave with a part load.'], see:['truck_sales','stalled_loads']}
   ]},
  {key:'alerts', title:'Warning marks', aliases:['Exclamation mark','Debt warning'],
   icon:'WARNING', source:'src/hud.c', pages:[
     {art:'PAPER', plate:'WARNINGS', lines:[
       'Read each ! beside its icon.',
       'Till means pit arrears.',
       'Threats means danger below.'], see:['pit_credit','creatures']}
   ]},

  // Mine works
  {key:'placement', title:'Placement', aliases:['Build','Needs floor'],
   icon:'DRILL', source:'src/placement.c', pages:[
     {art:'PIT', plate:'GALLERY', lines:[
       'Work on the lower of the',
       'two open rows. Press A and',
       'choose Build when shown.'], see:['gallery','lamp']},
     {art:'PIT', lines:[
       'A firm floor takes a lamp,',
       'rail and machine together.',
       'Start rail at the shaft.',
       'Put the drill above the ore.',
       '',
       'The pit holds 24 machines.',
       'At the limit, sell a drill',
       'on a spent seam.'], see:['rail','salvage']}
   ]},
  {key:'shaft', title:'Shaft', aliases:['Sink','Bedrock'],
   icon:'DEPTH', source:'src/world.c', pages:[
     {art:'PIT', lines:[
       'Follow X10 down to the tip.',
       'Press A and choose Sink.',
       'The shaft grows by 4 rows.',
       '',
       'From depth 8 the first cut',
       'costs $8. Each further cut',
       'costs $1 more. The last',
       'landing is at depth 56.'], see:['gallery','creatures']}
   ]},
  {key:'gallery', title:'Gallery', aliases:['Tunnel face','Needs dig face'],
   icon:'LAMP', source:'src/world.c', pages:[
     {art:'PIT', lines:[
       'At depth 8 or deeper, cut',
       'outward from the shaft.',
       'Pick the next rock on the',
       'same row. A > Tunnel.',
       '',
       'Galleries are two cells high.',
       'Keep rock above the roof',
       'and below the floor.'], see:['lamp','recovery']}
   ]},
  {key:'lamp', title:'Lamp', aliases:['Dark tunnel','Needs a lamp'],
   icon:'LAMP', source:'src/world_sites.c', pages:[
     {art:'PIT', plate:'LAMP', lines:[
       'A lamp lights its own pad',
       'and two either way. Light',
       'stops at the shaft.'], see:['rail','placement']},
     {art:'PIT', lines:[
       'On a dark gallery floor,',
       'press A and choose Lamp.',
       'At depth 8 it costs $3.',
       '',
       'Try a lamp on X11. It also',
       'lights X12, ready for the',
       'drill on the eastern seam.'], see:['gallery','drill']}
   ]},
  {key:'boiler', title:'Boiler', aliases:['No steam','No coal'],
   icon:'BOILER', source:'src/sim.c', pages:[
     {art:'PIT', plate:'BOILER', lines:[
       'The first boiler is at X8',
       'on the surface. A > Info',
       'shows HP and coal ticks.'], see:['fuel','repairs']},
     {art:'PIT', lines:[
       'A sheltered surface boiler',
       'gives 8 steam. One below',
       'gives 10. When it fires,',
       'nearby creatures take notice.',
       '',
       'Standby saves coal. For an',
       'extra boiler to buy a sack,',
       'keep $26 in the pit till.'], see:['steam','pit_credit']}
   ]},
  {key:'research', title:'Research', aliases:['Haulage','Extraction','Armour','Gunnery'],
   icon:'RESEARCH', source:'src/sim_research.c', pages:[
     {art:'NONE', lines:[
       'Select > Mine Office > Research',
       '',
       'Haulage $18',
       'Cart steps drop from 4 to 3 ticks.',
       'Then Armour $28',
       'Reduces hits over 1 by a point.',
       '',
       'Extraction $24',
       'Cut time falls from 18 to 14.',
       'Then Gunnery $28',
       'Sentries do 1 more damage.',
       '',
       'Pay separately for new gear.'], see:['cart','drill']}
   ]},
  {key:'repairs', title:'Repairs', aliases:['Disabled','Damaged machinery'],
   icon:'WORKER', source:'src/sim.c', pages:[
     {art:'PIT', lines:[
       'Press A at the machine.',
       'Read its HP under Info.',
       'Choose Repair to restore',
       'all missing points.',
       '',
       'Pay $2 plus half the loss,',
       'rounded down. A burst drum',
       'needs a separate agreement.'], see:['drum','pit_credit']},
     {art:'DESK', lines:[
       'An idle pit on a statement?',
       'Ride there. Open Service &',
       'patrols for a repair quote.',
       'Restore service draws on',
       'House cash.',
       '',
       'If the seam is dry, you',
       'need a fresh face instead.'], see:['recovery','escalation']}
   ]},
  {key:'recovery', title:'Recovery', aliases:['Recovery route','East gallery','Seam exhausted'],
   icon:'DRILL', source:'src/sim.c', pages:[
     {art:'PIT', plate:'GALLERY', lines:[
       'The first drill sits over',
       '48 ironstone. When it runs',
       'dry, look east of the shaft.'], see:['salvage','gallery']},
     {art:'NONE', lines:[
       'East gallery at depth 8',
       'From X10, move right.',
       '',
       'X11 and X12   Tunnel   $2 each',
       'X11   Lamp   $3',
       'X11   Rail     $4',
       'X12   Drill   $12',
       '',
       'Total $23. Once the starter',
       'seam runs dry, the reserve',
       'can fund this route. Each',
       'order still needs cash.'], see:['reserve','rail']},
     {art:'DESK', lines:[
       'Already dug east at depth',
       '9 or 10? Follow that cut',
       'to X12 for the backup seam.',
       '',
       'Or spend $23 of House cash',
       'on Mine works > East gallery.',
       'Clear pit debt first. You can',
       'order before the west runs dry.'], see:['pit_credit','house_cash']}
   ]},
  {key:'salvage', title:'Salvage', aliases:['Sell drill','Wait for ore haulage'],
   icon:'MONEY', source:'src/sim.c', pages:[
     {art:'PIT', lines:[
       'Read Info at the drill.',
       'When it says Seam depleted,',
       'let the last cart hand its',
       'load to the lift.',
       '',
       'A > Sell drill returns half',
       'its cost, rounded down.',
       'The starter brings $6.'], see:['recovery','cart']}
   ]},

  // Freight
  {key:'ore_route', title:'Ore route', aliases:['Freight','Freight route'],
   icon:'FREIGHT', source:'src/sim_freight.c', pages:[
     {art:'RAIL', plate:'ROUTE', lines:[
       'A cart collects at the drill.',
       'The lift brings the ore up.',
       'The crane loads the truck.'], see:['truck_sales','stalled_loads']}
   ]},
  {key:'stalled_loads', title:'Stalled loads', aliases:['Empty truck','Freight jam'],
   icon:'TRUCK', source:'src/sim_freight.c', pages:[
     {art:'RAIL', lines:[
       'Select > Mine Office > Economy',
       'Read Lift load and Truck load.',
       '',
       'Cage full at the surface?',
       'Check the crane and steam.',
       'An empty cage? Look below.',
       'The cart waits for 6 ore on',
       'a working seam.'], see:['lift','crane']},
     {art:'PIT', lines:[
       'At the drill, A > Info shows',
       'the ore left in the seam.',
       'L is the load waiting there.',
       '',
       'If the load stays at 8,',
       'trace the cart to the shaft.',
       'Close menus to let it move.'], see:['cart','drill']}
   ]},
  {key:'drill', title:'Drill', aliases:['Heavy drill','No ore'],
   icon:'DRILL', source:'src/sim.c', pages:[
     {art:'PIT', plate:'DRILL', lines:[
       'A drill cuts 2 ironstone',
       'every 18 ticks. A heavy',
       'drill takes all 3 grades.'], see:['ore_grades','research']},
     {art:'PIT', lines:[
       'A full drill holds 8 ore.',
       'A stopped lift or a full',
       'bin puts the crew on hold.',
       '',
       'Base cost $12. Heavy costs',
       '$24, less $10 if it takes',
       'the place of a drill. It',
       'usually cuts 3 at a time.'], see:['lift','cart']}
   ]},
  {key:'rail', title:'Rail', aliases:['Needs route','Fast cart'],
   icon:'RAIL', source:'src/world_sites.c', pages:[
     {art:'RAIL', plate:'RAIL', lines:[
       'Lay rail from the shaft to',
       'the pad beside the drill.',
       'No gaps. Start at $4 a pad.'], see:['lamp','gallery']},
     {art:'RAIL', lines:[
       'A cart takes 4 ticks per',
       'cell. Haulage cuts it to 3.',
       '',
       'After Haulage, pick Fast cart',
       'on one rail along the route.',
       'The whole run drops to 2',
       'ticks per cell. Base cost $10.'], see:['research','cart']}
   ]},
  {key:'cart', title:'Cart', aliases:['Stuck cart','Haulage delay'],
   icon:'CART', source:'src/sim_freight.c', pages:[
     {art:'RAIL', plate:'CART', lines:[
       'A cart sets off for 6 ore.',
       'It takes less from a dry',
       'seam or a broken drill.'], see:['drill','lift']},
     {art:'RAIL', lines:[
       'Four carts share the pit.',
       'Only one works a given row',
       'at a time. Drills take turns.',
       '',
       'At the shaft the cart keeps',
       'its load until the lift comes.',
       'Follow the cage at 3x.'], see:['lift','controls']}
   ]},
  {key:'lift', title:'Lift', aliases:['Cage','Lift stopped'],
   icon:'CAGE', source:'src/sim_freight.c', pages:[
     {art:'PIT', plate:'CAGE', lines:[
       'A cart calls the lift. The',
       'cage carries 6 and needs 2',
       'steam. Check HP at X10 D4.'], see:['drum','steam']},
     {art:'PIT', lines:[
       'The cage takes 2 ticks per',
       'row. If it waits at the top,',
       'look for room at the crane.',
       '',
       'After Armour, fit an armoured',
       'lift for $22. Health rises',
       'from 20 to 32 and the ride',
       'takes 1 tick per row.'], see:['crane','research']}
   ]},
  {key:'crane', title:'Crane', aliases:['Cage full'],
   icon:'CRANE', source:'src/sim_freight.c', pages:[
     {art:'RAIL', plate:'CRANE', lines:[
       'The crane stands beside the',
       'lift. It needs 2 steam and',
       'moves up to 2 ore at once.'], see:['steam','truck_sales']},
     {art:'RAIL', lines:[
       'The crane holds 8 ore.',
       'It needs room for the full',
       'load coming off the lift.',
       '',
       'Different grades wait their',
       'turn. If the truck has gone,',
       'watch for its return.'], see:['ore_grades','truck_sales']}
   ]},
  {key:'truck_sales', title:'Truck sales', aliases:['Ore sold','Truck away'],
   icon:'TRUCK', source:'src/sim_freight.c', pages:[
     {art:'RAIL', plate:'TRUCK', lines:[
       'The truck sells at 8 ore',
       'or when its 12-tick wait',
       'expires. One grade per load.'], see:['truck_load','ore_grades']},
     {art:'RAIL', lines:[
       'The pit gets paid when the',
       'truck leaves. It takes 22',
       'ticks to come back.',
       '',
       'At the first pit the lender',
       'takes a share before arrears',
       'are paid. Look in Accounts',
       'for gross sales and costs.'], see:['accounts','first_note']}
   ]},
  {key:'ore_grades', title:'Ore grades', aliases:['Ore survey','Ironstone','Copper ore','Violet ore','Cleavable copper','Foxfire'],
   icon:'FOXFIRE', source:'src/world_ore.c', pages:[
     {art:'NONE', lines:[
       'At the seam choose A > Info.',
       'Read the drill row, grade,',
       'stock and price per unit.',
       '',
       '1   Ironstone       $5',
       '2   Copper           $8',
       '3   Violet ore     $12',
       '',
       'Grades 2 and 3 need a heavy',
       'drill. Cleavable copper gives',
       '4 per cut. Foxfire is grade 3',
       'with 8 extra ore and 2 more',
       'ticks per cut.'], see:['drill','truck_sales']}
   ]},

  // Threats
  {key:'creatures', title:'Cave creatures', aliases:['Wave','Breach'],
   icon:'THREATS', source:'src/sim_combat.c', pages:[
     {art:'CAVE', plate:'THREATS', lines:[
       'They enter at the foot of',
       'the shaft. Fungus comes',
       'first. The other two follow.'], see:['fungus','threats']},
     {art:'CAVE', lines:[
       'The first wave waits until',
       'tick 450 in a shallow pit.',
       'At depth 24 or more it can',
       'come after 240 work ticks.',
       '',
       'The gaps shorten. Check',
       'Hostiles in Mine Status for',
       'the number still below.'], see:['vine','ooze']}
   ]},
  {key:'fungus', title:'Fungus', aliases:['First wave'],
   icon:'FUNGUS', source:'src/sim_combat.c', pages:[
     {art:'CAVE', plate:'THREATS', lines:[
       'Watch the squat figure on',
       'the left. Fungus moves one',
       'step every 4 ticks.'], see:['vine','creatures']}
   ]},
  {key:'vine', title:'Vine', aliases:['Fast creature'],
   icon:'VINE', source:'src/sim_combat.c', pages:[
     {art:'CAVE', plate:'THREATS', lines:[
       'The vine in the middle is',
       'quickest. Every 3 ticks it',
       'creeps one cell closer.'], see:['ooze','repairs']}
   ]},
  {key:'ooze', title:'Ooze', aliases:['Slow creature'],
   icon:'OOZE', source:'src/sim_combat.c', pages:[
     {art:'CAVE', plate:'THREATS', lines:[
       'The ooze on the right takes',
       '6 ticks per step. Check the',
       'machines it leaves behind.'], see:['repairs','creatures']}
   ]},

  // Pit accounts
  {key:'accounts', title:'Accounts', aliases:['Mine Office','Economy','Funds'],
   icon:'MONEY', source:'src/ui.c', pages:[
     {art:'DESK', lines:[
       'In the pit, press Select.',
       'Mine Office opens on Zoom.',
       'Press Down twice to reach',
       'Economy. A opens Mine Status.',
       '',
       'Press Right for Accounts.',
       'Compare ore sold, sales and',
       'salvage with wages and coal.'], see:['reserve','ore_mined']}
   ]},
  {key:'reserve', title:'Reserve', aliases:['Spendable cash','Low cash'],
   icon:'TILL', source:'src/sim.c', pages:[
     {art:'DESK', lines:[
       'Normal orders keep $24 back.',
       'A $44 till leaves $20 to spend.',
       'Any pit debt blocks orders',
       'under this rule.',
       '',
       'Find Keep and Spend on the',
       'last line of Accounts. The',
       'backup route has an exception.'], see:['recovery','pit_credit']},
     {art:'DESK', lines:[
       'Mine works > Draw surplus',
       'moves spendable pit cash',
       'to the House.',
       '',
       'Send to pit moves $24 back.',
       'A deposit alone leaves any',
       'operating debt on the books.'], see:['house_cash','accounts']}
   ]},
  {key:'pit_credit', title:'Pit credit', aliases:['Credit covers','$48 credit cap','Pit arrears','Strike'],
   icon:'WARNING', source:'src/sim.c', pages:[
     {art:'DESK', lines:[
       'Wages, first essential coal',
       'and most repairs draw on',
       'the reserve, then on credit.',
       'The limit is $48 in all.',
       '',
       'Turret repairs need ordinary',
       'funds. The first drum needs',
       'a signed agreement.'], see:['drum','reserve']},
     {art:'DESK', lines:[
       'In command, sales and salvage',
       'pay back wages first, then',
       'coal, then repairs.',
       '',
       'On strike? Visit the pit.',
       'Open Service & patrols.',
       'Restore service pays arrears',
       'out of House cash.'], see:['accounts','salvage']}
   ]}
];
