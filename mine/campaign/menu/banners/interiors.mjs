import {amber, arch, brass, canvas, finish, folio, grain, green, lantern, mist, plum, rose, tray, wood} from './studio.mjs';

function panelling(a, floor, panels) {
  const {rect, line, dot} = a;
  rect(plum[1], 0, 0, 159, floor);
  for (const [left, right] of panels) {
    rect(wood[1], left, 9, right, floor - 6);
    line(wood[2], left + 1, floor - 6, left + 1, 10, right, 10);
    line(wood[0], right, 11, right, floor - 6, left + 2, floor - 6);
  }
  rect(wood[0], 0, floor, 159, 79);
  line(plum[2], 0, floor - 1, 159, floor - 1);
  for (let x = -100; x < 260; x += 18) line(wood[1], 80 + ((x - 80) >> 2), floor, x, 79);
  for (const y of [floor + 3, floor + 11, floor + 23]) line(plum[1], 0, y, 159, y);
  for (let x = 8; x < 157; x += 10) dot(wood[1], x, 5);
}

function fittings(a, x, y, radius) {
  const {dot, line, oval} = a;
  oval(wood[0], x, y + 1, radius + 2);
  oval(brass[2], x, y, radius + 1);
  oval(brass[1], x, y, radius);
  oval(amber[2], x, y, radius - 1);
  for (const [dx, dy] of [[0,-radius + 2], [0,radius - 2], [radius - 2,0], [-radius + 2,0]]) {
    dot(brass[0], x + dx, y + dy);
  }
  line(wood[0], x, y - 3, x, y, x + 3, y + 1);
  dot(amber[3], x, y);
}

function mullion(a, left, right, peak, bottom) {
  const {line, rect} = a;
  const middle = (left + right) >> 1;
  arch(a, wood[0], left, right, peak, bottom);
  arch(a, brass[1], left + 2, right - 2, peak + 2, bottom - 2);
  arch(a, green[2], left + 3, right - 3, peak + 4, bottom - 3);
  arch(a, green[1], left + 7, right - 7, peak + 5, bottom - 4);
  line(brass[2], middle, peak + 3, middle, bottom - 2);
  for (let y = peak + 14; y < bottom - 3; y += 8) {
    line(wood[0], left + 2, y, right - 2, y);
    line(green[3], left + 4, y + 1, middle - 2, y + 1);
  }
  rect(brass[1], left - 2, bottom, right + 2, bottom + 2);
}

export function house() {
  const a = canvas();
  const {dot, rect, line, oval, poly, light} = a;
  panelling(a, 56, [[1,17], [19,43], [45,109], [111,134], [136,158]]);
  for (const box of [[6,27,9,49], [31,52,10,49], [114,136,10,46], [139,156,10,46]]) mullion(a, ...box);
  // The grill and clock mark the counter at the centre of the counting room.
  arch(a, wood[0], 56, 108, 2, 54);
  arch(a, wood[2], 59, 105, 6, 53);
  arch(a, wood[1], 62, 102, 9, 51);
  arch(a, green[0], 65, 99, 13, 49);
  rect(wood[1], 65, 31, 99, 48);
  for (let x = 66; x < 99; x += 4) line(brass[1], x, 29, x, 47);
  for (let x = 61; x < 104; x += 6) dot(brass[2], x, 32);
  fittings(a, 82, 24, 7);
  oval(amber[1], 82, 8, 8, 2);
  for (const x of [54,109]) {
    rect(brass[1], x - 1, 14, x + 1, 43);
    line(brass[2], x - 1, 16, x - 1, 40);
    lantern(a, x, 38);
  }
  rect(wood[0], 56, 50, 112, 67);
  rect(wood[1], 57, 49, 109, 64);
  line(wood[2], 57, 49, 109, 49, 109, 62, 57, 62, 57, 49);
  line(wood[2], 60, 52, 106, 52, 106, 59, 60, 59, 60, 52);
  tray(a, 56, 45, 107, 47, wood[2], brass[2]);
  poly(amber[2], 75,45,82,43,91,45,90,47,75,47);
  line(amber[3], 77,45,82,44,88,45);
  line(wood[2], 83,46,87,46);
  // Paper and a row of counters on the near desk catch the left-hand lamp.
  poly(wood[0], 0, 65, 34, 54, 74, 59, 91, 79, 0, 79);
  poly(wood[2], 0, 63, 34, 52, 73, 57, 90, 74, 0, 74);
  line(brass[2], 0, 64, 34, 53, 73, 58, 88, 73);
  folio(a, 15, 59, 36, 10);
  for (const [x,y] of [[58,63],[65,65],[71,68],[63,69]]) {
    oval(brass[2], x, y, 2, 1);
    light(x, y - 1, amber[2], amber[3], 4);
  }
  poly(green[0], 121, 55, 152, 54, 159, 58, 159, 77, 132, 77);
  line(green[1], 125, 56, 149, 56, 157, 62, 157, 72, 133, 71, 125, 56);
  grain(a, plum[2], 3, 2, 153, 5, 26, 16);
  light(83, 20, amber[2], amber[3], 4);
  return finish(a, 17);
}

function tracery(a) {
  const {dot, line, oval, rect, poly, light} = a;
  arch(a, wood[0], 42, 116, 1, 54);
  arch(a, wood[2], 44, 114, 2, 51);
  arch(a, plum[0], 46, 112, 3, 50);
  line(brass[1], 60,25,66,16,71,12,79,9,87,12,92,16,98,25);
  line(brass[1], 72,17,76,12,79,11,82,12,86,17);
  dot(amber[3], 79, 11);
  oval(brass[2], 79, 29, 18, 13);
  oval(brass[1], 79, 29, 17, 12);
  oval(rose[2], 79, 29, 15, 11);
  const petal = [[79,18],[87,19],[92,23],[94,29],[92,34],[87,38],
    [79,40],[71,38],[67,34],[64,29],[67,23],[71,19]];
  for (let i = 0; i < petal.length; i++) {
    const [x,y] = petal[i];
    const [nx,ny] = petal[(i + 1) % petal.length];
    const cx = (x + nx) >> 1, cy = (y + ny) >> 1;
    const tipX = (cx + 79) >> 1, tipY = (cy + 29) >> 1;
    poly([rose[3], amber[2], green[2], mist[2]][i % 4], 79,29,x,y,nx,ny);
    line(brass[1], 79,29,x,y);
    dot(amber[3], tipX, tipY);
    dot(brass[1], cx, cy);
  }
  oval(brass[1], 79, 29, 5, 4);
  oval(amber[3], 79, 29, 3, 2);
  for (const x of [52,61,70,79,88,97,106]) {
    const peak = 40 - (Math.abs(x - 79)>>3);
    arch(a, brass[1], x-4, x+4, peak, 51);
    arch(a, x%2 ? rose[2] : green[2], x-3, x+3, peak+2, 50);
    line(amber[2], x - 2, 46, x, 43, x + 2, 45, x, 49, x-2, 46);
    dot(amber[3], x, 46);
    light(x + 1, 46, rose[2], amber[2], 2);
  }
  light(79, 10, brass[2], amber[3], 4);
  light(84, 24, rose[2], rose[3], 4);
  line(brass[2], 44, 53, 113, 53);
  rect(brass[1], 45, 54, 113, 56);
}

function steward(a, x, y, coat, facing, profile = false) {
  const {dot, line, oval, poly} = a;
  poly(plum[0], x-11,y+21,x-10,y+14,x-5,y+10,x-3,y+7,x+4,y+7,
    x+5,y+11,x+10,y+15,x+12,y+25,x-8,y+25);
  poly(coat[1], x-10,y+22,x-8,y+15,x-4,y+12,x,y+15,x+3,y+12,
    x+7,y+16,x+9,y+25,x-8,y+25);
  line(coat[2], x-9,y+20,x-8,y+16,x-4,y+12,x-1,y+17);
  oval(plum[0], x,y+4,5,7);
  oval(wood[1], x+facing,y+5,3,5);
  line(wood[2], x+facing*4,y+2,x+facing*4,y+7,x+facing*2,y+9);
  if (profile) dot(amber[2], x + facing*3, y + 5);
  line(brass[1], x-3,y+11,x,y+13,x+2,y+11);
  line(coat[2], x+3,y+15,x+6,y+20,x+6,y+23);
  dot(brass[2], x+1,y+18);
}

export function council() {
  const a = canvas();
  const {dot, rect, line, poly} = a;
  panelling(a, 54, [[1,35],[37,47],[113,123],[125,158]]);
  mullion(a, 12, 34, 8, 49);
  mullion(a, 126, 148, 8, 49);
  tracery(a);
  lantern(a, 39, 27);
  lantern(a, 117, 28);
  // The people cross the lower edge of the glass, leaving the rose visible.
  steward(a, 22, 40, rose, 1, true);
  steward(a, 44, 33, green, 1, true);
  steward(a, 63, 38, wood, 1);
  steward(a, 80, 35, green, -1, true);
  steward(a, 98, 37, rose, -1);
  steward(a, 125, 36, wood, -1, true);
  steward(a, 146, 42, plum, -1);
  poly(wood[0], 31,61,121,60,155,76,152,79,4,79,2,73);
  tray(a, 27, 57, 126, 72, wood[2], brass[2]);
  line(wood[1], 10, 68, 70, 67, 110, 69, 145, 69);
  for (let x = 41, y = 61; x < 121; x += 21, y++) {
    line(amber[2], x,y,x+9,y,x+11,y+3,x-1,y+3,x,y);
    dot(amber[3], x+3,y+1);
  }
  rect(wood[1], 7, 74, 149, 77);
  line(brass[1], 8, 76, 147, 76);
  return finish(a, 55);
}

export function study() {
  const a = canvas();
  const {dot, rect, line, oval, poly, light} = a;
  panelling(a, 48, [[1,40],[42,105],[107,158]]);
  mullion(a, 94, 127, 2, 43);
  for (let x = 6; x < 91; x += 18) {
    rect(wood[0], x, 21, x+14, 36);
    line(brass[1], x, 21, x+14, 21, x+14, 36);
    for (let i = 0; i < 4; ++i) {
      const height = 7 + ((x + 3 * i) % 6);
      const ink = [green,rose,wood,brass][i];
      rect(ink[1], x + 1 + i * 3, 35 - height, x + 3 + i * 3, 35);
      line(ink[2], x + 1 + i * 3, 28, x + 1 + i * 3, 34);
    }
    line(wood[2], x-2, 37, x+15, 37);
  }
  tray(a, 15, 38, 143, 77, wood[2], brass[2]);
  for (const y of [49,56,64,74]) line(wood[1], 1, y, 158, y);
  poly(green[2], 8,60,37,41,75,44,84,60,51,76,14,71);
  poly(green[1], 11,60,39,43,74,46,81,59,51,74,16,69);
  line(green[3], 17,59,34,52,48,56,53,50,68,52,76,57);
  line(brass[2], 21,67,37,60,50,64,68,57,77,59);
  for (const [x,y] of [[29,55],[45,54],[52,63],[68,58]]) oval(amber[2], x, y, 2,1);
  folio(a, 58, 42, 44, 13);
  line(amber[2], 62, 59, 104, 57, 107, 60, 67, 63);
  line(wood[1], 68, 61, 94, 59);
  // Magnifying stand, tuning arm and glass specimen against the green map.
  oval(wood[0], 121, 60, 18,5);
  oval(brass[2], 121, 59, 17,4);
  oval(brass[1], 121, 58, 15,3);
  poly(brass[1], 113,58,111,53,117,49,124,44,125,29,130,27,134,33,131,47,124,53,119,59);
  line(brass[3], 115,54,122,49,126,45,128,34);
  line(wood[0], 119,55,127,50,131,44);
  line(brass[2], 112,34,120,30,129,27,128,24,117,28,112,30);
  rect(wood[0], 108, 29, 114, 35);
  line(amber[2], 109,29,115,31,113,35);
  oval(mist[2], 115, 46, 5,2);
  line(mist[3], 112,45,117,45);
  light(115, 45, mist[2], mist[3], 4);
  lantern(a, 143, 33, false);
  rect(brass[1], 142, 40, 144, 47);
  oval(brass[2], 143, 48, 7,2);
  poly(brass[2], 77,74,93,68,102,68,96,72,77,74);
  line(brass[0], 62,77,87,71);
  dot(amber[3], 75,73);
  light(126, 45, brass[2], brass[3], 4);
  return finish(a, 87);
}
