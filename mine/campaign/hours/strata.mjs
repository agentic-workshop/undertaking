import {encode, rand, sheet} from '../mine/press.mjs';

// These are hand-cut survey symbols. The larger face shares the same silhouette
// and ink ramp. All animated detail is confined to one aligned hardware tile.
const cuts = {
  HARD: [
    '10111221 21122210 22322101 22111011 11001122 10112122 11222210 22221011',
  ],
  CAVERN: [
    '22122212 21021102 20010002 10000001 10000001 10001001 12012211 21121122',
  ],
  COAL: [
    '11121111 11220011 12000221 10012001 02000021 10120001 11200112 11111211',
  ],
  WATER: [
    '11111101 02222022 21001101 12221221 11232111 11111111 12022121 20111021',
    '11111101 02222022 21001101 11222122 11123211 11111111 12022121 20111021',
    '11111101 02222022 21001101 21122212 11112321 11111111 12022121 20111021',
  ],
  COPPER: [
    '11111211 11112201 11022111 11221121 12201211 21022101 11201011 12011111',
    '11111211 11113201 11032111 11221121 12201211 21022101 11201011 12011111',
    '11111211 11112201 11022111 11321121 13201211 21022101 11201011 12011111',
  ],
  FOXFIRE: [
    '11121111 11321121 11202101 12022111 10322021 11012011 11101111 11211111',
    '11131111 11333121 11232101 12022111 10322021 11012011 11101111 11211111',
    '11121111 11321121 11202101 12032111 10333121 11032011 11101111 11211111',
  ],
};

function detail(name, frame) {
  const art = sheet(24, 24);
  const {dot, rect, line, poly} = art;
  const random = rand(6523);
  const grains = [
    [2,4], [3,15], [4,12], [6,17], [8,2], [9,22],
    [15,21], [17,2], [19,8], [20,18], [22,6], [22,20],
  ];
  if (name === 'CAVERN') {
    // Hollow space bounded by broken flowstone. Its centre stays dark enough
    // for a creature, even when the reticle crosses the mouth.
    poly(1, 0,0, 23,0, 23,21, 20,17, 20,9, 17,6, 6,5, 3,9, 2,17, 0,19);
    line(2, 0,5, 3,4, 8,2, 14,2, 17,4, 20,4, 23,7);
    poly(2, 5,3, 9,2, 8,5, 8,9, 6,6);
    poly(2, 14,2, 18,4, 17,5, 17,9, 16,6, 15,6);
    line(1, 2,5, 1,9, 1,14, 0,17);
    line(2, 22,9, 21,12, 22,14, 21,16);
    poly(1, 0,20, 5,20, 8,18, 11,18, 13,14, 14,19, 17,20, 20,18, 23,20, 23,23, 0,23);
    line(2, 0,22, 5,22, 8,20, 12,20, 13,17, 15,21, 20,21, 23,20);
    for (const [x,y] of [[2,7],[4,3],[9,3],[19,5],[16,22],[4,21]]) dot(2,x,y);
    return art.tiles();
  }
  rect(1, 0,0, 23,23);
  for (const [x,y] of grains) {
    dot(random(4) ? 2 : 0,x,y);
    if (random(3) === 0) dot(0,x+1,y+1);
  }
  if (name === 'HARD') {
    // A compressed fault, with crystalline plates on opposite sides.
    poly(2, 0,7, 5,6, 9,2, 17,1, 23,0, 20,4, 14,6, 9,9, 2,10, 0,13);
    poly(2, 0,19, 6,15, 11,15, 16,12, 22,12, 23,9, 23,15, 17,18, 12,17, 7,21, 3,21, 0,23);
    line(0, 0,16, 7,12, 12,12, 16,8, 19,8, 23,5);
    line(0, 0,17, 7,13, 11,13, 15,10, 19,10, 23,6);
    line(0, 0,9, 7,7, 12,4, 17,3, 23,0);
    line(0, 7,20, 9,18, 12,17, 19,17, 23,15);
    line(3, 10,11, 12,10, 14,9);
    line(2, 13,22, 16,21, 20,21, 23,19);
  } else if (name === 'COAL') {
    // Black glass faces with broken luster and a dark bituminous ribbon.
    poly(0, 0,12, 4,10, 8,10, 14,6, 20,5, 23,2, 23,12, 19,14, 13,17, 5,18, 0,22);
    for (const [x,y,w] of [[4,14,2],[9,13,3],[15,10,3],[20,8,2],[16,15,2],[8,17,2]]) {
      poly(1, x-w,y+2, x-w,y-1, x,y-3, x+w,y-2, x+w,y+1, x,y+3);
      line(2, x-w,y, x,y-2, x+w-1,y-1);
      line(0, x-1,y+2, x,y, x+w,y-1);
    }
    line(2, 0,11, 4,9, 8,9, 14,5, 19,4, 23,1);
    dot(3,9,11); dot(3,15,8); dot(2,3,16);
  } else if (name === 'WATER') {
    // Horizontal ink and a flat shoreline read as a pool at the 8px lens.
    // Only the small reflection mid-channel moves at the detailed lens.
    poly(0, 0,5, 4,3, 7,4, 12,3, 19,4, 23,5, 23,18, 19,18,
      16,20, 8,19, 4,20, 0,18);
    poly(1, 0,8, 23,8, 23,17, 18,17, 13,19, 6,18, 0,17);
    line(2, 0,7, 23,7);
    line(2, 2,10, 5,10, 7,9);
    line(2, 16,11, 20,11, 22,10);
    line(2, 3,14, 6,14);
    line(2, 16,15, 19,15, 21,14);
    line(2, 7,18, 10,18, 13,19, 17,17, 21,17);
    line(3, 8+frame,12, 11+frame,12);
    line(2, 9+frame,13, 12+frame,13);
    dot(3,frame === 2 ? 15 : 13+frame,11);
  } else if (name === 'COPPER') {
    // A wide angular fracture with small plates and orange metal on the edges.
    poly(0, 0,17, 5,16, 7,12, 11,13, 14,8, 18,8, 23,4, 23,10,
      19,12, 17,13, 14,15, 10,17, 7,16, 5,20, 0,21);
    line(2, 0,17, 5,16, 7,12, 11,13, 14,8, 18,8, 23,4);
    line(2, 1,20, 5,19, 8,15, 12,16, 16,12, 18,11, 21,10);
    poly(2, 10,13, 13,10, 15,11, 15,13, 12,15);
    line(1, 11,14, 13,11, 14,12, 13,14);
    line(2, 7,12, 8,8, 6,5, 8,1);
    line(2, 16,13, 19,16, 18,20, 21,23);
    if (frame === 1) line(3, 12,11, 14,9, 15,9);
    if (frame === 2) line(3, 8,12, 11,13, 12,13);
  } else if (name === 'FOXFIRE') {
    // A serrated crown of long crystals. Only the moving reflection is drawn
    // at full intensity in its strip, so the entire seam never blinks.
    poly(0, 1,17, 4,9, 7,10, 7,7, 11,8, 12,2, 16,8, 17,13, 21,10, 23,14,
      21,19, 14,22, 6,21);
    for (const [x,y,r] of [[6,10,3],[12,3,4],[19,11,3]]) {
      poly(2, x-r,y+8, x-r,y+4, x,y, x+r,y+4, x+r,y+7, x,y+10);
      poly(1, x,y+1, x+r,y+4, x+r,y+7, x,y+10);
      line(2, x,y+5, x+2,y+6);
      line(3, x-r,y+5, x-r,y+4, x-1,y+1);
    }
    line(2, 1,19, 6,19, 12,22, 18,19, 22,18);
    if (frame === 1) {
      line(3, 10,4, 12,2, 13,3); dot(3,12,1); dot(2,14,4);
    }
    if (frame === 2) {
      line(3, 11,6, 13,6, 15,7); dot(3,13,5); dot(3,13,7);
    }
  }
  return art.tiles();
}

const palettes = {HARD:4, CAVERN:1, COAL:2, WATER:4, COPPER:5, FOXFIRE:6};
export const hoursCells = Object.entries(cuts).flatMap(([name, cuts]) =>
  cuts.map((cut, frame) => ({
    name: 'HOURS_' + name + (cuts.length > 1 ? '_' + frame : ''),
    palette: palettes[name],
    overview: [...cut.replaceAll(' ', '')].map(Number),
    pixels: detail(name, frame),
  })),
).map((cell, i) => ({...cell, id:104+i}));

export function stoneOverviewHeader() {
  const hex = n => '0x' + n.toString(16).padStart(2, '0');
  const rows = hoursCells.map(({name, overview}) =>
    '    { ' + encode(overview).map(hex).join(', ') + ' }, /* ' + name + ' */',
  );
  return '/* Generated by campaign/hours/strata.mjs. */\n' +
    'static const uint8_t stone_ink[][16] = {\n' + rows.join('\n') + '\n};\n';
}
