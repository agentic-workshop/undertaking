#!/usr/bin/env python3
"""Restore one lossless RGB frame per scanout, at exactly 4,194,304 / 70,224 Hz.

Run python -B lossless.py /tmp/undertaking-reel after receipt.py. Requires
FFmpeg with libx264rgb and ffprobe. The GIF time base is ignored throughout.
"""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from PIL import Image


def render(folder):
    data = json.loads((folder / 'frames.json').read_text())
    sale = data['clips']['sale']
    rows = sale['frames']
    out = folder / 'payday.mp4'
    ff = ['ffmpeg', '-v', 'error', '-threads', '2']
    expected = []
    scale = Image.Resampling.NEAREST
    with Image.open(folder / sale['file']) as gif, subprocess.Popen(ff + [
            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '160x144', '-framerate', '262144/4389',
            '-i', 'pipe:0', '-vf', 'scale=800:720:flags=neighbor', '-c:v', 'libx264rgb',
            '-threads', '2', '-preset', 'ultrafast', '-crf', '0', '-movflags', '+faststart',
            '-y', str(out)], stdin=subprocess.PIPE) as encoder:
        for i, entry in enumerate(rows):
            gif.seek(i)
            native = gif.convert('RGBA').resize((160, 144), scale)
            if sha256(native.tobytes()).hexdigest() != entry['rgba_sha256']:
                raise ValueError(f"Unexpected source pixels at frame {entry['frame']}")
            rgb = native.convert('RGB')
            checksum = sha256(rgb.resize((800, 720), scale).tobytes()).hexdigest()
            end = rows[i + 1]['frame'] if i + 1 < len(rows) else sale['end'] + 1
            count = end - entry['frame']
            expected.extend([checksum] * count)
            encoder.stdin.write(rgb.tobytes() * count)
        encoder.stdin.close()
        if encoder.wait():
            raise ValueError('Encoding failed')

    stream, = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(out)]))['streams']
    if (stream['avg_frame_rate'] != '262144/4389' or int(stream['nb_frames']) != len(expected)
            or stream['width'] != 800 or stream['height'] != 720):
        raise ValueError('Unexpected cadence or frame count')
    decoded = subprocess.check_output(ff + ['-i', str(out), '-pix_fmt', 'rgb24',
                                      '-f', 'framehash', '-hash', 'SHA256', 'pipe:1'], text=True)
    hashes = [line.split(',')[-1].strip() for line in decoded.splitlines() if not line.startswith('#')]
    if hashes != expected:
        raise ValueError('Decoded pixels differ from the native scanouts')
    print(out.name, len(hashes), stream['avg_frame_rate'], sha256(out.read_bytes()).hexdigest())


if __name__ == '__main__':
    render(Path(sys.argv[1]))
