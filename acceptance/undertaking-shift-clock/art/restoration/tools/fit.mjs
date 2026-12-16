import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {brass} from '../../../../../mine/house/art/ink.mjs';

export const W = 160, H = 80, TW = W / 8, TH = H / 8;
export const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo, n));
export const luma = ([r, g, b]) => .268*r + .601*g + .131*b;
export const common = brass.split(' ').map(ink => [0, 2, 4].map(i => parseInt(ink.slice(i, i + 2), 16) >> 3));
export const rgb555 = ([r, g, b]) => r | (g << 5) | (b << 10);
export const tileAt = (x, y) => (y >> 3) * TW + (x >> 3);

function distance([r, g, b], [s, t, u]) {
  const dr = r-s, dg = g-t, db = b-u;
  const dy = .268*dr + .601*dg + .131*db;
  return 3.05*dy*dy + .88*dr*dr + 1.15*dg*dg + .76*db*db;
}

function pen(rgb, inks) {
  let closest = 0, error = Infinity;
  for (let i = 0; i < inks.length; i++) {
    const loss = distance(rgb, inks[i]);
    if (loss < error) { closest = i; error = loss; }
  }
  return closest;
}

export function importRGB(filename, crop) {
  const resize = crop ? ['-crop', crop, '+repage'] : [];
  const data = execFileSync('magick', [fileURLToPath(filename), ...resize, '-alpha', 'off', '-colorspace', 'sRGB',
    '-filter', 'Lanczos', '-resize', `${W}x${H}!`, '-depth', '8', 'RGB:-'], {maxBuffer: W*H*3});
  if (data.length !== W*H*3) throw Error('Expected a single portrait from ' + filename);
  return data;
}

function prepare(data, options) {
  const tiles = Array.from({length: TW*TH}, () => []);
  const colors = [];
  const {sharpen = .25, lift = .05, focus = [80, 40], accents = []} = options;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const index = (y*W+x) * 3;
    const rgb = [0, 1, 2].map(channel => {
      const v = data[index + channel];
      const neighbors = [x === 0 ? 0 : -3, x === W-1 ? 0 : 3,
        y === 0 ? 0 : -W*3, y === H-1 ? 0 : W*3];
      const mean = neighbors.reduce((sum, offset) => sum + data[index+channel+offset], 0) / 4;
      return clamp((v + (v-mean)*sharpen + Math.max(0, v-16)*lift) / (255/31), 0, 31);
    });
    const priority = Math.exp(-(((x-focus[0])/26)**2 + ((y-focus[1])/22)**2));
    const covered = x >= 136 && y < 24;
    const [r,g,b] = rgb;
    const key = g-r > 2 && g >= b-2 ? 'green' : r-g > 6 && b-g > 1 ? 'ruby' : '';
    const accent = Math.max(1, ...accents.filter(([a,t,z,d,,hue]) =>
      x >= a && x <= z && y >= t && y <= d && (!hue || key === hue)
    ).map(a => a[4]));
    tiles[tileAt(x,y)].push({rgb, weight: covered ? .24 : (1 + .65*priority)*accent});
    colors.push(rgb);
  }
  return {tiles, colors};
}

function fitPalette(pixels, candidates, passes = 8) {
  let inks = candidates;
  for (let pass = 0; pass < passes; pass++) {
    const sums = Array.from({length: 4}, () => [0, 0, 0, 0]);
    for (const {rgb, weight} of pixels) {
      const s = sums[pen(rgb, inks)];
      for (let i = 0; i < 3; i++) s[i] += rgb[i]*weight;
      s[3] += weight;
    }
    const next = inks.map((ink, id) => {
      const [r, g, b, weight] = sums[id];
      return weight ? [r, g, b].map(v => Math.round(v/weight)) : ink;
    });
    if (next.every((ink, i) => rgb555(ink) === rgb555(inks[i]))) break;
    inks = next;
  }
  return inks;
}

function tileCost(tile, inks) {
  let loss = 0;
  for (const {rgb, weight} of tile) loss += weight * distance(rgb, inks[pen(rgb, inks)]);
  return loss;
}

function initialPalette(tile) {
  let best, loss = Infinity;
  for (const axis of [luma, rgb => rgb[0], rgb => rgb[0] - rgb[2], rgb => rgb[2]]) {
    const ordered = tile.map(({rgb}) => rgb).sort((a, b) => axis(a) - axis(b));
    const seed = [.08, .33, .66, .93].map(f => ordered[Math.floor(f*(ordered.length-1))].map(Math.round));
    const inks = fitPalette(tile, seed);
    const score = tileCost(tile, inks);
    if (score < loss) { loss = score; best = inks; }
  }
  return best;
}

function seeded(random, costs, prior) {
  let idx = 0, gain = -Infinity;
  costs.forEach((candidate, id) => {
    let improvement = 0;
    for (let t = 0; t < candidate.length; t++) improvement += Math.max(0, prior[t]-candidate[t]);
    improvement *= 1 + .23*random();
    if (improvement > gain) { gain = improvement; idx = id; }
  });
  return idx;
}

function sharedPalettes(tiles) {
  const candidates = tiles.map(initialPalette);
  const costs = candidates.map(p => tiles.map(t => tileCost(t, p)));
  const commonCosts = tiles.map(t => tileCost(t, common));
  let best, bestScore = Infinity;
  for (let restart = 0; restart < 4; restart++) {
    let state = (restart+1)*120003;
    const random = restart ? () => ((state = (Math.imul(state,1664525) + 1013904223) >>> 0) / 2**32) : () => 0;
    const inks = [common];
    let prior = commonCosts;
    for (let p = 1; p < 8; p++) {
      const next = seeded(random, costs, prior);
      inks.push(candidates[next]);
      prior = prior.map((v, t) => Math.min(v, costs[next][t]));
    }
    let prev;
    for (let pass = 0; pass < 16; pass++) {
      let score = 0;
      const assignments = tiles.map(tile => {
        const errors = inks.map(p => tileCost(tile, p));
        const cost = Math.min(...errors);
        score += cost;
        return errors.indexOf(cost);
      });
      if (score < bestScore) {
        bestScore = score;
        best = inks.slice();
      }
      const signature = assignments.join('');
      if (signature === prev) break;
      prev = signature;
      for (let p = 1; p < 8; p++) {
        const group = tiles.flatMap((tile,t) => assignments[t] === p ? tile : []);
        if (group.length) inks[p] = fitPalette(group, inks[p], 6);
      }
    }
  }
  return best.map((inks, i) => i ? inks.slice().sort((a,b) => luma(a)-luma(b)) : inks);
}

function solveTiles(tiles, colors, palettes, seamWeight) {
  const tilePens = tiles.map(tile => palettes.map(p => tile.map(q => pen(q.rgb, p))));
  const cost = tiles.map(tile => palettes.map(p => tileCost(tile, p)));
  const map = cost.map(p => p.indexOf(Math.min(...p)));
  if (seamWeight) {
    const seams = tiles.map((_, tile) => {
      const x = (tile % TW)*8, y = Math.floor(tile/TW)*8;
      const neighbors = [];
      if (x) neighbors.push([tile-1, 0, 7, 8, 0, -1]);
      if (x+8 < W) neighbors.push([tile+1, 7, 0, 8, 7, 1]);
      if (y) neighbors.push([tile-TW, 0, 56, 1, 0, -W]);
      if (y+8 < H) neighbors.push([tile+TW, 56, 0, 1, 56*TW, W]);
      return neighbors.map(([other, start, opposite, stride, edge, shift]) => {
        const ideals = Array.from({length: 8}, (_, n) => {
          const pos = y*W+x+edge+n*(stride === 8 ? W : 1);
          return colors[pos].map((v, c) => v-colors[pos+shift][c]);
        });
        const penalties = palettes.map((a, ai) => palettes.map((b, bi) => ideals.reduce((sum, ideal, n) => {
          const own = a[tilePens[tile][ai][start + n*stride]];
          const near = b[tilePens[other][bi][opposite + n*stride]];
          const diff = own.map((v,c) => v-near[c]);
          return sum + distance(diff, ideal) / (1 + distance(ideal, [0,0,0])*.015);
        }, 0)));
        return {other, penalties};
      });
    });
    for (let pass = 0; pass < 8; pass++) {
      let changed = false;
      for (let step = 0; step < map.length; step++) {
        const tile = pass%2 ? map.length-1-step : step;
        const scores = cost[tile].map((error, p) => error + seamWeight *
          seams[tile].reduce((sum, s) => sum + s.penalties[p][map[s.other]], 0));
        const next = scores.indexOf(Math.min(...scores));
        if (map[tile] !== next) { map[tile] = next; changed = true; }
      }
      if (!changed) break;
    }
  }
  const pixels = new Uint8Array(W*H);
  map.forEach((id, tile) => {
    const x = (tile%TW)*8, y = Math.floor(tile/TW)*8;
    tilePens[tile][id].forEach((value, i) => {
      pixels[(y + (i >> 3))*W + x + (i & 7)] = value;
    });
  });
  return {map, pixels};
}

function refineEdges(pixels, map, colors, palette, strength) {
  for (let cycle = 0; cycle < 3; cycle++) {
    for (let step = 0; step < W*H; step++) {
      const index = cycle%2 ? W*H-1-step : step;
      const x = index%W, y = Math.floor(index/W);
      const tile = tileAt(x,y);
      const inks = palette[map[tile]];
      const ideal = colors[index];
      const neighbors = [];
      if (x > 0) neighbors.push([x-1,y]);
      if (x < W-1) neighbors.push([x+1,y]);
      if (y > 0) neighbors.push([x,y-1]);
      if (y < H-1) neighbors.push([x,y+1]);
      if (neighbors.every(([nx,ny]) => tileAt(nx,ny) === tile)) continue;
      const linked = neighbors.map(([nx,ny]) => {
        const other = ny*W+nx, nextTile = tileAt(nx,ny);
        const ink = palette[map[nextTile]][pixels[other]];
        const carry = ideal.map((q,c) => q-colors[other][c] + ink[c]);
        const edge = distance(ideal, colors[other]);
        const weight = (tile === nextTile ? .20 : strength)/(1+.035*edge);
        return [carry,weight];
      });
      let best = pixels[index], score = Infinity;
      for (let pen = 0; pen < 4; pen++) {
        const ink = inks[pen];
        const loss = distance(ink, ideal) + linked.reduce((sum,[c,w]) => sum + w*distance(ink,c), 0);
        if (loss < score) { score = loss; best = pen; }
      }
      pixels[index] = best;
    }
  }
}

export function fit(data, settings = {}) {
  const {tiles, colors} = prepare(data, settings);
  const palettes = sharedPalettes(tiles);
  const fitted = solveTiles(tiles, colors, palettes, settings.seam ?? 1.3);
  refineEdges(fitted.pixels, fitted.map, colors, palettes, settings.edge ?? .8);
  return {palettes, ...fitted};
}

export function decode(fitted, pixels = fitted.pixels) {
  const rgb = Buffer.alloc(W*H*3);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const index = y*W+x;
    fitted.palettes[fitted.map[tileAt(x,y)]][pixels[index]].forEach((c, i) => {
      rgb[index*3+i] = (c << 3) | (c >> 2);
    });
  }
  return rgb;
}

export function closestPen(fitted, rgb, x, y) {
  return pen(rgb, fitted.palettes[fitted.map[tileAt(x,y)]]);
}
