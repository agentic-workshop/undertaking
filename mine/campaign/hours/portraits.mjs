// Five-row cabinet cards drawn in integer LCD pixels and packed as native CGB tiles.
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {page} from '../../house/art/ink.mjs';
import {rider} from '../../house/art/rider.mjs';
import {portrait as interview} from '../art/portraits.mjs';

const width = 160, rows = 5, height = 8 * rows;
const K = 4, dusk = 5, mould = 6, pearl = 7;
const night = 8, wall = 9, slate = 10, lantern = 11;
const clothDark = 12, cloth = 13, seam = 14, braid = 15;
const skinDark = 16, skinShadow = 17, skin = 18, light = 19;
const shade = 20, hair = 21, strand = 22, sheen = 23;
const foilDark = 24, foil = 25, amber = 26, gilt = 27;
const linenShadow = 29, linen = 30, white = 31;

const hall = '181521 292535 484255 777180';
const settings = [
  '1d1625 3e2b35 71505a b88874', // Mine, coal haze and slag
  '191827 293345 4b6679 7ba5ad', // Rail, steel and winter light
  '221726 413048 745572 ac859e', // Ward, slate roofs and violet dusk
];
const coats = [
  ['241a24 5e3941 97564e d48c67','1e1b25 514543 867364 c8ab87','291b24 634231 9d694d d9a971'],
  ['181a2a 353a64 59638f 969cbd','17262c 284b55 4b7781 82aeb0','211b2f 4a3f65 726593 a396bd'],
  ['261927 5c3350 996082 c996af','2a1b25 633d4b 95576b c68d92','281c2c 4f3a58 795d81 b092b4'],
];
const skins = [
  '361d2b 734039 ba754f e6a274',
  '492735 955449 d89569 f9c695',
  '342236 784455 b47174 e9b09b',
  '48313b 986473 dc9a94 f4cabc',
  '32202a 613833 9b5c48 d38d68',
  '522e37 a5625c e1a07f ffd2a4',
];
const hairInks = [
  '211521 512c31 9b5440 d9905c','1d1523 393142 625263 a18790',
  '261e29 61515b 9c888e e3c5b5','241823 543336 815c53 bc937f',
  '2e1c27 64363e a85c52 dc9872','221929 474052 7a727f b2a49f',
];
const hardware = '251a26 785246 ca9969 f5d294';
const paper = '211b2b 4a4052 aa9097 ffe2c2';

// Read the register at build time so a candidate's seal and wardrobe use
// the same vocation as the hiring interview.
const leaders = readFileSync(new URL('./leaders.c',import.meta.url),'utf8');
const register = leaders.split('static const Candidate candidates')[1]?.split('};')[0] ?? '';
const roles = [...register.matchAll(/,\s*HV_(MINE|RAIL|WARD)\s*\}/g)].map(([,key])=>['MINE','RAIL','WARD'].indexOf(key));
if (roles.length!==48) throw Error('Expected all 48 vocations in the House register');
export function vocation(id) {
  return roles[id];
}

function moulding(a) {
  const {box:b, dot:d, line:l} = a;
  b(K,0,0,159,39);
  b(dusk,1,2,158,36);
  b(K,3,3,156,35);
  l(mould,1,37,158,37); l(dusk,1,38,158,38);
  l(mould,2,1,157,1); l(dusk,2,2,157,2);
  for (const x of [2,157]) {
    l(mould,x,7,x,32);
    for (const y of [6,33]) {
      l(mould,x-2,y,x,y-2,x+2,y,x,y+2,x-2,y);
      d(pearl,x,y);
    }
  }
  for (const x of [10, 13, 146, 149]) {
    d(foil,x,1); d(foil,x,37);
  }
}

function setting(a, role, x, y, mirrored = false) {
  const at = (points) => points.map((p,i) => i % 2 ? p + y : x + (mirrored ? -p : p));
  const l = (ink,...points) => a.line(ink,...at(points));
  const f = (ink,...points) => a.plane(ink,...at(points));
  const d = (ink,u,v) => a.dot(ink,...at([u,v]));
  f(night,0,20,4,9,11,5,16,3,31,3,39,12,42,20,38,26,5,26);
  l(wall,0,20,4,9,12,5,17,3,31,3,39,12,42,20);
  l(wall,0,26,8,25,37,25,42,26);
  if (role === 0) {
    f(wall,1,20,8,13,14,12,20,15,25,11,30,8,34,12,41,18,41,23,0,23);
    l(slate,7,16,14,12,21,15); l(slate,23,15,30,8,34,12);
    l(slate,25,24,27,11,30,11,32,25); l(slate,25,15,32,15);
    l(slate,26,22,31,17,27,17,32,23);
    f(night,10,23,13,18,19,18,23,24);
    l(slate,10,23,13,18,19,18,23,24); d(lantern,16,21); d(slate,16,22);
    l(wall,6,24,37,24); d(slate,6,24); d(slate,34,24);
  } else if (role === 1) {
    f(wall,1,26,2,19,9,15,15,14,20,15,28,12,38,14,41,18,42,25);
    l(slate,2,25,8,14,14,16,18,21); l(slate,31,13,36,13,40,21);
    l(slate,4,22,13,20,31,19,41,17); l(slate,4,25,13,23,31,22,41,20);
    for (const [u,v] of [[9,23],[15,22],[21,21],[28,21],[37,19]]) l(slate,u,v,u+1,v+1);
    l(slate,7,19,7,10,12,10); l(slate,27,17,27,7,32,7);
    l(wall,10,10,20,11,30,7,39,9); d(lantern,11,10); d(lantern,31,7);
  } else {
    f(wall,2,25,2,20,8,19,8,15,11,13,15,17,15,22,18,22,18,16,24,10,29,16,29,21,33,21,33,16,37,13,41,17,41,24);
    l(slate,8,20,8,15,11,13,15,17,15,22);
    l(slate,18,21,18,16,24,10,29,16,29,21);
    l(slate,33,21,33,16,37,13,41,17);
    l(slate,24,10,24,6); d(lantern,24,8); d(lantern,24,18);
    d(slate,11,18); d(slate,20,19); d(slate,28,21); d(lantern,37,19);
  }
}

function cartouche(a) {
  const {oval:o, line:l, dot:d} = a;
  o(mould,79,20,34,18); o(K,79,21,32,17); o(dusk,79,21,30,16);
  l(pearl,49,15,51,12,57,8,63,6); l(mould,45,22,47,16,49,15);
  l(mould,97,5,105,8,109,11,114,18);
  for (const [x,y] of [[54,12],[61,8],[100,8],[107,11],[112,16]]) d(pearl,x,y);
}

function seal(a, x, y, role) {
  const at = (points) => points.map((p,i) => p + (i % 2 ? y : x));
  const l = (ink,...points) => a.line(ink,...at(points));
  const f = (ink,...points) => a.plane(ink,...at(points));
  const d = (ink,u,v) => a.dot(ink,...at([u,v]));
  const o = (ink,u,v,w,h) => a.oval(ink,x+u,y+v,w,h);
  // Bound spray around a die-cut shield. The implement in the field marks vocation.
  for (const sign of [-1,1]) {
    const m = (points) => points.map((p,i) => i%2 ? p : p*sign);
    l(foil,...m([0,13,6,12,13,7,15,1,15,-4]));
    for (const [u,v] of [[7,12],[11,10],[14,7],[15,3],[16,-1]]) {
      l(amber,...m([u,v,u+2,v-1,u+3,v-3]));
      d(foil,u*sign,v-2);
    }
    l(foil,...m([4,-11,6,-14,11,-13,12,-10]));
    d(amber,9*sign,-13);
  }
  f(foilDark,-10,-8,-6,-10,6,-10,10,-8,9,4,6,8,0,12,-6,8,-9,4);
  l(amber,-10,-8,-6,-10,6,-10,10,-8,9,4,6,8,0,12,-6,8,-9,4,-10,-8);
  f(foil,-7,-6,-5,-8,5,-8,7,-6,6,3,3,7,0,9,-3,7,-6,3);
  f(foilDark,-6,-5,-4,-7,5,-7,6,-5,5,3,3,6,0,8,-3,6,-5,3);
  if (role === 0) {
    l(amber,-4,-2,0,-5,4,-2); l(gilt,0,-4,0,4); l(foil,-1,5,1,5);
  } else if (role === 1) {
    o(amber,0,0,4,4); o(foilDark,0,0,3,3); l(amber,-2,-2,2,2);
    l(amber,-2,2,2,-2); d(gilt,0,0);
  } else if (role === 2) {
    l(amber,-4,0,0,-4,4,0); l(amber,-3,0,-3,4,3,4,3,0);
    l(gilt,0,0,0,4); d(amber,0,-1);
  } else {
    l(gilt,-4,-4,-4,4); l(gilt,4,-4,4,4); l(amber,-4,0,4,0);
    d(amber,0,-3); d(amber,0,3);
  }
  o(amber,0,-13,2,1); d(gilt,0,-14);
}

function portraitPen(a, x, facing) {
  const at = (points) => points.map((p,i) => i % 2 ? p : x + p * facing);
  return {
    d: (c,...p) => a.dot(c,...at(p)),
    l: (c,...p) => a.line(c,...at(p)),
    f: (c,...p) => a.plane(c,...at(p)),
    o: (c,u,v,w,h) => a.oval(c,x+u*facing,v,w,h),
  };
}

function coat(p, role, cut) {
  const {d,l,f} = p;
  const lapel = [[-12,27,0,32,9,27],[ -10,27,-1,31,10,24],[-14,25,-2,32,10,27]][cut];
  f(K,-29,36,-24,31,-16,28,-10,27,9,26,15,30,22,31,27,36,20,37,-23,37);
  f(cloth,-27,36,-23,32,-16,30,-9,28,-2,34,7,30,13,30,21,32,24,36);
  f(clothDark,-27,36,-15,34,-11,31,-7,32,-4,36); f(clothDark,6,36,11,31,18,32,23,36);
  l(seam,-24,34,-18,31,-12,29); l(seam,12,30,20,33,23,35);
  f(linenShadow,-8,27,-3,31,4,30,8,28,5,35,0,36); l(linen,-7,28,-2,33,4,32,7,29);
  f(clothDark,lapel[0],lapel[1],lapel[2],lapel[3],lapel[4],lapel[5],3,36,-5,36);
  l(seam,lapel[0],lapel[1],lapel[2],lapel[3],lapel[4],lapel[5]);
  d(braid,-18,33); d(braid,16,34);
  if (role === 0) {
    l(seam,-17,30,-12,30,-5,37); l(clothDark,9,31,4,37);
    l(braid,-15,32,-13,32); d(amber,-14,33); d(seam,-11,35);
  } else if (role === 1) {
    l(foil,6,34,9,31,14,30); l(amber,7,34,9,32,14,31);
    d(gilt,11,31); d(amber,-5,34); d(amber,-3,36);
  } else {
    l(linen,-11,30,-8,31,-5,34); l(foil,-8,33,-2,36,2,36,4,35);
    d(amber,-7,33); d(gilt,4,35); d(braid,-14,32);
  }
}

function face(p, details) {
  const {d,l,f,o} = p;
  const {jaw, profile, eyes, mark, age, beard, mood} = details;
  const brow = [14,15,16][eyes];
  const jawLeft = [-6,-9,-7,-8][jaw];
  const chin = [-3,-5,-4,-2][jaw];
  const cheek = [7,8,6,9][jaw];
  const bridge = [-11,-10,-12][profile];
  const tip = [-13,-11,-16][profile];
  const ear = [9,8,10][profile];
  f(skinDark,-4,22,6,21,9,28,5,32,0,33,-7,28);
  f(skinShadow,-4,23,6,22,7,27,4,31,0,32,-6,28);
  l(light,-5,27,-1,30,3,30); l(skinDark,2,30,6,28);
  f(K,-12,12,-9,8,-3,7,6,8,11,14,11,22,cheek+1,27,4,30,chin,30,jawLeft-1,27,-10,23,tip-1,20,bridge-1,17);
  f(skinShadow,-11,12,-8,9,-3,8,6,9,10,14,10,21,cheek,26,3,29,chin,29,jawLeft,26,-9,22,tip,20,bridge,17);
  f(skin,-10,12,-7,10,2,9,5,12,4,16,6,20,3,25,0,27,chin,28,jawLeft,25,-9,22,tip,20,bridge,17);
  f(light,-10,13,-6,11,-1,11,2,12,-4,14,0,17,-4,21,-8,21,tip,20,bridge,17);
  f(skinShadow,0,16,5,17,7,21,4,24,3,23,4,20,2,19,-2,20);
  l(skinDark,-6,21,-8,20,-11,21); d(light,tip,19);
  o(skinDark,ear,20,3,4); o(skinShadow,ear,20,2,3);
  l(skin,ear+1,18,ear-1,18,ear-1,21); d(light,ear+1,18); d(skinDark,ear,21);
  if (profile!==2) {
    l(shade,-10,brow,-8,brow-1,-5,brow-1,-4,brow);
    l(skinDark,-10,brow+2,-6,brow+2,-5,brow+3);
    d(light,-9,brow+2); d(light,-6,brow+3);
  }
  l(shade,-3,brow+1,0,brow-1,4,brow-1,6,brow+(mood===2 ? 1 : 0));
  l(skinDark,-3,brow+3,0,brow+2,4,brow+2,5,brow+3);
  d(white,0,brow+2); d(light,3,brow+3);
  if (mood===0) l(skinDark,-8,24,-4,24,-1,23);
  else if (mood===1) l(skinDark,-8,24,-5,25,-1,24,0,23);
  else l(skinDark,-8,24,-5,23,-3,23,0,24);
  d(light,-5,25);
  l(skinShadow,-6,26,-2,27,1,26);
  if (age) { l(skinShadow,-7,brow+4,-6,brow+5); l(skinShadow,3,brow+4,5,brow+5); }
  if (age === 2) { l(skinShadow,-5,12,0,11,3,12); l(skinDark,5,24,3,27); }
  if (beard === 1) {
    f(hair,-9,23,-6,23,-4,22,0,23,1,24,-5,24,-8,25); d(strand,-5,23);
  } else if (beard === 2) {
    f(hair,-9,24,-7,23,-5,24,-6,26,-3,27,2,26,5,22,8,20,8,26,3,30,-4,31,-8,28);
    l(strand,-7,27,-4,29,0,29,3,27,5,24); d(sheen,-3,29);
    l(hair,-9,23,-6,23,-3,22,-1,23);
  } else if (beard === 3) {
    f(shade,6,17,8,18,7,24,3,27,3,24,5,22); l(strand,7,19,6,23,4,25);
    l(hair,-8,24,-6,23,-2,23,1,24,3,23); d(strand,-4,23);
  }
  if (mark === 1) { // One round lens across the lit eye.
    const x=profile===2 ? 7 : 0;
    l(foilDark,x-10,14,x-6,13,x-3,16,x-4,19,x-9,20,x-11,18,x-10,14);
    l(amber,x-10,14,x-7,13,x-4,15); d(gilt,x-11,16); l(foil,x-4,19,x-3,23,x-1,26);
  } else if (mark === 2) {
    l(skinDark,4,17,4,19,2,22); d(light,5,19); d(light,4,21);
  } else if (mark === 3) {
    d(skinDark,-6,21); d(skinShadow,-8,20); d(skinDark,-3,21); d(skinDark,3,20);
  } else if (mark === 4) {
    d(foilDark,ear,23); d(amber,ear,24); d(gilt,ear+1,24); d(foil,ear,25);
  }
}

function hairstyle(p, style, rear) {
  const {d,l,f,o} = p;
  if (rear) {
    if (style === 0 || style === 2) {
      f(shade,2,5,12,8,15,14,14,24,17,29,11,32,4,31,-1,27);
      f(hair,11,12,13,16,12,23,15,29,10,30,8,25,10,19);
      l(strand,13,14,12,20,13,25,15,28);
      if (style === 0) { l(hair,16,27,20,30,17,33,12,34,7,33); d(strand,18,31); }
    } else if (style === 5) {
      o(shade,9,8,8,7); o(hair,10,7,6,5);
      l(strand,5,6,9,3,13,4,15,7); l(sheen,8,4,11,4,13,5);
      l(strand,14,9,11,10,7,9); d(amber,10,10);
    }
    return;
  }
  const shapes = [
    [-14,13,-14,9,-11,7,-9,4,0,2,9,4,14,10,13,18,10,20,8,15,4,10,-4,8,-10,10,-12,14],
    [-11,15,-11,10,-8,7,-3,6,5,6,10,8,13,12,13,18,10,18,9,13,5,9,-3,8,-8,10,-9,14],
    [-15,13,-14,8,-9,4,-2,3,7,3,12,5,15,11,15,19,11,22,9,16,4,11,-4,9,-10,11,-12,15],
    [-14,13,-15,9,-11,6,-10,4,-4,4,-1,2,4,3,10,4,14,8,15,16,10,19,7,14,2,9,-3,8,-8,12,-12,14],
    [-15,12,-15,8,-12,7,-12,5,-8,4,-6,2,-1,3,2,2,7,3,11,5,14,8,16,12,14,18,10,21,7,15,2,11,-3,10,-9,11,-12,14],
    [-14,13,-13,9,-9,5,-3,4,0,3,8,3,11,6,13,12,12,17,9,18,7,13,0,9,-5,9,-10,10,-12,13],
    [-12,12,-11,8,-7,5,2,4,9,6,12,9,12,16,10,18,7,14,4,9,-4,8,-8,10,-10,13],
    [-14,13,-14,9,-11,6,-6,4,0,4,2,3,9,5,12,8,13,13,11,18,9,15,7,11,3,8,-1,8,-6,11,-11,13],
    [-13,12,-13,7,-8,5,-9,3,-3,2,1,4,3,3,7,4,11,7,12,11,12,17,10,19,8,15,4,10,-1,9,-6,11,-10,12],
  ];
  f(shade,...shapes[style]);
  if (style === 1) { l(strand,-10,12,-8,11,-5,9); l(strand,7,9,10,11,12,15); d(sheen,-7,9); return; }
  if (style === 4) {
    for (const [x,y] of [[-9,7],[-5,5],[-1,6],[3,5],[7,6],[11,9],[11,13],[-8,10],[0,9],[5,9]]) {
      o(hair,x,y,2,2); l(strand,x-1,y,x,y-1,x+1,y-1); d(shade,x+1,y+1);
    }
    d(sheen,-6,5); d(sheen,3,4); d(sheen,8,6);
    return;
  }
  f(hair,-12,10,-8,6,-3,5,0,5,-3,8,-7,10,-11,12);
  f(hair,1,4,8,5,11,8,12,12,10,16,8,11,5,8,1,6);
  l(strand,-11,9,-7,7,-4,6,-1,5); l(strand,3,5,7,6,11,10);
  l(sheen,-8,7,-5,6,-3,6); d(sheen,5,6);
  if (style === 0 || style === 3 || style === 7 || style === 8) {
    l(strand,-12,11,-9,10,-7,8); l(strand,1,6,5,8,8,12);
    l(hair,8,9,9,13,8,16,10,19); d(strand,9,17);
  }
  if (style === 2) { l(strand,12,8,13,13,12,17,11,19); l(sheen,12,11,12,13); }
  if (style === 5) { d(gilt,8,7); l(amber,8,8,7,10); }
}

function headgear(p, role, gear) {
  const {d,l,f,o} = p;
  if (!gear) return;
  if (gear === 1 && role === 0) {
    f(shade,-17,12,-15,9,-13,9,-11,5,-7,3,5,3,12,6,14,10,17,10,18,12,13,13,-4,13,-15,14);
    f(cloth,-13,9,-10,5,-5,4,4,4,10,6,13,10,2,10,-7,11);
    l(braid,-13,9,-10,6,-7,5); l(seam,2,10,11,9,14,10); l(seam,-16,12,-8,12);
    o(foilDark,-5,8,4,4); o(amber,-5,8,3,3); o(foil,-5,8,2,2); d(gilt,-6,7); d(white,-5,7);
  } else if (gear === 1 && role === 1) {
    f(shade,-17,12,-14,9,-13,4,-8,2,6,2,11,4,13,9,10,12,1,13,-8,14,-15,14);
    f(cloth,-12,8,-11,4,-7,3,6,3,10,5,11,8);
    l(seam,-11,5,-7,4,3,4,8,5); l(amber,-12,9,-7,8,7,8,11,9);
    l(braid,-16,12,-9,12,-4,11); d(gilt,-3,8);
  } else if (gear === 1) {
    f(shade,-17,12,-10,8,-8,4,-6,2,5,2,10,5,10,8,17,9,19,11,11,12,2,12,-6,13,-15,14);
    f(cloth,-8,7,-6,3,4,3,8,5,8,8,0,8); l(braid,-13,11,-6,9,7,8,15,9);
    l(amber,-8,7,-2,7,3,8,9,7); d(gilt,-6,7);
  } else if (gear === 2 && role === 0) {
    l(foilDark,-12,13,-9,10,5,10,10,13); l(amber,-12,13,-9,11,-3,11,1,12,6,11,10,13);
    for (const x of [-8,4]) {
      o(foilDark,x,13,4,3); o(foil,x,13,3,2); l(amber,x-2,12,x+2,12); d(gilt,x-1,13);
    }
  } else if (gear === 2 && role === 1) {
    l(foilDark,11,18,10,23,13,27,12,31); l(amber,11,18,11,23,14,27,13,31);
    o(foilDark,10,19,4,5); o(foil,10,19,3,4); l(gilt,9,16,8,17,8,20); d(amber,11,21);
  } else if (gear === 2) {
    l(shade,7,8,10,4,12,3,12,6,10,9,8,11); l(braid,8,9,11,4); d(amber,8,9);
    l(seam,11,8,15,5,18,5,16,8,12,10); d(linen,15,6);
  } else {
    l(foil,4,8,7,10,9,13); d(gilt,5,8); d(amber,7,10); d(gilt,8,11);
  }
}

// Identity is the seed. The varied casts are independent of list position,
// deed, hiring, office assignment, saved rank, and other changing state.
function seeded(id) {
  let state = ((id + 71) * 0x45d9f3b) >>> 0;
  return (n) => {
    state = (Math.imul(state,1664525) + 1013904223) >>> 0;
    return (state >>> 16) % n;
  };
}

function miniature(a, id, role, next) {
  const p = portraitPen(a,78+next(7)-3,next(2) ? 1 : -1);
  const style = (id + Math.floor(id/9) + next(3)) % 9;
  const cap = next(6);
  const beard = style === 1 || style === 6 || style === 7 || style === 8 ? next(4) : 0;
  const age = style === 1 ? 2 : next(3);
  hairstyle(p,style,true);
  coat(p,role,next(3));
  face(p,{profile:next(3),jaw:next(4),eyes:next(3),mark:next(5),mood:next(3),beard,age});
  hairstyle(p,style,false);
  headgear(p,role,cap < 4 ? cap : 0);
}

function rgb555(c) {
  return [c&31,(c>>5)&31,c>>10].map(v => (v*8).toString(16).padStart(2,'0')).join('');
}

function heritageCard(source) {
  return Array.from({length:8},(_,i)=>source.palette.slice(i*4,i*4+4).map(rgb555).join(' '));
}

function heritagePens(a, source, inks, id) {
  // The older interview begins as a hand-drawn plate at twice this scale.
  // Keep the darkest strokes from those original features in the reduction.
  const pens = inks.flatMap(ramp=>ramp.split(' ')).map(hex=>{
    const n = Number.parseInt(hex,16);
    return [n>>16,(n>>8)&255,n&255];
  });
  const shadeOf = (r,g,b)=>r*3+g*6+b;
  const lookup = new Map();
  function pen(r,g,b) {
    const key = (r<<16)|(g<<8)|b;
    if (!lookup.has(key)) {
      let best = 0, error = Infinity;
      pens.forEach(([R,G,B],i)=>{
        const e = 3*(r-R)**2+6*(g-G)**2+(b-B)**2;
        if (e < error) { best = i; error = e; }
      });
      lookup.set(key,best+4);
    }
    return lookup.get(key);
  }
  const crop = [9,0,-1,-1,-1,0,0][id];
  for (let y=3;y<37;y++) {
    for (let x=46;x<114;x++) {
      if ((x-79)**2/33**2 + (y-20)**2/17**2 > 1) continue;
      const sy = Math.min(78,y*2+crop), sx = (x-40)*2;
      const positions = [sy*width+sx,sy*width+sx+1,(sy+1)*width+sx,(sy+1)*width+sx+1];
      const pixels = positions.map(pos=>source.image.subarray(pos*3,pos*3+3));
      const sorted = pixels.map((rgb,i)=>[shadeOf(...rgb),i]).sort((u,v)=>u[0]-v[0]);
      const weight = sorted[3][0]-sorted[0][0]>410 ? [2,3,3,2] : [1,1,1,1];
      const rgb = [0,1,2].map(k=>Math.round(sorted.reduce((sum, [,idx],j)=>sum+pixels[idx][k]*weight[j],0)/weight.reduce((a,b)=>a+b)));
      a.dot(pen(...rgb),x,y);
    }
  }
}

export function cabinetCard(id) {
  if (!Number.isInteger(id) || id < 0 || id > 48) throw new RangeError('Cabinet card identity');
  const role = id===48 ? 2 : vocation(id), next = seeded(id);
  let inks = [hall,settings[role],coats[role][next(3)],skins[next(6)],hairInks[next(6)],hardware,paper];
  const old = id === 0 ? rider() : id < 7 ? interview(id-1) : null;
  if (old) {
    const ramps = heritageCard(old);
    const chosen = [[2,4,5,6],[1,3,4,5],[1,2,3,5],[2,3,4,6],[2,4,5,6],[2,4,5,7],[2,3,4,5]][id];
    inks = [hall,settings[role],ramps[chosen[0]],ramps[chosen[1]],ramps[chosen[2]],hardware,ramps[chosen[3]]];
  }
  const a = page(rows,inks);
  moulding(a);
  if (id === 48) {
    setting(a,0,9,5); setting(a,2,150,5,true);
    cartouche(a);
    seal(a,79,20,3);
    a.line(foil,46,20,52,20,56,18,62,20); a.line(foil,96,20,102,18,106,20,112,20);
    a.dot(gilt,55,18); a.dot(gilt,103,18);
  } else {
    setting(a,role,8,5);
    cartouche(a);
    if (old) heritagePens(a,old,inks,id);
    else miniature(a,id,role,next);
    seal(a,135,20,role);
    a.line(foil,29,32,39,32,44,30); a.dot(amber,32,32);
  }
  // Keep the engraved finish beneath the bust constant across text pages.
  a.line(mould,40,37,118,37); a.line(dusk,40,38,118,38);
  a.lock(1,0,0,7,39); a.lock(1,152,0,159,39);
  return a.finish();
}

function table() {
  const values = [], keys = new Map();
  return {
    values,
    enroll(value) {
      const key = value.join(',');
      if (!keys.has(key)) {
        keys.set(key,values.length);
        values.push(value);
      }
      return keys.get(key);
    },
  };
}

const mirror = Array.from({length:256},(_,byte)=>{
  let out = 0;
  for (let bit=0;bit<8;bit++) out = (out << 1) | ((byte >> bit) & 1);
  return out;
});
function tileVariant(tile) {
  const across = tile.map(v=>mirror[v]);
  const upside = (pattern) => Array.from({length:16},(_,i)=>pattern[14-i+(i&1)*2]);
  const variants = [tile,across,upside(tile),upside(across)];
  const order = variants.map((v,i)=>[Buffer.from(v).toString('hex'),i]);
  order.sort((a,b)=>a[0]<b[0] ? -1 : a[0]>b[0] ? 1 : 0);
  const flip = order[0][1];
  return [variants[flip],flip];
}

function packedTile(tile) {
  const bytes = [];
  for (let half=0;half<16;half+=8) {
    const cursor = bytes.length;
    bytes.push(0);
    for (let bit=0;bit<8;bit++) if (tile[half+bit]) {
      bytes[cursor] |= 1<<bit;
      bytes.push(tile[half+bit]);
    }
  }
  return bytes;
}

function renderBank(target, name, cards) {
  const tiles = table(), ramps = table(), strips = [6,9,5].map(table);
  const cardRows = [], rampRows = [], uses = [];
  for (const card of cards) {
    rampRows.push(Array.from({length:8},(_,i)=>ramps.enroll(card.palette.slice(i*4,i*4+4))));
    const cells = card.map.map((local,i)=>{
      const [shape,flip] = tileVariant(card.tiles.slice(local*16,local*16+16));
      const index = tiles.enroll(shape), palette = card.attributes[i];
      if (palette > 7 || index > 1023) throw Error('Portrait tile descriptor overflow');
      uses[index] = (uses[index] ?? 0)+1;
      return (index << 5) | (flip << 3) | palette;
    });
    const runs = [];
    for (let y=0;y<5;y++) {
      let left = y*20;
      [6,9,5].forEach((span,i)=>{
        runs.push(strips[i].enroll(cells.slice(left,left+span)));
        left += span;
      });
    }
    cardRows.push(runs);
  }
  if (ramps.values.length > 256 || strips.some(t=>t.values.length>256)) throw Error('Portrait strip index overflow');
  const data = [
    ['uint16_t','ramps[][4]',ramps.values],
    ['uint8_t','colours[][8]',rampRows],
    ['uint8_t','bands[][15]',cardRows],
    ['uint16_t','lefts[][6]',strips[0].values],
    ['uint16_t','middles[][9]',strips[1].values],
    ['uint16_t','rights[][5]',strips[2].values],
  ];
  const totalBytes = () => data.reduce((n,[type,,values])=>n+values.flat().length*(type==='uint16_t' ? 2 : 1),0);
  let budget = totalBytes()+tiles.values.length*16;
  const options = tiles.values.map((tile,id)=>{
    const compact = packedTile(tile);
    return {id,compact,saved:14-compact.length};
  }).filter(option=>option.saved>0);
  // Preserve direct 16-byte copies for frequently drawn tiles. Spend the
  // bank budget on the patterns that avoid the most decompression per byte.
  options.sort((a,b)=>b.saved/uses[b.id]-a.saved/uses[a.id]);
  const compact = new Map();
  for (const option of options) {
    if (budget <= 14650) break;
    compact.set(option.id,option.compact);
    budget -= option.saved;
  }
  if (budget>14650) throw Error(`${name} exceeds art bank budget`);
  const slots = [], literal = [], offsets = [], stream = [];
  tiles.values.forEach((tile,id)=>{
    if (compact.has(id)) {
      slots[id] = 1024 | offsets.length;
      offsets.push(stream.length);
      stream.push(...compact.get(id));
    } else {
      slots[id] = literal.length;
      literal.push(tile);
    }
  });
  strips.forEach(strip=>strip.values.forEach(row=>row.forEach((cell,i)=>{
    row[i] = (slots[cell>>5] << 5) | (cell&31);
  })));
  data.push(['uint16_t','offsets[]',offsets],['uint8_t','compressed[]',stream],['uint8_t','patterns[][16]',literal]);
  const bytes = (rows,n=16) => rows.map((v,i)=>(Array.isArray(v)?`\n    {${v.join(',')}},`:`${i%n?' ':'\n    '}${v},`)).join('');
  const contents = '/* Generated by campaign/hours/portraits.mjs. */\n'+data.map(([type,key,values])=>
    `static const ${type} ${key} = {${bytes(values)}\n};\n`).join('');
  writeFileSync(join(target,name+'.inc'),contents);
  return {
    profiles:cards.length, storedPatterns:tiles.values.length,
    bytes:totalBytes(), compactPatterns:offsets.length,
  };
}

export function writePortraitAssets(target) {
  mkdirSync(target,{recursive:true});
  const cards = Array.from({length:49},(_,id)=>cabinetCard(id));
  const banks = [renderBank(target,'portraits_local',cards.slice(0,22)),renderBank(target,'portraits_reach',cards.slice(22))];
  console.log('House of Hours portrait data', JSON.stringify(banks));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  if (!process.argv[2]) throw Error('Specify the generated Hours artwork directory');
  writePortraitAssets(process.argv[2]);
}
