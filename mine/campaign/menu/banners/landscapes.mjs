import {rand} from '../../mine/press.mjs';
import {amber, brass, canvas, finish, grain, green, lantern, mist, plum, rose, wood} from './studio.mjs';

function ledge(a, start, end, y, depth, rail = false) {
  const {rect, line, dot} = a;
  rect(wood[0], start, y, end, y + depth);
  line(wood[2], start, y + 1, end, y + 1);
  line(wood[1], start, y + depth-1, end, y + depth-1);
  for (let x = start + 4; x < end - 1; x += 8) {
    line(wood[1], x, y + 2, x - 5, y + depth + 4);
    dot(brass[2], x, y + 2);
    if (rail) {
      line(wood[2], x, y - 7, x, y);
      dot(brass[2], x, y - 7);
    }
  }
  if (rail) line(brass[1], start, y - 6, end, y - 6);
}

export function mine() {
  const a = canvas();
  const {dot, rect, line, oval, poly, light} = a;
  rect(plum[0], 0, 0, 159, 79);
  poly(plum[1], 0,0,67,0,63,12,55,15,59,24,46,31,56,41,48,48,63,61,
    65,79,0,79);
  poly(plum[1], 92,0,159,0,159,79,101,79,104,66,98,52,109,39,102,27,96,19);
  // Fractured curls of darker shale frame the gallery cutaways.
  for (const edge of [
    [1,7,21,6,38,1,42,2,34,5,23,8,10,10,1,10],
    [3,32,13,33,22,30,33,31,46,28,49,30,38,34,23,32,12,35,1,34],
    [2,52,18,54,31,51,41,48,47,49,38,54,27,55,16,57,1,56],
    [2,74,16,73,27,70,40,71,54,67,61,68,41,74,27,73,17,76,1,77],
    [104,11,115,12,123,10,136,13,155,8,159,8,159,10,137,16,123,13,115,15,103,14],
    [107,32,121,35,126,34,138,36,155,31,159,32,140,39,126,37,120,38,108,36],
    [105,57,116,58,131,54,149,56,159,51,159,54,150,59,130,57,117,61,104,60]
  ]) poly(plum[0], ...edge);
  for (const [left,top,right,bottom,seed] of [[2,1,63,19,19],[2,21,50,39,27],[3,41,46,62,11],
    [4,65,57,78,12],[105,1,158,23,43],[109,25,155,39,96],[110,43,159,58,33],[109,61,158,78,3]]) {
    grain(a, plum[2],left,top,right-left,bottom-top,31,seed);
  }
  poly(wood[1], 0,15,18,16,24,13,38,16,57,12,60,14,42,19,28,19,21,22,0,18);
  poly(wood[1], 108,28,117,26,126,28,135,22,155,23,159,21,159,25,142,27,135,30,116,30);
  poly(rose[1], 0,45,18,42,31,44,42,40,48,41,43,44,33,47,20,46,0,48);
  line(brass[2], 7,16,23,17,32,16,41,17,50,15);
  line(brass[2], 116,27,127,28,138,24,145,24);
  line(rose[2], 2,45,18,43,28,45,42,42);
  line(plum[2], 104,72,119,68,132,70,144,66,158,65);
  // Void, narrow hoist and cross braces at the mouth of every gallery.
  rect(green[0], 65, 0, 96, 79);
  rect(green[1], 67, 0, 70, 79);
  rect(green[1], 92, 0, 95, 79);
  for (const y of [0,14,28,42,56,70]) {
    line(green[1], 70,y,92,y+14);
    line(green[1], 92,y,70,y+14);
    line(mist[1], 70,y,92,y);
  }
  for (const x of [66,95]) {
    line(wood[2], x,0,x,79);
    for (let y = 8; y < 80; y += 12) dot(brass[2], x, y);
  }
  oval(wood[1], 81, 6, 8, 6);
  oval(green[0], 81, 6, 6, 4);
  line(brass[2], 74, 4, 78, 1, 84, 1, 88, 4);
  line(wood[2], 81, 2, 81, 10);
  line(wood[2], 75, 6, 87, 6);
  dot(brass[3], 81, 6);
  ledge(a, 2, 65, 29, 5, true);
  ledge(a, 96, 159, 47, 6, true);
  ledge(a, 9, 66, 62, 6, true);
  ledge(a, 97, 157, 73, 5, false);
  line(brass[2], 79,0,79,27);
  line(wood[2], 82,0,82,27);
  poly(brass[2], 69,33,80,23,91,33,91,48,69,48);
  rect(green[0], 70,34,90,46);
  line(brass[3], 71,33,80,25,89,33);
  for (const x of [71,77,83,89]) line(brass[1], x,34,x,46);
  line(brass[3], 70,46,89,46);
  poly(amber[2], 72,44,76,40,79,41,83,38,88,41,89,44);
  line(amber[3], 75,41,77,41,79,42,83,40,85,41);
  light(83, 39, amber[2], amber[3], 4);
  light(76, 42, amber[2], amber[3], 4);
  // Ore tubs and lamps on the working landings.
  for (const [x,y] of [[27,24],[48,56],[121,41],[140,67]]) {
    oval(wood[0], x-4,y+4,2);
    oval(wood[0], x+4,y+4,2);
    poly(wood[1], x-7,y-3,x+7,y-3,x+5,y+3,x-5,y+3);
    line(brass[2], x-7,y-3,x+7,y-3);
    line(amber[2], x-4,y-4,x-2,y-6,x,y-5,x+2,y-6,x+5,y-4);
  }
  lantern(a, 14, 18);
  lantern(a, 53, 49);
  lantern(a, 112, 37);
  lantern(a, 150, 60);
  // A hand beside the tubs gives the hoist and galleries a human scale.
  oval(amber[2], 136, 36, 2, 1);
  line(wood[2], 136, 38, 135, 43, 133, 46);
  line(brass[1], 135, 42, 138, 44, 138, 46);
  line(amber[2], 136, 39, 138, 40, 140, 38);
  dot(amber[3], 137, 35);
  light(61, 27, brass[2], brass[3], 4);
  light(100, 45, brass[2], brass[3], 4);
  return finish(a, 14);
}

function sky(a) {
  const {rect, oval, line} = a;
  rect(plum[1], 0,0,159,79);
  rect(plum[2], 0,19,159,79);
  rect(rose[1], 0,34,159,79);
  oval(rose[1], 76,32,75,18);
  oval(rose[2], 86,37,61,10);
  oval(amber[2], 86,38,31,7);
  for (const [x,y,width,height] of [[22,8,26,2],[67,13,38,2],[126,7,32,3],[45,18,41,2],
    [114,21,36,2],[18,27,22,1],[142,28,27,1]]) {
    oval(plum[1],x,y,width,height);
    line(plum[2], x-width+5,y+1,x+width-2,y+1);
  }
}

function block(a, left, top, width, foot, ramp, style, lit, seed) {
  const {dot, rect, line, poly, light} = a;
  const right = left + width;
  const center = (left + right) >> 1;
  if (style === 'gable') {
    poly(ramp[1], left-2,top+3,center,top-6,right+2,top+3,right,foot,left,foot);
    line(ramp[2], left-2,top+3,center,top-6,right+2,top+3);
  } else {
    rect(ramp[1], left,top,right,foot);
    line(ramp[2], left-1,top,right+1,top);
  }
  line(ramp[2], left+1,top+3,left+1,foot);
  const chance = rand(seed);
  for (let x = left + 3; x < right - 1; x += 4) {
    for (let y = top + 6; y < foot - 1; y += 5) {
      if (chance(9) < lit) {
        line(amber[2], x,y,x,y+1);
        if (y < 55 && chance(11) === 0 && a.lights.length < 12) light(x, y, amber[2], amber[3], 4);
      } else {
        dot(ramp[2], x, y);
      }
    }
  }
}

function tower(a, x, y, height, ink, glow) {
  const {dot, line, rect, poly} = a;
  line(ink[2], x,y-4,x,y);
  poly(ink[1], x-7,y+13,x-4,y+9,x,y,x+4,y+9,x+7,y+13,x+5,y+14,
    x+5,y+height,x-5,y+height,x-5,y+14);
  line(ink[2], x-7,y+13,x-4,y+9,x,y);
  line(ink[2], x-4,y+15,x-4,y+height);
  for (let t = y+17; t < y+height-3; t += 6) {
    rect(glow, x-2,t,x-1,t+2);
    dot(glow, x+2,t);
  }
  line(ink[2], x-5,y+height-3,x+5,y+height-3);
}

function stack(a, x, top, foot, width, ink) {
  const {line, rect, oval} = a;
  for (let i = 4; i > 0; --i) oval(ink[1], x+i*4,top-i-2,i+2,1);
  rect(ink[0], x,top,x+width,foot);
  line(ink[2], x-1,top,x+width+1,top);
  line(ink[1], x+1,top+1,x+1,foot);
  line(ink[1], x-1,top+4,x+width+1,top+4);
}

export function city() {
  const a = canvas();
  const {dot, rect, line, oval, poly, light} = a;
  sky(a);
  for (let i = 0; i < 15; ++i) {
    const x = i*12 - 3;
    const top = 39 - (i*13 % 11);
    block(a, x,top,10,55,rose,i%3 ? 'flat' : 'gable',2,i+42);
  }
  for (const [x,y,h] of [[19,24,29],[44,19,34],[93,24,28],[105,19,33],[121,20,33],[148,25,28]]) {
    tower(a, x, y, h, plum, amber[1]);
  }
  // Saint Orra's industrial Gothic roofs flank the higher clock and spire.
  block(a, 51,32,37,61,green,'gable',5,17);
  tower(a, 57,20,40,green,amber[2]);
  tower(a, 81,21,41,green,amber[2]);
  tower(a, 68,7,55,green,amber[2]);
  oval(brass[1], 68,33,5);
  oval(amber[3], 68,33,4);
  line(wood[0], 68,31,68,33,70,34);
  light(69, 32, amber[2], amber[3], 2);
  // A furnace district on either side of the bridge.
  block(a, 1,46,29,64,wood,'gable',7,23);
  block(a, 33,43,18,62,plum,'flat',6,33);
  block(a, 94,43,25,63,wood,'flat',5,43);
  block(a, 123,45,35,63,green,'gable',7,53);
  for (const [x,t,f,w] of [[9,22,43,4],[25,16,44,3],[100,19,43,4],[113,13,45,4],[135,26,45,5]]) {
    stack(a, x,t,f,w,plum);
  }
  for (const [left,right,y] of [[5,27,51], [34,49,49], [94,118,50], [126,155,51]]) {
    line(wood[2], left,y,right,y);
    for (let x = left; x < right; x += 4) dot(amber[2], x, y + 1);
  }
  rect(green[0], 0,64,159,79);
  poly(green[1], 13,79,37,64,124,64,151,79);
  for (let i = 0; i < 25; ++i) {
    const x = ((i * 73) % 107)+24, y = i % 15 + 65;
    line(i % 3 ? rose[1] : amber[1], x,y,x+2+(i%6),y);
  }
  // The quay rail and low stone arches stay anchored in the full plate.
  rect(wood[0], 0,54,159,64);
  line(brass[2], 0,57,159,57);
  line(wood[2], 0,55,159,55);
  line(plum[2], 0,61,159,61);
  for (let x = 5; x < 158; x += 18) {
    oval(wood[0], x,65,9,6);
    oval(green[0], x,66,6,4);
    line(amber[1], x-5,65,x-3,63,x+2,63);
    dot(amber[2], x, 55);
    light(x, 54, amber[1], amber[2], 1);
  }
  return finish(a, 31);
}

function coach(a, left, y, width, height) {
  const {dot, rect, line, oval, poly, light} = a;
  const right = left + width;
  poly(wood[1], left,y+2,left+3,y,right-2,y,right+2,y+3,right,y+height,left,y+height);
  line(wood[2], left,y+2,left+3,y,right-2,y,right+1,y+2);
  rect(green[1], left+2,y+3,right-2,y+height-1);
  for (let x = left + 3; x < right - 2; x += 5) {
    rect(amber[1], x, y+4, x+2, y+height-5);
    dot(amber[3], x, y+5);
    light(x+1, y+5, amber[1], amber[2], 2);
  }
  line(brass[2], left+1,y+height-3,right-1,y+height-3);
  for (const x of [left+3,right-3]) {
    oval(wood[0], x,y+height+1,3,3);
    dot(brass[2], x, y+height+1);
  }
}

function wagon(a) {
  const {dot, rect, line, oval, poly} = a;
  // Two bound crates sit on the open freight wagon behind the tender.
  poly(wood[1], 49,31,57,29,61,32,61,42,49,43);
  poly(wood[2], 49,31,57,29,61,32,53,34);
  line(brass[2], 50,33,58,32,58,40,50,41,50,33,58,40);
  poly(wood[1], 61,34,69,32,74,35,74,43,61,44);
  line(wood[2], 61,34,69,32,74,35,65,37,61,34);
  line(brass[2], 62,36,69,35,69,42,62,42,62,36,68,42);
  rect(green[0], 46,41,76,49);
  line(wood[2], 46,42,76,43);
  line(wood[1], 46,46,75,47);
  for (const x of [51,70]) {
    oval(wood[0], x,50,4,3);
    oval(brass[1], x,50,3,2);
    line(wood[0], x,48,x,52);
    dot(brass[2], x,50);
  }
  line(wood[2], 76,47,79,48);
}

function driver(a, x, y, radius) {
  const {dot, line, oval} = a;
  oval(wood[0], x,y,radius+1);
  oval(wood[2], x,y,radius);
  oval(green[0], x,y,radius-1);
  line(brass[2], x-radius+1,y,x+radius-1,y);
  line(brass[1], x,y-radius+1,x,y+radius-1);
  line(brass[1], x-radius+2,y+radius-2,x+radius-2,y-radius+2);
  oval(brass[1], x,y,2);
  dot(brass[3], x,y);
  dot(wood[2], x-radius+1,y-2);
}

export function trade() {
  const a = canvas();
  const {dot, rect, line, oval, poly, light} = a;
  sky(a);
  poly(mist[1], 0,37,12,34,31,31,52,34,64,30,86,28,103,34,116,26,131,25,146,31,159,30,159,56,0,56);
  poly(plum[1], 0,37,17,40,50,37,72,40,111,35,159,39,159,68,0,68);
  rect(wood[0],0,61,159,79);
  poly(wood[1], 0,74,7,52,30,46,159,61,159,79,0,79);
  for (const [x,y,spread] of [[9,49,4],[19,50,5],[31,51,6],[45,53,8],[62,55,9],
    [80,57,10],[98,59,12],[118,61,13],[140,64,14],[158,66,15]]) {
    line(wood[2], x,y-1,x-4,y+spread);
  }
  line(brass[2], 4,49,40,51,84,56,119,61,159,66);
  line(wood[0], 4,50,40,52,84,57,119,62,159,67);
  line(brass[2], 5,52,41,56,84,65,119,71,159,78);
  line(wood[0], 5,53,41,57,84,66,119,72,157,79);
  // A line of illuminated coaches approaches behind the cargo engine.
  coach(a, 10,31,17,15);
  coach(a, 26,31,22,17);
  wagon(a);
  poly(wood[1], 75,29,92,26,101,31,102,49,74,52);
  line(wood[2], 74,29,91,26,100,30);
  rect(wood[0], 78,31,93,44);
  rect(amber[1], 80,32,89,40);
  rect(amber[2], 81,33,87,37);
  line(green[1], 84,32,84,40);
  light(86, 35, amber[2], amber[3], 4);
  // Steam bends back across the cool sky.
  for (const [x,y,rx,ry] of [[122,23,5,4],[116,19,8,3],[108,17,10,4],[99,15,13,4],
    [88,14,12,4],[73,12,13,3],[54,11,12,2]]) oval(plum[2], x,y,rx,ry);
  line(mist[2], 57,10,75,11,92,14,109,16,122,21);
  light(100, 14, mist[2], mist[1], 1);
  light(89, 14, mist[2], mist[1], 1);
  rect(green[0], 120,23,126,36);
  line(brass[2], 119,24,127,24);
  line(green[2], 121,25,121,34);
  poly(green[1], 92,36,104,34,125,35,140,42,144,53,131,58,92,51);
  line(green[2], 93,37,105,35,125,36,136,41);
  line(green[3], 97,38,107,37,119,38);
  for (const x of [97,105,113,121]) {
    dot(brass[2], x, 42);
    line(green[2], x+1,42,x+1,46);
  }
  line(brass[2], 92,45,111,46,130,51);
  oval(green[0], 135,47,10,12);
  oval(green[2], 136,46,8,10);
  oval(green[1], 136,46,7,9);
  owl(a,136,45);
  line(wood[0], 79,46,97,48,118,50,138,53);
  line(wood[2], 79,47,97,49,118,51,138,54);
  for (const [x,y,r] of [[85,51,4],[97,52,5],[111,54,6],[131,56,6]]) {
    driver(a,x,y,r);
  }
  line(wood[0], 91,52,110,53,131,55);
  line(brass[3], 92,53,110,54,131,56);
  dot(wood[0], 97, 53);dot(wood[0], 111, 54);dot(wood[0], 131, 56);
  line(brass[2], 129,55,137,51,145,51);
  rect(brass[1], 138,49,145,51);
  poly(wood[1], 134,55,145,53,153,59,149,64,139,62);
  line(brass[2], 137,56,146,55,152,59,149,62);
  grain(a, wood[2], 20, 70, 77, 8, 22, 72);
  grain(a, plum[2], 107, 64, 48, 14, 16, 87);
  return finish(a, 61);
}

function owl(a, x, y) {
  const {dot, oval, light} = a;
  oval(brass[2], x,y,5,5);
  oval(amber[2], x,y,4,4);
  oval(amber[3], x,y,2,3);
  light(x+1,y-2,amber[2],amber[3],4);
  light(x-1,y+1,amber[3],amber[2],4);
  dot(amber[2],x+7,y);
}
