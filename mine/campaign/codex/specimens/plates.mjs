// Order is the cartridge ABI. Keep NONE at slot zero. Appending new entries
// leaves the existing catalogue, replay and illustration IDs intact.
const row=(labels,compact=true)=>({labels,compact});
export const specimens={
  NONE: row([],false),
  ROUTE: row(['Cart','Lift','Crane']),
  CART: row(['Empty','Loaded']),
  CAGE: row(['Empty','Loaded']),
  DRILL: row(['Drill','Heavy']),
  CRANE: row(['Crane','Truck']),
  TRUCK: row(['Empty','Loaded']),
  THREATS: row(['Fungus','Vine','Ooze']),
  GAUGES_TOP: row(['Till','Ore','Crew','Threats'],false),
  GAUGES_BASE: row(['Steam','Fuel','Depth','Truck'],false),
  WARNINGS: row(['Till','Threats'],false),
  TRAIN: row(['Night mail'],false),
  RAIL: row(['Rail','Fast rail']),
  BOILER: row(['Boiler','Lamp']),
  LAMP: row(['Lamp','Rail']),
  GALLERY: row(['Lamp','Rail','Drill']),
  CINDER: row(['Cinder']),
  SALT: row(['Salt']),
  ICHOR: row(['Ichor']),
  GLASS: row(['Cinder','Salt','Glass']),
  TONIC: row(['Salt','Ichor','Tonic']),
  COIL: row(['Glass','Cinder','Coil']),
  SEAL: row(['Coil','Tonic','Seal']),
};

// Short keys for the badge beside each directory row.
export const icons=Object.fromEntries([
  'NONE','TILL','ORE','CREW','THREATS','STEAM','FUEL','DEPTH','TRUCK',
  'WARNING','WORKER','DRILL','CART','CAGE','CRANE','FREIGHT','RAIL','LAMP',
  'BOILER','FUNGUS','VINE','OOZE','FOXFIRE','HOUSE','TRAVEL','CITY',
  'MOUNTAIN','REGION','JOURNAL','MONEY','GOODS','RESEARCH','TITLES','INDEX',
  'CINDER','SALT','ICHOR','GLASS','TONIC','COIL','SEAL',
].map((key,id)=>[key,id]));
