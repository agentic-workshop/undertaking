import {decode, encode, sheet} from '../mine/press.mjs';

export const machineOverviewFirst = 128;

const overviewBodies = [
  ['02200000','03230000','02122300','03232331','02323320','00232000'],
  ['02300000','03330000','02233200','03232333','03233320','02323000'],
  ['00000000','00320000','02333330','03222000','00320000','02332000'],
  ['00000000','02333000','03233030','02333000','00320000','02332000']
];

function printCut(pose, track, staffed, crew=true) {
  const rows = pose.map(row => [...row].map(Number));
  if (crew && staffed) {
    rows[0][6] = 3; rows[0][7] = 3;
    rows[1][6] = 2;
    rows[2][7] = 2;
  } else if (crew) {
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

const plantSignals = [
  // A sharp white-copper strike, a wider fan of cooling chips, a red cross,
  // and an amber pause plate. The last two do not blink.
  {palette:7, overview:['00303003','03033030','00333300','33323333','00333300','03030300']},
  {palette:5, overview:['30000003','00300300','00022030','03033000','00200200','30000003']},
  {palette:5, overview:['03000030','03300330','00333300','00333300','03300330','03000030']},
  {palette:7, overview:['03300330','03300330','03300330','03300330','03300330','03300330']},
];

function signalDetail(bg, signal, index) {
  const art = sheet(24,16);
  const {dot,rect,line} = art;
  if (index === 0) {
    line(2,1,10,9,7,4,5); line(2,10,6,7,1); line(3,11,6,12,0);
    line(2,13,6,18,1); line(3,14,7,22,5); line(3,15,9,23,12);
    line(2,11,10,9,15); line(2,14,10,17,15); line(3,12,9,4,13);
    rect(3,10,6,14,10); rect(0,11,7,13,9); dot(3,12,8);
  } else if (index === 1) {
    line(2,1,5,3,3); dot(3,6,8); line(3,7,1,8,3); dot(1,3,13);
    line(2,17,1,18,0); line(3,20,6,22,5); dot(2,18,11);
    line(3,11,7,13,9); dot(1,11,12); dot(3,21,14); dot(2,8,15);
  } else {
    const broken = index === 2;
    // Use the full middle column. A broad X identifies a breakdown
    // and two solid bars mean stopped. Keep the worker and track intact.
    rect(1,8,1,15,12);
    rect(3,9,0,14,0);
    rect(2,9,1,14,1);
    rect(0,8,2,15,9);
    rect(2,8,10,15,10);
    rect(3,9,11,14,11);
    rect(1,10,12,13,12);
    dot(3,8,1); dot(3,15,1);
    if (broken) {
      for (let i=0;i<6;++i) {
        rect(3,9+i,3+i,9+i,4+i);
        rect(3,14-i,3+i,14-i,4+i);
      }
    } else {
      rect(3,9,3,10,8); rect(3,13,3,14,8);
    }
  }
  return art.tiles().map(({pixels}) => pixels.some(Boolean) ? bg.add(pixels,signal.palette) : 0);
}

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

function responder(a, phase, left) {
  const returning = phase === 2;
  const chest = returning ? 3 : 2;
  const head = returning ? 3 : 2;
  const x = n => left ? 7 - n : n;
  const {dot, line, rect} = a;
  // Keep the top beam, left wheel edge and sill. The recess behind the
  // hand stays dark enough to read the raised elbow and separated boots.
  rect(0,1,2,6,14);
  rect(0,7,3,7,11);
  const stroke = (shade, x1, y1, x2, y2) => line(shade,x(x1),y1,x(x2),y2);
  stroke(2,1,14,chest,11);
  dot(3,x(1),14);
  stroke(2,chest,10,5,14);
  dot(3,x(6),14);
  stroke(2,chest-1,8,chest-1,11);
  stroke(3,chest,8,chest,10);
  stroke(2,chest+1,8,chest+1,11);
  dot(2,x(head),4);
  stroke(3,head-1,5,head+1,5);
  stroke(2,head-1,6,head+1,6);
  dot(3,x(head+1),7);
  if (returning) {
    stroke(2,4,9,5,11);
    stroke(1,5,11,5,12);
  } else {
    stroke(2,3,9,5,8);
    stroke(1,5,8,6,8);
    dot(2,x(6),7);
    if (phase === 1) {
      stroke(3,7,6,7,8);
      dot(3,x(6),7);
      dot(2,x(6),5);
    }
  }
}

function responseOverview(body, track, phase, left, stopped) {
  const art = sheet(8,8);
  art.ink.set(decode(printCut(body,track,false,false)));
  const x = phase === 2 ? 6 : 5;
  const aim = left ? x-1 : x+1;
  const rise = phase === 2 ? 1 : 0;
  art.rect(0,4,0,7,2);
  art.dot(3,x,rise);
  art.dot(2,x,rise+1);
  art.dot(2,x,rise+2);
  art.dot(1,x-1,rise+3);
  art.dot(1,x+1,rise+3);
  art.dot(phase === 1 ? 3 : 2,aim,1+2*rise);
  if (phase === 1) {
    art.dot(3,aim + (left ? -1 : 1),1);
    art.dot(2,aim,0);
  }
  if (stopped) {
    art.rect(0,0,0,2,3);
    art.line(3,0,1,0,2);
    art.line(3,2,1,2,2);
  }
  return encode(art.read(0,0));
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
  const crane = machineOverviewFirst + ink.length - 1;
  for (const {overview} of plantSignals) {
    for (let track = 0; track < 3; ++track) ink.push(printCut(overview,track,false,false));
  }
  const response = machineOverviewFirst + ink.length;
  for (const body of overviewBodies.slice(0,2)) {
    for (let track = 0; track < 3; ++track) {
      for (const stopped of [false,true]) {
        for (const left of [false,true]) {
          for (let phase = 0; phase < 3; ++phase) {
            ink.push(responseOverview(body,track,phase,left,stopped));
          }
        }
      }
    }
  }
  if (machineOverviewFirst + ink.length > 256) throw Error('Overview machinery exceeds VRAM');
  return '/* Generated compact machinery cuts. */\n' +
    `enum { HOURS_MACHINE_FIRST = ${machineOverviewFirst}, HOURS_CRANE_OVERVIEW = ${crane},\n` +
    `       HOURS_PLANT_OVERVIEW = ${crane + 1}, HOURS_RESPONSE_OVERVIEW = ${response} };\n` +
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
  // The two drill cuts can mount a hand's response in their idle recess.
  const response = [0,4].map(index => {
    const patterns = actors[index].patterns;
    return Array.from({length:6}, (_,i) => {
      const a = sheet(8,16);
      const original = [patterns[2],patterns[5]];
      original.forEach((pattern, j) => a.ink.set(decode(bg.data[pattern & 2047],pattern),64*j));
      responder(a,i%3,i>=3);
      return a.tiles().map(tile => add({...tile, palette: 7}));
    });
  });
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
  const signals = plantSignals.map((signal,i) => signalDetail(bg,signal,i));
  return {crew,response,wagons,hooks,signals,crane:renderCrane().map(add)};
}

export function machineDetailHeader({crew,response,wagons,hooks,signals}) {
  const row = numbers => '{ ' + numbers.map(n => '0x' + n.toString(16) + 'u').join(', ') + ' }';
  return [
    'static const ZoomTile hours_crew_patterns[16][2] = {',
    ...crew.map(pose => '    ' + row(pose) + ','),
    '};',
    'static const ZoomTile hours_response_patterns[2][6][2] = {',
    ...response.map(kind => '    { ' + kind.map(row).join(', ') + ' },'),
    '};',
    'static const ZoomTile hours_wagon_patterns[2][4][3] = {',
    ...wagons.map(track => '    { ' + track.map(row).join(', ') + ' },'),
    '};',
    'static const ZoomTile hours_hook_patterns[4] = ' + row(hooks) + ';',
    'static const ZoomTile hours_plant_patterns[4][6] = {',
    ...signals.map(signal => '    ' + row(signal) + ','),
    '};',
    ''
  ].join('\n');
}
