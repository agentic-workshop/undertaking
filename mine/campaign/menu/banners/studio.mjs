// Indexed pens for the six menu paintings. The four pens on each ramp are
// midnight, shadow, surface and light. Ramps one to seven belong to the art.
import {rand, sheet} from '../../mine/press.mjs';

export const WIDTH = 160;
export const HEIGHT = 80;
export const [plum, wood, brass, amber, green, mist, rose] =
  Array.from({length: 7}, (_, i) => [0, 1, 2, 3].map(shade => (i + 1) * 4 + shade));

export function canvas() {
  const art = sheet(WIDTH, HEIGHT);
  const lights = [];
  function light(x, y, base, alt, group = 1) {
    art.dot(base, x, y);
    lights.push({x, y, base, alt, group});
  }
  return {...art, lights, light};
}

export function grain(a, pen, x, y, width, height, count, seed) {
  const random = rand(seed);
  for (let i = 0; i < count; i++) a.dot(pen, x + random(width), y + random(height));
}

export function arch(a, pen, left, right, peak, foot) {
  const width = right - left;
  const middle = (left + right) >> 1;
  a.poly(pen, left, foot, left, peak + (width >> 1), left + (width >> 3), peak + (width >> 2),
    middle, peak, right - (width >> 3), peak + (width >> 2), right, peak + (width >> 1), right, foot);
}

export function lantern(a, x, y, hook = true) {
  const {rect, line, dot, light} = a;
  if (hook) line(brass[1], x - 6, y - 8, x, y - 8, x, y - 5);
  rect(brass[1], x - 3, y - 4, x + 3, y + 6);
  line(brass[2], x - 4, y - 3, x, y - 5, x + 4, y - 3);
  rect(amber[2], x - 2, y - 2, x + 2, y + 3);
  line(amber[3], x - 1, y + 2, x, y - 1, x + 1, y + 2);
  line(brass[2], x - 4, y + 5, x + 4, y + 5);
  dot(brass[2], x, y + 7);
  light(x - 1, y - 1, amber[2], amber[3], 2);
  light(x + 1, y + 2, amber[3], amber[2], 2);
  light(x - 5, y + 1, amber[0], amber[1], 1);
}

export function tray(a, x1, y1, x2, y2, pen, shine) {
  const {poly, line} = a;
  poly(pen, x1, y1, x2, y1, x2 + 9, y2, x1 - 10, y2);
  line(shine, x1, y1, x2, y1, x2 + 9, y2);
  line(shine, x1 - 10, y2, x2 + 9, y2);
}

export function folio(a, x, y, width, length, paper = amber, cover = rose) {
  const {poly, line} = a;
  const middle = x + (width >> 1);
  poly(cover[2], x, y, middle, y + 2, x + width, y, x + width + 8, y + length + 1,
    middle + 2, y + length + 4, x - 7, y + length + 1);
  poly(paper[2], x + 2, y, middle, y + 2, x + width - 2, y, x + width + 5, y + length - 1,
    middle + 2, y + length + 1, x - 4, y + length - 1);
  poly(paper[3], x + 2, y, middle, y + 2, middle + 1, y + length - 1, x - 4, y + length - 2);
  line(cover[1], middle, y + 2, middle + 1, y + length);
  for (let i = 3; i < length - 2; i += 2) {
    line(paper[1], x + 3 - (i >> 2), y + i, middle - 3, y + i + 1);
    line(paper[1], middle + 4, y + i + 1, x + width - 3 + (i >> 2), y + i);
  }
  line(paper[1], x - 3, y + length, middle, y + length + 2, x + width + 6, y + length);
}

export function finish(a, seed) {
  // Fine dark vignette keeps the top-right dial frame and list separation calm.
  const {dot} = a;
  for (let x = 0; x < WIDTH; ++x) {
    dot(plum[0], x, 0);
    dot(plum[0], x, HEIGHT - 1);
  }
  for (let y = 0; y < HEIGHT; ++y) {
    dot(plum[0], 0, y);
    dot(plum[0], WIDTH - 1, y);
  }
  grain(a, plum[1], 1, 2, 5, 74, 26, seed);
  grain(a, plum[1], 154, 2, 5, 74, 26, seed + 73);
  return a;
}
