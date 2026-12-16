#!/usr/bin/env python3
"""Copy recorded controller evidence from one completed candidate directory."""
import argparse
import json
import shutil
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('candidate', type=Path, help='candidate directory containing link.json and route folders')
a = p.parse_args()
src = a.candidate.resolve()
base = Path(__file__).resolve().parent
accounts = base.parent / 'accounts'
link = json.loads((src / 'link.json').read_text())
hash_ = link['rom_sha256']
if link['verdict'] != 'pass':
    raise SystemExit('Link verdict is not pass')
# Check all native observations before copying anything, to prevent a mixed set.
for family in ('accounts', 'decisions', 'refusals', 'favour', 'footer', 'field', 'sound'):
    for f in (src / family).rglob('*.json'):
        obj = json.loads(f.read_text())
        if isinstance(obj, dict) and 'rom_sha256' in obj and obj['rom_sha256'] != hash_:
            raise SystemExit(f'Cartridge hash mismatch in {f}')

pairs = []
def add(s, d):
    if not s.is_file():
        raise SystemExit(f'Missing evidence {s}')
    pairs.append((s, d))
# Existing captures have unique names within their respective route families.
for dest, family in [(accounts / 'lcd', 'accounts'), (base / 'decisions/lcd', 'decisions')]:
    for d in sorted(dest.glob('*.png')):
        matches = list((src / family).glob(f'*/{d.name}'))
        if len(matches) != 1:
            raise SystemExit(f'Expected one source for {d}, got {len(matches)}')
        add(matches[0], d)
for family in ('field', 'footer'):
    for d in sorted((base / family / 'lcd').glob('*/*.png')):
        add(src / family / d.parent.name / d.name, d)
for dest, source in {
    'union-quote.png': 'widow-57/verdict-quote.png',
    'union-receipt.png': 'widow-57/verdict-receipt.png',
    'council-guard.png': 'union-guard/live-guard.png',
    'council-open-and-raid.png': 'open-guard/live-votes.png',
    'crown-stock.png': 'gift/crown-stock.png',
    'last-glass.png': 'gift/last-glass.png',
    'warden-stock.png': 'gift/warden-stock.png',
    'white-stair-quote.png': 'express/express-offer.png',
}.items():
    add(src / 'favour' / source, base / 'favour' / dest)
for family, file, target in [('accounts','observed.json',accounts/'observed.json'),
    ('decisions','verify.json',base/'decisions/native.json'),
    ('footer','native.json',base/'footer/native.json'),
    ('field','observed.json',base/'field/observed.json'),
    ('sound','observed.json',base/'sound/observed.json')]:
    add(src / family / file, target)
for family, routes in {
    'favour': ('widow-57', 'widow-63', 'widow-65', 'widow-73', 'local', 'express', 'last-express', 'gift', 'union-guard', 'open-guard'),
    'refusals': ('mill', 'audience'),
}.items():
    for route in routes:
        obs = src / family / route / 'observed.json'
        add(obs, base / family / 'evidence' / route / 'observed.json')
        if family == 'refusals':
            for png in sorted(obs.parent.glob('*.png')):
                if png.name not in ('restored.png', 'ticket.png'):
                    add(png, base / family / 'evidence' / obs.parent.name / png.name)
if not list((src/'refusals').glob('*/observed.json')) or not list((src/'favour').glob('*/observed.json')):
    raise SystemExit('Missing refusal or favour observations')
for s, d in pairs:
    d.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(s, d)
(base / 'candidate-link.json').write_text(json.dumps(link, indent=2) + '\n')
print(f'Copied {len(pairs)} files for {hash_}')
