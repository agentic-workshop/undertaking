#!/usr/bin/env python3
"""Assemble or independently verify the portable trial. No compiler needed to verify."""
from argparse import ArgumentParser
from base64 import b64decode
from binascii import crc_hqx
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import json
import re

HERE = Path(__file__).resolve().parent
TRIALS = HERE.parent
BUILD = TRIALS.parents[1]/"mine/build/campaign-trial"
IDENTITY = "4367a4aabe71d3d2dd140d6906c7fe9ee9501e10511c1135f1cc4172f8384924"
NAME = "Undertaking-Trials-"+IDENTITY[:8]
ZIP_NAME = NAME+".zip"
ROM = NAME+".gbc"
SYMBOLS = NAME+".noi"
FILES = {"Undertaking.html":"Undertaking.html", ROM:"undertaking.gbc", SYMBOLS:"undertaking.noi"}
GUIDES = ("Accounts.html","Saved-shifts.html","START-HERE.txt")


def read(path):
    return json.loads(path.read_text())


def sha(data):
    return sha256(data).hexdigest()


def checksums(files):
    return "".join(f"{sha(files[k])}  {k}\n" for k in sorted(files)).encode()


def battery(data,meta):
    assert len(data)==8192 and sha(data)==meta["source_sha256"]
    visit=meta["captures"]["restored"]
    latest=None
    for slot in (data[:4096],data[4096:]):
        h=slot[-16:]
        if h[:2]!=b"UT":
            continue
        assert h[2] in (5,6) and h[3]^h[4]==255 and h[9]==0x7c and 0<h[12]<8
        length=int.from_bytes(h[10:12],"little")
        prefix=1013 if h[2]==6 else 1008
        assert prefix<length<=prefix+2985
        crc=crc_hqx(h[7:13],crc_hqx(slot[:length],0xffff)^h[3]^h[2])
        assert crc==int.from_bytes(h[5:7],"little")
        if h[2]==5:
            # First v6 writes in the two D12 visits retained their genuine
            # incoming shift 11 in the other slot, including its v5 CRC.
            source=TRIALS.parent/"undertaking-balance/pad/visits/shift-11.sav"
            assert slot==source.read_bytes()[:4096]
        if latest is None or 0<(h[3]-latest[-13])%256<128:
            latest=slot
    assert latest and latest[-14]==6
    assert int.from_bytes(latest[-9:-7],"little")==visit["turn"]
    assert int.from_bytes(latest[:2],"little")==int(visit["seed"],16)
    assert int.from_bytes(latest[4:6],"little")==visit["cash"]
    assert latest[1008]==meta["rules"]


def payload(products):
    cart=products[ROM]
    assert sha(cart)==IDENTITY and len(cart)==1048576
    assert cart[0x143]==0xc0 and cart[0x147:0x14a]==bytes([0x1b,5,2])
    assert cart[0x14d]==(-sum(cart[0x134:0x14d])-25)%256
    assert int.from_bytes(cart[0x14e:0x150],"big")== (sum(cart)-sum(cart[0x14e:0x150]))%65536
    for name in ("Undertaking.html","Saved-shifts.html"):
        encoded=re.findall(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)",products[name])
        assert len(encoded)==1 and b64decode(encoded[0],validate=True)==cart
    verified=read(TRIALS/"control/rebuild.json")["trial"]
    for file,source in FILES.items():
        assert sha(products[file])==verified[source]["sha256"],file
    native=read(HERE/"visits/native.json")
    browser=read(HERE/"visits/browser.json")
    accounts=read(HERE/"accounts/browser.json")
    assert native["rom"]==browser["rom"]==accounts["rom"]==IDENTITY
    assert sha(products["Accounts.html"])==accounts["sha256"]
    assert sha(products["Saved-shifts.html"])==browser["player"]
    assert accounts["player"]=="offline player opened" and browser["storage_unchanged"]
    assert sha(products[SYMBOLS])==native["symbols"]
    picker=products["Saved-shifts.html"].decode()
    specimen=json.JSONDecoder().raw_decode(picker.split("const specimen=",1)[1])[0]
    pointers={v["slug"]:v for decision in specimen["decisions"] for v in decision["visits"]}
    assert set(pointers)==set(native["visits"])==set(browser["visits"]) and len(pointers)==16
    files=dict(products)
    seen=set()
    for slug,run in native["visits"].items():
        data=(TRIALS/run["path"]).read_bytes()
        battery(data,run)
        assert data==b64decode(pointers[slug]["data"],validate=True)
        assert sha(data)==browser["visits"][slug]["initial"]
        if sha(data) in seen:
            assert slug in ("rescue-control","quay-control")
            continue
        seen.add(sha(data))
        frame=run["captures"]["restored"]
        files[f"Saves/{frame['seed']}-{frame['turn']:03d}-{slug}.sav"]=data
    assert len(seen)==14
    files["SHA256SUMS"]=checksums(files)
    return files


def archive(files):
    blob=BytesIO()
    with ZipFile(blob,"w",compression=ZIP_DEFLATED) as z:
        for name,data in sorted(files.items()):
            info=ZipInfo(name,date_time=(2026,12,14,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    return blob.getvalue()


def assemble(source,dest):
    products={file:(source/name).read_bytes() for file,name in FILES.items()}
    products.update({key:(HERE/key).read_bytes() for key in GUIDES})
    content=payload(products)
    products[ZIP_NAME]=archive(content)
    products["SHA256SUMS"]=checksums(products)
    dest.mkdir(parents=True,exist_ok=True)
    for name,data in products.items():
        (dest/name).write_bytes(data)


def verify(dest):
    products={key:(dest/key).read_bytes() for key in (*GUIDES,*FILES)}
    wanted=payload(products)
    products[ZIP_NAME]=(dest/ZIP_NAME).read_bytes()
    assert checksums(products)==(dest/"SHA256SUMS").read_bytes()
    with ZipFile(BytesIO(products[ZIP_NAME])) as z:
        assert z.testzip() is None and z.namelist()==sorted(wanted)
        for name,data in wanted.items():
            assert data==z.read(name),name
    print("PASS",IDENTITY[:8],"two embedded cartridges, eight pairs, 14 signed files,",len(wanted),"archive entries")


if __name__=="__main__":
    assert __debug__
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--assemble",type=Path,help="Assemble in a separate folder, or use the release directory")
    parser.add_argument("--build",type=Path,default=BUILD)
    args=parser.parse_args()
    if args.assemble:
        assemble(args.build,args.assemble)
    verify(args.assemble or HERE)
