// Reader identities are permanent source keys. The compiler links numeric
// offsets per build. No ID or reading position goes into a player's journal.
const section = (lane,key,title,art,icon,entries) =>
  ({lane,key,title,art,icon,entries:entries.split(' ')});

export const shelves = [
  section('mine','first','First shift','PAPER','JOURNAL',
    'first_shift controls drum return_house command guided'),
  section('mine','gauges','Gauges','PIT','STEAM',
    'till ore_mined crew threats steam fuel depth truck_load alerts'),
  section('mine','mine','Mine works','PIT','DRILL',
    'placement shaft gallery lamp boiler research repairs recovery salvage'),
  section('mine','freight','Freight','RAIL','CART',
    'ore_route stalled_loads drill rail cart lift crane truck_sales ore_grades'),
  section('mine','threat','Threats','CAVE','THREATS',
    'creatures fungus vine ooze'),
  section('mine','pit_accounts','Pit accounts','DESK','TILL',
    'accounts reserve pit_credit'),
  section('house','house','The House','DESK','HOUSE',
    'house_cash dividends statements steward authority posting escalation regent journal'),
  section('house','travel','Travel','EXPRESS','TRAVEL',
    'town_street regional_map survey travel_time depot relay city_map'),
  section('industry','money','Money','EXCHANGE','MONEY',
    'first_note bank club tithe city_credit patrons lending leverage heat'),
  section('industry','market','Goods','DOCK','GOODS',
    'exchange cinder salt ichor glass tonic coil seal commission'),
  section('industry','works','Workshops','MILL','RESEARCH',
    'recipe_map no_glass batch standing_order sockets refinery factory college'),
  section('industry','council','Saint Orra','DISTRICT','CITY',
    'wards support vote surety election blocks services privileges'),
  section('mountain','summit','The mountain','PEAK','MOUNTAIN',
    'underground tremors chapel pacts awakening clock ascent resolve'),
  section('reach','reach','The Reach','ATLAS','REGION',
    'rail_petition rail_costs rail_trips rail_fares rail_lift outlying charters freight_orders house_tenders')
];

export const ranges = ['ABC','DEF','GHI','JKL','MNO','PQR','STU','VWXYZ'];
export const homes = new Map(shelves.flatMap(s => s.entries.map(key => [key, s])));
export const lanes = [...new Set(shelves.map(s => s.lane))];
export const banners = ['PIT','DESK','LAB','MILL','CHAPEL','RAIL','CROWN','PEAK',
  'PAPER','CAVE','EXCHANGE','DOCK','SHORE','EXPRESS','DISTRICT','ATLAS'];
export const portraits = ['RIDER','MASTER','BANK','CLUB'];
export const legacy = {
  'Till':'till', 'Ore mined':'ore_mined', 'Crew':'crew', 'Threats':'threats',
  'Steam':'steam','Fuel':'fuel','Depth':'depth','Truck load':'truck_load',
  'Reserve':'reserve','Spendable cash':'reserve','Credit covers':'pit_credit',
  '$48 credit cap':'pit_credit','Recovery':'recovery','Recovery route':'recovery',
  'Placement':'placement','Tunnel face':'gallery','Freight':'ore_route',
  'Freight route':'ore_route'
};

export const example = [
  {key:'stalled_loads',title:'Stalled loads',aliases:['Empty truck','Freight jam'],
   icon:'TRUCK',source:'src/sim_freight.c',pages:[
     {art:'RAIL',plate:'ROUTE',lines:[
       'Trace the load from the cart',
       'to the cage. At the surface,',
       'look for a waiting crane.'],see:['lift']},
     {art:'PIT',lines:[
       'An empty truck is a symptom.',
       'Is ore reaching the surface?',
       'Open the lift and read its',
       'condition before you spend.'],see:['lift']}
   ]},
  {key:'lift',title:'Lift',aliases:['Cage','Lift stopped'],
   icon:'CAGE',source:'src/sim.c',pages:[
     {art:'PIT',plate:'CAGE',lines:[
       'The cage has two jobs.',
       'If the drum has burst, the',
       'crew waits for a fitter.'],see:['stalled_loads']}
   ]}
];
