'use strict';

// Run the packaged WASM in Node, with the same per-interval LCD latch as
// chronicle-handover.js. The caller supplies the verified route plan.
const fs = require('node:fs');
const { createHash } = require('node:crypto');

function onlyMatch(text, pattern, name) {
  const matches = [...text.matchAll(pattern)];
  if (matches.length !== 1) throw Error('Missing or ambiguous ' + name);
  return matches[0][1];
}

const [htmlPath, routesPath] = process.argv.slice(2);
const html = fs.readFileSync(htmlPath, 'utf8');
const glue = onlyMatch(html, /<script>(var Binjgb = \(\(\) => \{[\s\S]*?)<\/script>/g, 'Binjgb loader');
const rom = Buffer.from(onlyMatch(html, /const rom=decode\('([A-Za-z0-9+/=]+)'\)/g, 'cartridge'), 'base64');
const wasm = Buffer.from(onlyMatch(html, /wasmBinary:decode\('([A-Za-z0-9+/=]+)'\)/g, 'WASM cartridge engine'), 'base64');
const hash = data => createHash('sha256').update(data).digest('hex');
const work = JSON.parse(fs.readFileSync(routesPath, 'utf8'));

function rgb555(rgba) {
  const rgb = Buffer.alloc(160 * 144 * 3);
  for (let src = 0, dst = 0; src < rgba.length; src += 4) {
    for (let channel = 0; channel < 3; channel++) rgb[dst++] = rgba[src + channel] >>> 3;
  }
  return hash(rgb);
}

async function main() {
  if (work.rom !== hash(rom) || work.html !== hash(html)) throw Error('Replay input identity differs');
  const m = await Function(glue + '\nreturn Binjgb;')()({ wasmBinary: wasm });
  const memory = (p, n) => new Uint8Array(m.HEAP8.buffer, p, n);
  const keys = { a: 'A', b: 'B', up: 'up', down: 'down', left: 'left', right: 'right', start: 'start', select: 'select' };

  function ram(e, input) {
    const fd = m._ext_ram_file_data_new(e);
    try {
      const buffer = memory(m._get_file_data_ptr(fd), m._get_file_data_size(fd));
      if (buffer.length !== 8192) throw Error('Unexpected battery size');
      if (input) {
        buffer.set(input);
        m._emulator_read_ext_ram(e, fd);
      } else {
        m._emulator_write_ext_ram(e, fd);
        return Buffer.from(buffer);
      }
    } finally {
      m._file_data_delete(fd);
    }
  }

  function replay(route, frames, stop, cutoff = Infinity) {
    const romPtr = m._malloc(rom.length);
    if (!romPtr) throw Error('ROM memory unavailable');
    memory(romPtr, rom.length).set(rom);
    const e = m._emulator_new_simple(romPtr, rom.length, 44100, 1024, 0);
    if (!e) throw Error('Could not boot the cartridge');
    const pad = m._joypad_new();
    m._emulator_set_default_joypad_callback(e, pad);
    try {
      if (route.parent) ram(e, Buffer.from(work.books[route.parent], 'base64'));
      const pixels = memory(m._get_frame_buffer_ptr(e), m._get_frame_buffer_size(e));
      if (pixels.length !== 160 * 144 * 4) throw Error('Unexpected LCD size');
      const lcd = Buffer.alloc(pixels.length);
      const comparisons = Object.create(null);
      const releases = [];
      let cursor = 0;
      let exported = route.parent ? Buffer.from(work.books[route.parent], 'base64') : null;
      for (let at = 0; at <= stop; at++) {
        if (frames.has(at)) comparisons[at] = rgb555(lcd);
        if (at === stop) break;
        while (releases.length && releases[0][0] === at) {
          const [, key] = releases.shift();
          m['_set_joyp_' + key](e, 0);
        }
        while (cursor < route.pad.length && route.pad[cursor][0] === at && at < cutoff) {
          const [, name] = route.pad[cursor++];
          const key = keys[name];
          m['_set_joyp_' + key](e, 1);
          releases.push([at + 4, key]);
        }
        const target = m._emulator_get_ticks_f64(e) + 70224;
        let event;
        let iterations = 0;
        do {
          if (++iterations > 5000) throw Error('Binjgb failed to advance one LCD interval');
          event = m._emulator_run_until_f64(e, target);
          if (event & 1) lcd.set(pixels);
        } while (!(event & 4));
        if (m._emulator_was_ext_ram_updated(e)) exported = ram(e);
      }
      return { route: route.name, comparisons,
        saved: exported?.toString('base64'), finalRam: ram(e).toString('base64') };
    } finally {
      m._joypad_delete(pad);
      m._emulator_delete(e);
    }
  }
  for (const route of work.routes) {
    const frames = new Set(Object.values(route.eyes).flatMap(eyes => Object.values(eyes)));
    const result = replay(route, frames, route.frames);
    result.handoverOnly = {};
    for (const [label, next] of Object.entries(route.handoverOnly)) {
      if (Object.values(route.eyes[label]).some(frame => result.comparisons[frame] === route.expected[label])) continue;
      // The complete route pressed a button at the capture boundary.
      // A +1 display latch for takeover must replay without that new press.
      result.handoverOnly[label] = replay(route, new Set([next]), next, next - 1).comparisons[next];
    }
    process.stdout.write('BINJGB_RESULT ' + JSON.stringify(result) + '\n');
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
