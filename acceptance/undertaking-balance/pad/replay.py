"""Replay the signed 51A7 controller tape. No build tree or user save needed."""
import argparse
import csv
import hashlib
import io
import json
import re
import struct
from importlib.metadata import version
from pathlib import Path

from PIL import Image
from pyboy import PyBoy

HOME = Path(__file__).resolve().parent
ARCHIVE = HOME.parents[1] / 'undertaking-survey/release/ce9aaf07/undertaking.gbc'
ROM = 'ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68'
NOI = 'da65523bcd73671ad5874bad55fba108fb59657d3074d273285a4c5dd3f03fbf'
VISITS = {11: 277, 22: 722, 24: 601}
HELD = ('cinder', 'salt', 'ichor', 'glass', 'tonic', 'coil', 'seal')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def observe(game, symbols):
    """Post-play readings only. Offsets belong to the packed R8 headers at f70fa07."""
    mem = game.memory
    s, h, r = (symbols[k] for k in ('_mine_sim', '_house', '_realm'))
    realm = bytes(mem[2, r:r+1008])
    sim = bytes(mem[s:s+36])
    # SimState is live in fixed WRAM. The House follows the active display bank.
    field = struct.unpack_from('<9H', sim)
    out = dict(zip(('till', 'dug', 'sold', 'gross', 'fuel', 'wages', 'orders',
                    'tick', 'pit_seed'), field))
    out.update(crew=sim[29], machines=sim[25], arrears=sim[18],
               note_due=mem[h+6], note_paid=mem[h+22] + 256*mem[h+23])
    if not realm[149]:  # before fitting the new lift
        return out
    seed, turn, cash, receipts, paid, ore, made, loans = struct.unpack_from('<8H', realm)
    assert seed == 0x51a7 and receipts == cash + paid
    out.update(shift=turn, cash=cash, receipts=receipts, expenses=paid, ore_sold=ore,
               made=made, borrowed=loans, active=realm[26], where=realm[27],
               resolve=realm[52], clock=realm[53], ending=realm[54], elected=realm[55],
               leverage=realm[62], research=realm[46], support=list(realm[118:122]),
               titles=sum(realm[157+71*i+56] for i in range(9)),
               blocks=sum(n.bit_count() for n in realm[948:966]))
    out.update(zip(HELD, realm[87:94]))
    for i, name in enumerate(('bells', 'abbey')):
        site = 157 + 71*i
        if not realm[site+56]:
            continue
        reported, till, stock = struct.unpack_from('<3H', realm, site)
        earned, spent, _, _, waiting, bag = struct.unpack_from('<6H', realm, site+44)
        out[name] = dict(signed=reported, till=till, reserve=stock, earned=earned,
                         spent=spent, pending=waiting+bag, fault=realm[site+12])
    return out


def play(rom, strict):
    code = rom.read_bytes()
    labels = rom.with_suffix('.noi').read_bytes()
    symbols = {name: int(n, 16) for name, n in
               re.findall(r'^DEF (\S+) 0x([A-Fa-f0-9]+)$', labels.decode(), re.M)}
    if strict:
        assert sha(code) == ROM and sha(labels) == NOI
    assert len(code) == 1048576 and code[0x143] == 0xc0 and code[0x147:0x14a] == bytes([27,5,2])
    tape = (HOME / 'pad.tsv').read_bytes()
    game = PyBoy(io.BytesIO(code), window='null', sound_emulated=False)
    game.set_emulation_speed(0)
    captures, visits, mismatches = {}, {}, []
    presses = chords = 0
    try:
        for line in csv.DictReader(io.StringIO(tape.decode()), delimiter='\t'):
            gap = int(line['frame']) - game.frame_count
            assert gap >= 0
            if gap:
                game.tick(gap, True, False)
            event = line['event']
            if not event.startswith('@'):
                for button in event.split('+'):
                    game.button(button, delay=4)
                presses += 1
                chords += '+' in event
                continue
            name = event[1:]
            assert name not in captures
            original = HOME / 'lcd' / (name + '.png')
            shot = game.screen.image.convert('RGB')
            with Image.open(original) as first:
                if shot.tobytes() != first.convert('RGB').tobytes():
                    mismatches.append(name)
            state = {} if name in ('title','deed','tutorial') else observe(game, symbols)
            captures[name] = dict(frame=game.frame_count, pad=presses,
                                  rgb_sha256=sha(shot.tobytes()), **state)
            if name.startswith('journal-'):
                turn = int(name.split('-')[1])
                assert state['shift'] == turn and VISITS[turn] == state['cash']
                # PyBoy 2.9 range-checks the exclusive end against the last
                # address in the bank. Read that final byte separately.
                data = bytes(game.memory[0, 0xa000:0xbfff]) + bytes([game.memory[0, 0xbfff]])
                assert data == (HOME / 'visits' / f'shift-{turn}.sav').read_bytes()
                visits[name] = sha(data)
        frames = game.frame_count
    finally:
        save = io.BytesIO()
        game.stop(save=True, ram_file=save)
    assert len(visits) == 3 and sha(save.getvalue()) == visits['journal-24']
    if strict:
        assert not mismatches, mismatches
    return dict(rom=sha(code), symbols=sha(labels), pyboy=version('pyboy'),
                tape_sha256=sha(tape), presses=presses, chords=chords, hold=4,
                frames=frames, visits=visits, lcd_differences=mismatches, checkpoints=captures)


def check(trace):
    marks = trace['checkpoints']
    for name, shift, cash in [
        ('pit-books',5,0), ('draw-confirm',5,99), ('lease-note',6,91),
        ('red-abbey',6,38), ('wealth',11,277), ('town',12,277),
        ('glass-owned',12,245), ('first-ward',17,340), ('four-wards',17,216),
        ('three-notes',17,138), ('no-votes',22,323), ('no-seal',22,323),
        ('post-sale',22,722), ('wares',24,626), ('elected',24,601), ('score',27,618)
    ]:
        row = marks[name]
        assert (row['shift'], row['cash']) == (shift,cash), (name,row)
    assert marks['ledger']['tick'] == 32 and marks['ledger']['till'] == 42
    assert [marks['first-truck'][k] for k in ('sold','gross','note_paid','till')] == [6,30,7,55]
    assert marks['first-ward']['blocks'] == 5
    assert marks['exchange']['ichor'] == 21 and marks['post-sale']['ichor'] == 0
    assert marks['post-sale']['cash'] - marks['exchange']['cash'] == 21*19
    assert marks['elected']['elected'] == 1 and marks['elected']['clock'] == 28
    final = marks['score']
    assert [final[k] for k in ('ending','titles','blocks','ore_sold','made','receipts','resolve')] == [
        1,6,10,160,0,1205,4]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compare', type=Path, help='Optional second ROM with the R8 layout and a matching .noi')
    parser.add_argument('--out', type=Path, help='Write regenerated observations here')
    args = parser.parse_args()
    assert __debug__ and version('pyboy') == '2.9.0'
    result = play(args.compare or ARCHIVE, not args.compare)
    check(result)
    if args.out:
        args.out.write_text(json.dumps(result, indent=2)+'\n')
    if args.compare or not args.out:
        reference = json.loads((HOME / 'ledger.json').read_text())
        if not args.compare:
            assert result == reference
        for name, row in reference['checkpoints'].items():
            other = result['checkpoints'][name]
            assert all(row[k] == other[k] for k in row if k != 'rgb_sha256'), (name,row,other)
    print('PASS', result['rom'][:8], result['presses'], 'gestures,', len(result['checkpoints']),
          'readings, 3 signed journals, Warden on shift 27. LCD changes', result['lcd_differences'])


if __name__ == '__main__':
    main()
