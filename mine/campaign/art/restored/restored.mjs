// Full opening and candidate portraits. They share the House interface
// palette and give each 8 × 8 picture tile one of eight four-ink ramps.
import {plates} from './plates.mjs';

export function restored(name) {
  const plate = plates[name];
  if (!plate || !Object.hasOwn(plates, name)) throw Error('Unknown restored portrait: ' + name);
  const unpack = bytes => Array.from(Buffer.from(bytes, 'base64'));
  return {
    rows: 10,
    palette: plate.palette.slice(),
    tiles: unpack(plate.tiles),
    patches: plate.patches.map(row => row.slice()),
    map: unpack(plate.map),
    attributes: unpack(plate.attributes),
  };
}
