const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const [runtime, romFile, traceFile, ramFile, stop, firstVerbose] = process.argv.slice(2);
const files = path.resolve(runtime);
const Binjgb = require(path.join(files, 'binjgb.js'));
const rom = fs.readFileSync(romFile);
const trace = JSON.parse(fs.readFileSync(traceFile));
const battery = fs.readFileSync(ramFile);
const symbols = Object.fromEntries([...fs.readFileSync(romFile.replace(/\.gbc$/, '.noi'), 'utf8')
  .matchAll(/^DEF (\S+) 0x([0-9A-Fa-f]+)$/mg)].map(m=>[m[1],parseInt(m[2],16)]));
async function main() {
  const m = await Binjgb({wasmBinary:fs.readFileSync(path.join(files,'binjgb.wasm'))});
  const mem = (p,n)=>new Uint8Array(m.HEAP8.buffer,p,n);
  const ptr = m._malloc(rom.length);
  mem(ptr,rom.length).set(rom);
  const e = m._emulator_new_simple(ptr,rom.length,44100,1024,0);
  m._emulator_set_default_joypad_callback(e,m._joypad_new());
  const fd=m._ext_ram_file_data_new(e);
  mem(m._get_file_data_ptr(fd),m._get_file_data_size(fd)).set(battery);
  m._emulator_read_ext_ram(e,fd);
  m._file_data_delete(fd);
  const r = addr => m._emulator_read_mem(e, addr & 65535);
  const tick = ()=>m._emulator_get_ticks_f64(e);
  const bytes = (symbol, n) => Array.from({length:n},(_,i)=>r(symbols[symbol]+i));
  const state = ()=>({
    ui: bytes('_ui',7),
    zoom: bytes('_mine_zoom_telemetry',17),
    sampled:r(symbols._mine_pad_sample),
    settled:r(symbols._mine_frame_settled),
    pending:r(symbols._mine_view_pending),
    LY:r(0xff44)
  });
  const eventByFrame = new Map();
  for (const [at, name, hold=trace.hold_frames] of trace.pad) {
    const key = name.length===1 ? name.toUpperCase() : name;
    const apply = (f,on)=>{
      const events=eventByFrame.get(f)||[];
      events.push([key,on]);
      eventByFrame.set(f,events);
    };
    apply(at,1); apply(at+hold,0);
  }
  const capture = Object.fromEntries(Object.entries(trace.captures).map(([k,o])=>[o.frame, k]));
  for (let frame=0; frame<Number(stop||trace.frames); ++frame) {
    for(const [key,on] of eventByFrame.get(frame)||[]) m['_set_joyp_'+key](e,on);
    const target=tick()+70224;
    let events = 0;
    for (let i=0;!(events&4);++i) {
      if (i>5000) throw Error(JSON.stringify({frame,events,tick:tick()}));
      events=m._emulator_run_until_f64(e,target);
    }
    if (frame>=Number(firstVerbose)) console.log(JSON.stringify({frame:frame+1, at:tick(),
      inputs: eventByFrame.get(frame), ...state()}));
    if (Object.hasOwn(capture,frame+1)) {
      const buf = mem(m._get_frame_buffer_ptr(e),m._get_frame_buffer_size(e)).slice();
      const normalized=Buffer.alloc(buf.length/4*3);
      for(let n=0;n<buf.length/4;n++) for(let c=0;c<3;c++) normalized[3*n+c] = buf[n*4+c]>>>3;
      const hash=crypto.createHash('sha256').update(normalized).digest('hex');
      console.log(JSON.stringify({capture:capture[frame+1],rgb555_sha256:hash,frame:frame+1,...state()}));
    }
  }
  const finalRam=m._ext_ram_file_data_new(e);
  m._emulator_write_ext_ram(e,finalRam);
  const image=mem(m._get_file_data_ptr(finalRam),m._get_file_data_size(finalRam)).slice();
  const sha=crypto.createHash('sha256').update(image).digest('hex');
  console.log(JSON.stringify({battery_sha256:sha}));
  m._file_data_delete(finalRam);
}
main().catch(error=>{console.error(error);process.exitCode=1;});
