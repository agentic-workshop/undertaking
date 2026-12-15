// Each interval is the same single LCD interval used by the standalone player.
// All button releases precede the selected screen. No later decision is sent.
async function approach(scene) {
  const info = $('approach'),
    bar = $('journeyProgress'),
    text = $('journeyProgressLabel');
  const nav = document.querySelector('nav'),
    header = document.querySelector('main > header');
  nav.inert = header.inert = true;
  nav.style.visibility = 'hidden';
  info.hidden = false;
  const initial = new Image();
  initial.src = scene.image;
  await initial.decode();
  if (initial.naturalWidth !== 160 || initial.naturalHeight !== 144)
    throw Error('Missing recorded LCD.');
  const specimen = document.createElement('canvas');
  specimen.width = 160;
  specimen.height = 144;
  const ctx = specimen.getContext('2d', { alpha: false, willReadFrequently: true });
  ctx.drawImage(initial, 0, 0);
  const wanted = ctx.getImageData(0, 0, 160, 144).data;
  const names = {
    a: 'A',
    b: 'B',
    select: 'select',
    start: 'start',
    up: 'up',
    down: 'down',
    left: 'left',
    right: 'right',
  };
  const pad = scene.pad;
  let at = 0,
    cursor = 0;
  const pending = [];
  bar.max = scene.stop;
  // Advance a copy from its real cartridge journal. Yield between batches
  // so Close visit remains available on the longer routes.
  while (at < scene.stop) {
    const until = performance.now() + 26;
    do {
      while (pending.length && pending[0][0] === at) {
        const [, key] = pending.shift();
        held.delete(key);
      }
      while (cursor < pad.length && pad[cursor][0] === at) {
        const [, name] = pad[cursor++],
          key = names[name];
        held.set(key, key);
        pending.push([at + 4, key]);
      }
      step(true);
      at++;
    } while (at < scene.stop && (at % 16 !== 0 || performance.now() < until));
    bar.value = at;
    text.textContent = 'Replaying inputs · ' + Math.floor((100 * at) / scene.stop) + '%';
    if (at < scene.stop) await new Promise((r) => setTimeout(r, 0));
  }
  if (cursor !== pad.length || pending.some((p) => p[0] > at))
    throw Error('The last recorded press is still active.');
  const actual = screen.getImageData(0, 0, 160, 144).data;
  for (let i = 0; i < wanted.length; i++) {
    if (i % 4 !== 3 && wanted[i] >> 3 !== actual[i] >> 3)
      throw Error('The live screen differs from the record. Try the starting save instead.');
  }
  release();
  bar.hidden = true;
  text.textContent = 'Screen matched · Game paused';
  info.dataset.state = 'ready';
  const handover = $('handover');
  handover.hidden = false;
  handover.onclick = () => {
    if (info.dataset.state !== 'ready') return;
    info.dataset.state = 'playing';
    info.hidden = true;
    nav.inert = header.inert = false;
    nav.style.visibility = '';
    preparing = false;
    blurred = false;
    release();
    canvas.focus({ preventScroll: true });
    requestAnimationFrame(frame);
  };
  handover.focus({ preventScroll: true });
}
if (visit.scene) {
  try {
    await approach(visit.scene);
  } catch (err) {
    const info = $('approach');
    info.dataset.state = 'error';
    info.hidden = false;
    $('journeyProgress').hidden = true;
    $('handover').hidden = true;
    $('journeyProgressLabel').textContent = err.message;
  }
} else requestAnimationFrame(frame);
