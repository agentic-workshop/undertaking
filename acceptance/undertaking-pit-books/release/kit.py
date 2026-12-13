"""Check the preserved playtest with Python alone or assemble it in an empty folder."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BOOK = HERE.parents[1] / "undertaking-balance/book"
ROM = "6de07564ae20804f8bd833fcb6365c115cd89cf8a468b8da2c53501bc9b44c74"
EDITION = ROM[:8]
PRODUCTS = ("undertaking.gbc", "undertaking.noi", "Undertaking.html")
ZIP_NAME = f"Undertaking-Pit-Books-{EDITION}.zip"
LINK = b"../../undertaking-pit-books/release/visit/Saved-shifts.html"


def load(path):
    return json.loads(path.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sums(files):
    return "".join(f"{digest(files[name])}  {name}\n" for name in sorted(files)).encode()


def check_cartridge(data):
    require(len(data) == 1048576 and digest(data) == ROM, "Unexpected cartridge")
    require(data[0x134:0x143].rstrip(b"\0") == b"UNDERTAKING", "Wrong title")
    require(data[0x143] == 0xc0 and data[0x147:0x14a] == bytes((0x1b,5,2)),
            "Expected CGB-only, MBC5 + RAM + battery, 1 MiB, 8 KiB")
    require((sum(data[0x134:0x14e])+25) % 256 == 0, "Bad header checksum")
    total = (sum(data[:0x14e])+sum(data[0x150:])) % 65536
    require(total == int.from_bytes(data[0x14e:0x150], "big"), "Bad global checksum")


def members(folder):
    checked = load(HERE/"checks/clean-rebuild.json")
    qualification = load(HERE/"checks/qualification.json")
    offline = load(HERE/"checks/offline.json")
    candidates = {name:(folder/name).read_bytes() for name in PRODUCTS}
    for name, data in candidates.items():
        proof = checked["products"][name]
        record = dict(sha256=digest(data), bytes=len(data))
        require(proof["clean"] == proof["candidate"] == record, f"Rebuild mismatch for {name}")
    cart = candidates["undertaking.gbc"]
    check_cartridge(cart)
    symbols = digest(candidates["undertaking.noi"])
    stock = candidates["Undertaking.html"]
    require(qualification["rom_sha256"] == offline["rom_sha256"] == ROM and
            qualification["symbols_sha256"] == symbols and offline["html_sha256"] == digest(stock),
            "Qualification and player disagree")
    player = (HERE/"visit/Saved-shifts.html").read_bytes()
    browser = load(HERE/"visit/browser.json")
    native = load(HERE/"visit/native.json")
    require(digest(player) == browser["player_sha256"] and digest(stock) == browser["stock_sha256"],
            "Unverified visit player")
    require(browser["rom_sha256"] == native["rom_sha256"] == ROM and
            browser["symbols_sha256"] == native["symbols_sha256"] == symbols, "Wrong visit build")
    require(browser["stock_storage_unchanged"] and browser["picker_wrap"] and
            not any(browser[k] for k in ("external_requests","page_errors","console_errors")),
            "Check browser proof and save isolation")
    for html in (stock,player):
        require(html.count(b"const rom=decode('") == 1 and
                html.count(b"const rom=decode('"+b64encode(cart)+b"')") == 1, "Embedded ROM differs")
    book = (BOOK/"Accounts.html").read_bytes()
    qa = load(BOOK/"browser.json")
    require(digest(book)==qa["sha256"] and qa["offline_player_link"]=="pass" and
            not qa["errors"] and not qa["external_requests"] and book.count(LINK)==1,
            "Wrong account book or player link")
    contents = {
        "START-HERE.txt":(HERE/"START-HERE.txt").read_bytes(),
        "Accounts.html":book.replace(LINK,b"Saved-shifts.html"),
        "Saved-shifts.html":player,
        "Undertaking.html":stock,
        "undertaking.gbc":cart,
    }
    scenes = load(HERE/"visit/scenes.json")
    names = [s["slug"] for s in scenes]
    require(len(names)==len(set(names))==7 and
            set(names)==set(browser["visits"])==set(native["visits"]), "Expected seven different visits")
    count=0
    for scene in scenes:
        slug=scene["slug"]
        game = native["visits"][slug]
        test = browser["visits"][slug]
        save = (ROOT/scene["save"]).read_bytes()
        require(len(save)==8192 and digest(save)==game["source_sha256"]==test["source_sha256"]
                ==scene["save_sha256"] and player.count(b64encode(save))==1, f"Wrong journal for {slug}")
        require(set(game["captures"])==set(test["lcd"]) and
                all(screen["offset"]==0 for screen in test["lcd"].values()) and
                browser["local_touch_cold_resumes"][slug]==test["lcd"]["restored"]["rgb555_sha256"],
                f"LCD mismatch for {slug}")
        count += len(test["lcd"])
        contents[f"Journals/{scene['turn']:03d}-{slug}.sav"]=save
    require(count==46, "Missing LCD comparison")
    require(browser["visits"]["nine-bells"]["resigned_sha256"]==
            native["visits"]["nine-bells"]["signed_sha256"], "Changed resave")
    contents["SHA256SUMS"]=sums(contents)
    return contents


def assemble(build, output):
    contents=members(build)
    output.mkdir(parents=True, exist_ok=True)
    require(not any(output.iterdir()), "Use an empty output directory")
    for name in PRODUCTS:
        (output/name).write_bytes((build/name).read_bytes())
    with ZipFile(output/ZIP_NAME,"x") as archive:
        for name, data in sorted(contents.items()):
            member=ZipInfo(name,(2026,12,13,0,0,0))
            member.create_system=3
            member.external_attr=0o100644 << 16
            archive.writestr(member,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    (output/"SHA256SUMS").write_bytes(sums({n:(output/n).read_bytes() for n in (*PRODUCTS,ZIP_NAME)}))


def verify(output):
    contents=members(output)
    with ZipFile(output/ZIP_NAME) as archive:
        require(sorted(archive.namelist())==sorted(contents), "Unexpected ZIP member list")
        for name,data in contents.items():
            require(archive.read(name)==data, f"Changed ZIP member {name}")
    require((output/"SHA256SUMS").read_bytes()==sums({n:(output/n).read_bytes() for n in (*PRODUCTS,ZIP_NAME)}),
            "Kit checksums differ")
    print(f"PASS {EDITION} header, ROM, symbols, both players, 7 journals, 46 LCDs, book and ZIP")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--assemble", type=Path, help="Create the kit in a new or empty folder")
    parser.add_argument("--build", type=Path, default=ROOT/"mine/build/campaign")
    args=parser.parse_args()
    if args.assemble:
        assemble(args.build,args.assemble)
    verify(args.assemble or HERE/EDITION)
