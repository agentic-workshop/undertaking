"""Audit the exact Field Codex cartridge, symbols, data tables and compiled scratch layout."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]


def load(path):
    return json.loads(path.read_text())


def audit(mine):
    sys.path.insert(0, str(mine/"campaign"))
    from playtest import inspect, SYMBOLS, SIZE, ROM, BUILD
    limits = inspect()
    bank = limits["bank_bytes"]
    trail = load(BUILD/"trail.json")
    book = load(BUILD/"codex.json")
    directory = load(BUILD/"compiler.json")
    assert directory["manifest_sha256"] == sha256((BUILD/"codex.json").read_bytes()).hexdigest()
    scratch = trail["sizeof_trail"]+2
    # Reach packs the House copy inside sizeof(Realm) and moves the
    # reader above the live House and guide switch, below the stack.
    areas = [("_realm",SIZE["Realm"],"_album"), ("_album",SIZE["Album"],"_house_video"),
             ("_house",SIZE["House"],"_guide_open"), ("_guide_open",1,"_reading"),
             ("_reading",scratch,None)]
    wram = {}
    for key,size,end in areas:
        address = SYMBOLS[key]
        limit = SYMBOLS[end] if end else int(limits["stack_floor"],16)
        assert address+size <= limit, key
        wram[key] = dict(start=hex(address),bytes=size,free_before_next=limit-address-size)
    assert scratch <= 64 and SYMBOLS["_reading"] == 0xdc40
    assert SYMBOLS["_house_video"] == 0xda40
    assert trail["catalogue"]["leaves"] == directory["leaves"]
    assert trail["catalogue"]["reached"] == directory["records"]
    assert trail["catalogue"]["links"] == sum(len(p["targets"]) for r in book["records"] for p in r["pages"])

    asm = (BUILD/"reader.asm").read_text()
    for symbol,section in [("_sample_back","_HOME"),("_back_latch","_DATA")]:
        before,marker,_=asm.partition(symbol+":")
        assert marker and re.findall(r"\.area\s+(\w+)",before)[-1] == section
    dispatch = {"_read_leaf":19,"_codex_visit":19,"_codex_journal":19,
                "_codex_curtain":20,"_page_render":20,"_codex_trail_key":21,
                "_codex_engrave":41,"_codex_plates":60,"_codex_list":60}
    for label,k in dispatch.items():
        assert SYMBOLS[label] >> 16 == k
    data = ROM.read_bytes()
    locations = []
    # Locate the original page streams inside the linked extent of each
    # bank, excluding padding beyond the last linked byte.
    for s in book["banks"]:
        k = s["bank"]
        assert SYMBOLS["_codex_bank_"+str(k)] >> 16 == k
        source = (BUILD/f"codex_bank{k}.c").read_text()
        body = source.split("stream[]={",1)[1].split("};",1)[0]
        stream = bytes(int(x) for x in re.findall(r"\d+",body))
        assert len(stream)==s["text_and_metadata"] and sha256(stream).hexdigest()==s["stream_sha256"]
        image=data[k*16384:k*16384+bank[k]]
        offset=image.index(stream)
        assert offset==image.rindex(stream)
        label = dict(bank=k, start=hex(0x4000+offset), end_inclusive=hex(0x3fff+offset+len(stream)),
                     page_count=s["pages"], table_and_text=s["lookup"]+len(stream), free=16384-bank[k])
        locations.append(label)
    assert sum(b["page_count"] for b in locations)==book["leaves"]+book["variants"]
    assert all(c<=16384 for c in bank) and limits["fixed_wram_free"]>=0
    return dict(rom_sha256=limits["rom_sha256"],symbols_sha256=limits["symbols_sha256"],
                volatile_sha256=limits["volatile_sha256"],rom_bytes=len(data),limit=4*1024*1024,
                used=sum(bank),fixed_rom_free=16384-bank[0],fixed_wram_free=limits["fixed_wram_free"],
                stack_floor=limits["stack_floor"],wram=wram,bank_bytes=bank,dispatch=dispatch,
                vblank_handler="_HOME",latch="_DATA",stream_locations=locations,
                banked_calls=limits["cross_bank_call_sites"],checked_objects=limits["objects_checked"])


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--mine", type=Path, default=ROOT/"mine")
    print(json.dumps(audit(parser.parse_args().mine.resolve()),indent=2))
