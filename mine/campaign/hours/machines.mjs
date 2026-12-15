import {decode, encode, sheet} from '../mine/press.mjs';

export const machineOverviewFirst = 128;

const overviewBodies = [
  ['02200000','03230000','02122300','03232331','02323320','00232000'],
  ['02300000','03330000','02233200','03232333','03233320','02323000'],
  ['00000000','00320000','02333330','03222000','00320000','02332000'],
  ['00000000','02333000','03233030','02333000','00320000','02332000']
];

function printCut(pose, track, staffed) {
  const rows = pose.map(row => [...row].map(Number));
  if (staffed) {
    rows[0][6] = 3; rows[0][7] = 3;
    rows[1][6] = 2;
    rows[2][7] = 2;
  } else {
    rows[0][6] = 1; rows[0][7] = 1;
    rows[2][7] = 1;
  }
  rows.push(...(track === 0 ? ['02222220','11111111'] :
               track === 1 ? ['33333333','01200120'] : ['33333333','03200320'])
    .map(row => [...row].map(Number)));
  return encode(rows.flat());
}

const craneCut = [
  '00333330','00321020','00312020','00321000',
  '00312000','00321000','02332220','11111111'
];

function worker(a, x, staffed) {
  const {rect, dot, line} = a;
  if (!staffed) {
    // Empty stool, back and two legs, in the attendant's recess.
    line(1,x+1,13,x+1,8,x+3,8,x+3,11);
    rect(2,x+1,11,x+4,11);
    line(1,x+2,12,x+2,14);
    line(1,x+4,12,x+4,14);
    return;
  }
  // Helmet, face, apron and boots. Keep the figure in front of the machine.
  rect(1,x+1,2,x+4,6);
  rect(3,x+1,3,x+4,3);
  dot(3,x+2,2); dot(2,x+3,2); dot(3,x+3,5);
  rect(1,x,7,x+5,10);
  rect(2,x+1,7,x+4,11);
  dot(3,x+1,8); dot(1,x+3,9);
  line(1,x+1,11,x+1,14);
  line(1,x+4,11,x+4,13,x+5,13);
  dot(3,x+5,8);
}

function renderWagon(track, grade) {
  const a = sheet(24,8);
  const {dot, rect} = a;
  // The rail remains continuous, including the fast line's lead plates.
  rect(3,0,1,23,1);
  rect(2,0,6,23,6);
  for (let x = 1; x < 24; x += 6) {
    rect(1,x,3,x+3,5); dot(track ? 3 : 2,x+1,4);
  }
  rect(1,4,1,19,4);
  rect(3,3,1,20,1);
  rect(2,5,2,18,3);
  for (const x of [6,16]) {
    rect(1,x,4,x+2,6); dot(3,x+1,5);
  }
  if (grade) {
    const offset = grade === 2 ? 1 : 0;
    rect(3,7+offset,0,15-offset,0);
    if (grade === 3) dot(3,17,0);
  }
  return a.tiles().map((tile, i) => ({...tile, palette: i === 1 ?
    [4,3,5,6][grade] : 3}));
}

function renderCrane() {
  const a = sheet(24,24);
  const {dot, rect, line} = a;
  rect(1,0,20,23,23); rect(2,0,20,23,20);
  rect(1,4,1,9,19); rect(2,4,1,5,18);
  rect(1,4,1,22,4); rect(2,5,1,21,2);
  line(1,5,11,14,3); line(3,6,8,12,3);
  line(2,20,3,20,12); line(2,20,12,22,12,22,10);
  for (let y = 4; y < 19; y += 4) {
    line(3,5,y,8,y+2); dot(2,8,y);
  }
  rect(2,2,18,11,19);
  return a.tiles().map(tile => ({...tile, palette: 4}));
}

export function machineOverviewHeader() {
  const ink = [];
  for (const body of overviewBodies) {
    for (let track = 0; track < 3; ++track) {
      for (const staffed of [false,true]) ink.push(printCut(body,track,staffed));
    }
  }
  ink.push(encode(craneCut.flatMap(row => [...row].map(Number))));
  return '/* Generated compact machinery cuts. */\n' +
    'enum { HOURS_MACHINE_FIRST = ' + machineOverviewFirst + ', HOURS_CRANE_OVERVIEW = ' +
    (machineOverviewFirst + ink.length - 1) + ' };\n' +
    'static const uint8_t hours_machine_ink[] = {\n' +
    ink.map(row => '    ' + row.join(', ') + ',').join('\n') + '\n};\n';
}

export function machineDetail(bg, actors) {
  const add = ({pixels, palette}) => bg.add(pixels,palette);
  const crew = [];
  for (const actor of actors.slice(0,16)) {
    const drill = actor.name.includes('DRILL');
    const column = drill ? 2 : 0;
    const draw = staffed => {
      const a = sheet(8,16);
      const original = [actor.patterns[column],actor.patterns[3+column]];
      original.forEach((pattern, i) => a.ink.set(decode(bg.data[pattern & 2047],pattern),64*i));
      worker(a,drill ? 1 : 0,staffed);
      return a.tiles().map((tile, i) => add({...tile, palette: (original[i] >> 11) & 7}));
    };
    const vacant = draw(false);
    crew.push(draw(true));
    const offset = actor.tile - actors[0].tile;
    for (let track = 0; track < 3; ++track) {
      const target = actors[offset + 16*track];
      target.patterns[column] = vacant[0];
      target.patterns[3+column] = vacant[1];
    }
  }
  const wagons = Array.from({length:2},(_,track) =>
    Array.from({length:4},(_,grade) => renderWagon(track,grade).map(add)));
  const hooks = Array.from({length:4},(_,grade) => {
    const a = sheet(8,8);
    a.rect(2,3,0,3,3);
    a.rect(1,1,3,6,7);
    a.rect(3,1,4,6,4);
    a.rect(2,2,5,5,6);
    if (grade) a.dot(3,grade+1,3);
    return bg.add(a.read(0,0),[4,3,5,6][grade]);
  });
  return {crew,wagons,hooks,crane:renderCrane().map(add)};
}

export function machineDetailHeader({crew,wagons,hooks}) {
  const row = numbers => '{ ' + numbers.map(n => '0x' + n.toString(16) + 'u').join(', ') + ' }';
  return [
    'static const ZoomTile hours_crew_patterns[16][2] = {',
    ...crew.map(pose => '    ' + row(pose) + ','),
    '};',
    'static const ZoomTile hours_wagon_patterns[2][4][3] = {',
    ...wagons.map(track => '    { ' + track.map(row).join(', ') + ' },'),
    '};',
    'static const ZoomTile hours_hook_patterns[4] = ' + row(hooks) + ';',
    ''
  ].join('\n');
}
