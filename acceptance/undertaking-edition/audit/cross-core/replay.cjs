'use strict';

// Replay the same frame-stamped pad edges using the standalone player's engine.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');

const [runtime, romPath, planPath, output, playerPath] = process.argv.slice(2);
const rom = fs.readFileSync(romPath);
const plan = JSON.parse(fs.readFileSync(planPath, 'utf8'));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const size = 160 * 144 * 4;
const keys = { a: 'A', b: 'B', up: 'up', down: 'down', left: 'left', right: 'right', start: 'start', select: 'select' };

function uniqueMatch(html, expression, label) {
  const matches = [...html.matchAll(expression)];
  assert.equal(matches.length, 1, 'Expected a single embedded ' + label);
  return matches[0][1];
}

function engine() {
  const glue = playerPath ? null : fs.readFileSync(path.join(runtime, 'binjgb.js'), 'utf8');
  if (!playerPath) {
    return { load: require(path.join(runtime, 'binjgb.js')), glue, wasm: fs.readFileSync(path.join(runtime, 'binjgb.wasm')) };
  }
  const html = fs.readFileSync(playerPath);
  const htmlText = html.toString('utf8');
  const playerRom = uniqueMatch(htmlText, /const rom=decode\('([A-Za-z0-9+/=]+)'\)/g, 'cartridge');
  assert(Buffer.from(playerRom, 'base64').equals(rom), 'Offline player embeds different cartridge bytes');
  const code = uniqueMatch(htmlText, /<script>(var Binjgb = \(\(\) => \{[\s\S]*?)<\/script>/g, 'Binjgb loader');
  const core = uniqueMatch(htmlText, /wasmBinary:decode\('([A-Za-z0-9+/=]+)'\)/g, 'Binjgb WASM');
  return { load: Function(code + '\nreturn Binjgb;')(), glue: code,
    wasm: Buffer.from(core, 'base64'), player_sha256: hash(html) };
}

function rgb555(rgba) {
  const result = Buffer.alloc(size / 4 * 3);
  for (let i = 0, j = 0; i < size; i += 4) {
    for (let channel = 0; channel < 3; channel++) result[j++] = rgba[i + channel] >>> 3;
  }
  return result;
}

async function main() {
  assert.equal(hash(rom), plan.rom_sha256, 'ROM changed since the PyBoy replay');
  const { load, glue, wasm, player_sha256 } = engine();
  const m = await load({ wasmBinary: wasm });
  const memory = (p, n) => new Uint8Array(m.HEAPU8.buffer, p, n);
  const results = {};
  for (const route of plan.routes) {
    const romPtr = m._malloc(rom.length);
    assert(romPtr, 'Could not allocate cartridge memory');
    memory(romPtr, rom.length).set(rom);
    const e = m._emulator_new_simple(romPtr, rom.length, 44100, 1024, 0);
    assert(e, 'Could not boot the cartridge');
    const joy = m._joypad_new();
    assert(joy);
    m._emulator_set_default_joypad_callback(e, joy);
    const folder = path.join(output, route.name);
    fs.mkdirSync(folder, { recursive: true });
    const read = address => m._emulator_read_mem(e, address);
    const battery = Buffer.from(route.battery, 'base64');
    function ram(write) {
      const file = m._ext_ram_file_data_new(e);
      try {
        const data = memory(m._get_file_data_ptr(file), m._get_file_data_size(file));
        assert.equal(data.length, battery.length);
        if (write) {
          data.set(battery);
          m._emulator_read_ext_ram(e, file);
        } else {
          m._emulator_write_ext_ram(e, file);
          return Buffer.from(data);
        }
      } finally {
        m._file_data_delete(file);
      }
    }
    function state() {
      // Capture only when the Book bank is mapped, as in the cartridge's idle loop.
      assert.equal(read(0xff70) & 7, 2, 'Capture occurred outside the Book bank');
      return Object.fromEntries(Object.entries(plan.fields).map(([key, [addr, width]]) => {
        return [key, width === 1 ? read(addr) : read(addr) | (read(addr + 1) << 8)];
      }));
    }
    try {
      ram(true);
      const ptr = m._get_frame_buffer_ptr(e);
      assert.equal(m._get_frame_buffer_size(e), size);
      const screen = Buffer.alloc(size);
      const shots = new Map(route.shots.map(shot => [shot.frame, shot.name]));
      const watch = new Set(route.shots.flatMap(({ start, frame }) => {
        return Array.from({ length: frame - start + 1 }, (_, index) => start + index);
      }));
      const atFrame = new Map();
      for (const [at, key, hold] of route.pad) {
        for (const [frame, value] of [[at, 1], [at + hold, 0]]) {
          if (!atFrame.has(frame)) atFrame.set(frame, []);
          atFrame.get(frame).push([keys[key], value]);
        }
      }
      const lcd = {}, captures = {};
      for (let frame = 1; frame <= route.frames; frame++) {
        for (const [key, value] of atFrame.get(frame - 1) || []) m['_set_joyp_' + key](e, value);
        const target = m._emulator_get_ticks_f64(e) + 70224;
        let event;
        let iterations = 0;
        do {
          assert(++iterations <= 5000, 'Binjgb failed to advance one LCD interval');
          event = m._emulator_run_until_f64(e, target);
          if (event & 1) screen.set(memory(ptr, size));
        } while (!(event & 4));
        if (watch.has(frame)) lcd[frame] = hash(rgb555(screen));
        if (shots.has(frame)) {
          const name = shots.get(frame);
          captures[name] = { state: state(), rgb555_sha256: lcd[frame] };
          fs.writeFileSync(path.join(folder, name + '.rgba'), screen);
        }
      }
      results[route.name] = { lcd, captures, battery_sha256: hash(ram(false)) };
    } finally {
      m._emulator_delete(e);
      m._joypad_delete(joy);
    }
  }
  fs.writeFileSync(path.join(output, 'binjgb.json'), JSON.stringify({
    wasm_sha256: hash(wasm), loader_sha256: hash(glue), player_sha256, routes: results,
  }));
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
