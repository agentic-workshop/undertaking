#!/usr/bin/env python3
"""Trace the quay job and concurrent rail fares in the ONO-272 practice route."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from replay import CHECKPOINT, TradeReplay, coil_and_quay

class Trace(TradeReplay):
    def snapshot(self):
        return {key: self.r(key) for key in ('cash', 'receipts', 'expenses', 'turn')} | {
            # rail.c: STATIONS/2 + 1 is the FARES index.
            'rail_fares': self.r('rail_data', 11),
        }

    def pad(self, steps, name):
        if name == 'quay-signed':
            self.before_signing = self.snapshot()
        super().pad(steps, name)
        if name == 'quay-signed':
            self.after_signing = self.snapshot()

p = ArgumentParser(description=__doc__)
p.add_argument('--rom', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=True)
assert a.rom.with_suffix('.noi').is_file(), 'Adjacent ROM symbols are required'
g = Trace(a.out / 'screens', a.rom, CHECKPOINT.read_bytes())
try:
    coil_and_quay(g)
    before, after = g.before_signing, g.after_signing
    assert (before['cash'], before['rail_fares'], before['turn']) == (8, 1, 20), before
    assert (after['cash'], after['rail_fares'], after['turn']) == (18, 1, 21), after
    assert after['receipts'] - before['receipts'] == 10
    assert after['expenses'] == before['expenses']
    report = {'rom_sha256': sha256(a.rom.read_bytes()).hexdigest(),
              'checkpoint_sha256': sha256(CHECKPOINT.read_bytes()).hexdigest(),
              'before_signing': before, 'after_signing': after,
              'explanation': 'The $9 job and $1 rail fares are credited during the shift.'}
    (a.out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
finally:
    g.p.stop(save=False)
