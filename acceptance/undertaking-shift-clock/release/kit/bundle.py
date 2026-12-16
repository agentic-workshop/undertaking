#!/usr/bin/env python3
"""Bind or verify the complete offline Undertaking Clock Edition kit."""

from argparse import ArgumentParser
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
RECORD = HERE.parent.parent
PREVIOUS = RECORD.with_name('undertaking-first-shift')
PREFIX = 'Undertaking-Clock-Edition-'
DATE = (2026, 12, 15, 0, 0, 0)
MODE = 0o100644 << 16
PLAYERS = {'Undertaking.html', 'PLAY.html', 'JOURNAL.html'}
CARTRIDGE = {'undertaking.gbc', 'undertaking.noi'}
PLAYER_FILES = PLAYERS | CARTRIDGE | {'REPLAY.json', 'binjgb-LICENSE.txt'}
BOOKS = {
    'first-shift': 'guide/Undertaking-Your-First-Shift.pdf',
    'gazetteer': 'guide/Undertaking-Playthrough-Atlas-Expanded.pdf',
}
SAVE_GROUPS = (
    ('checkpoints', 'lessons/checkpoints', 10),
    ('field-checks/checkpoints', 'examples/coal', 3),
    ('continuation/checkpoints', 'examples/house', 6),
    ('verdicts/checkpoints', 'examples/house', 1),
)
ROM_PAYLOAD = re.compile(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)")
VISIT_NAME = re.compile(r'journals/undertaking-[a-z0-9-]+\.sav')
HEX = re.compile(r'[0-9a-f]{64}')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(blob):
    return sha256(blob).hexdigest()


def checksum_text(hashes):
    return ''.join(f'{value}  {name}\n' for name, value in sorted(hashes.items())).encode('ascii')


def parse_checksums(raw):
    hashes = {}
    for line in raw.decode('ascii').splitlines():
        value, name = line.split('  ', 1)
        path = PurePosixPath(name)
        require(
            HEX.fullmatch(value) and not path.is_absolute()
            and '..' not in path.parts and path.as_posix() == name and name != '.'
            and '\\' not in name and name not in hashes,
            f'Invalid or repeated manifest entry {name}',
        )
        hashes[name] = value
    require(checksum_text(hashes) == raw, 'Manifest must be canonical')
    return hashes


def legacy_saves():
    sources = {}
    for source, dest, count in SAVE_GROUPS:
        saves = sorted((PREVIOUS / 'lessons' / source).glob('*.sav'))
        require(len(saves) == count, f'Expected {count} saves in {source}')
        for save in saves:
            name = f'{dest}/{save.name}'
            require(name not in sources, f'Repeated save {name}')
            sources[name] = save
    return sources


def identity(data):
    return {'rom_sha256': digest(data['undertaking.gbc']),
            'symbols_sha256': digest(data['undertaking.noi'])}


def check_identity(receipt, linked):
    for key, value in linked.items():
        require(receipt[key] == value, f'Wrong {key} in generation receipt')


def starter_files(rom):
    welcome = (HERE / 'welcome.html.in').read_text(encoding='utf-8')
    prior = (PREVIOUS / 'release/welcome.html.in').read_text(encoding='utf-8')
    portrait = re.search(r'data:image/webp;base64,[A-Za-z0-9+/=]+', prior)[0]
    dials = (RECORD / 'dial/sequence/earned-4x.png').read_bytes()
    image = 'data:image/png;base64,' + b64encode(dials).decode('ascii')
    for marker, value in (('@INEZ_ART@', portrait), ('@SHIFT_DIALS@', image), ('@ROM_SHORT@', rom[:8])):
        require(welcome.count(marker) == 1, f'Expected one {marker} in the template')
        welcome = welcome.replace(marker, value)
    notes = (HERE / 'START-HERE.txt.in').read_text(encoding='utf-8')
    return {
        'START-HERE.html': welcome.encode('utf-8'),
        'START-HERE.txt': notes.replace('@ROM_SHORT@', rom[:8]).replace('@ROM_SHA256@', rom).encode('utf-8'),
        'EXAMPLES.txt': (HERE / 'EXAMPLES.txt').read_bytes(),
    }


def check_members(files, expected_rom=None):
    linked = identity(files)
    rom = linked['rom_sha256']
    require(not expected_rom or rom == expected_rom, 'Cartridge differs from the expected build')
    require(len(files['undertaking.gbc']) == 2 * 1024 * 1024, 'Unexpected cartridge size')

    visits = {name for name in files if VISIT_NAME.fullmatch(name)}
    required = PLAYER_FILES | set(BOOKS.values()) | set(legacy_saves()) | {
        'START-HERE.html', 'START-HERE.txt', 'EXAMPLES.txt', 'LESSONS.html',
    }
    require(len(visits) == 16 and set(files) == required | visits, 'Missing or unexpected file')
    for name in files:
        if name.endswith('.sav'):
            require(len(files[name]) == 8192, f'Wrong battery save size in {name}')
    for name in BOOKS.values():
        require(files[name].startswith(b'%PDF-') and files[name].rstrip().endswith(b'%%EOF'),
                f'Incomplete PDF {name}')

    for name in PLAYERS | {'LESSONS.html'}:
        page = files[name]
        stamp = f'<meta name="rom-sha256" content="{rom}">'.encode('ascii')
        require(stamp in page, f'Wrong ROM stamp in {name}')
        payloads = ROM_PAYLOAD.findall(page)
        require(len(payloads) == 1 and b64decode(payloads[0], validate=True) == files['undertaking.gbc'],
                f'Embedded ROM differs in {name}')

    replay = json.loads(files['REPLAY.json'])
    check_identity(replay, linked)
    require(replay['native_routes'] == 100 and replay['portable_saves'] == 16,
            'REPLAY.json describes an incomplete journey library')
    require(replay['standalone_player_sha256'] == digest(files['Undertaking.html']),
            'Standalone player differs from the replay receipt')
    require(f'\n{rom}\n'.encode('ascii') in files['START-HERE.txt'], 'Starter notes list the wrong ROM')
    return linked


def collect(candidate, book, expected_rom):
    player = candidate / 'player'
    player_hashes = parse_checksums((player / 'SHA256SUMS').read_bytes())
    visits = {name for name in player_hashes if VISIT_NAME.fullmatch(name)}
    require(set(player_hashes) == PLAYER_FILES | visits | {'START-HERE.txt'}, 'Unexpected player inputs')
    files = {name: (player / name).read_bytes() for name in PLAYER_FILES | visits}
    for name, data in files.items():
        require(digest(data) == player_hashes[name], f'Player input hash mismatch for {name}')
    for name in CARTRIDGE:
        require((candidate / name).read_bytes() == files[name], f'Player and candidate differ for {name}')

    linked = identity(files)
    routes = json.loads((candidate / 'records/manifest.json').read_text(encoding='utf-8'))
    require(routes['rom_sha256'] == linked['rom_sha256'], 'Visit records describe another cartridge')
    recorded = set()
    for visit in routes['visits']:
        slug = visit['id']
        name = f'journals/undertaking-{slug}.sav'
        require(name in visits and name not in recorded, f'Unexpected visit {slug}')
        require(visit['save'] == f'{slug}/book.sav', f'Unexpected save source for {slug}')
        require((candidate / 'records' / visit['save']).read_bytes() == files[name],
                f'Portable visit differs from its recorded start for {slug}')
        recorded.add(name)
    require(recorded == visits, 'Missing visit records')

    files.update({name: path.read_bytes() for name, path in legacy_saves().items()})
    files['LESSONS.html'] = (candidate / 'LESSONS.html').read_bytes()
    lessons = json.loads((candidate / 'LESSONS.json').read_text(encoding='utf-8'))
    check_identity(lessons, linked)
    require(lessons['html_sha256'] == digest(files['LESSONS.html']), 'Lesson page differs from its receipt')
    replay = json.loads(files['REPLAY.json'])
    require(lessons['linked_player_sha256'] == replay['linked_player_sha256'],
            'Lessons and journey library use different linked players')
    require(set(lessons['lessons']) == {
        Path(name).stem for name in files if name.startswith('lessons/checkpoints/')
    }, 'The lesson list differs from the portable lesson files')
    for slug, lesson in lessons['lessons'].items():
        name = f'lessons/checkpoints/{slug}.sav'
        require(lesson['journal_sha256'] == digest(files[name]), f'Portable lesson differs for {slug}')

    files.update({name: (book / f'{stem}.pdf').read_bytes() for stem, name in BOOKS.items()})
    files.update(starter_files(linked['rom_sha256']))
    check_members(files, expected_rom)
    return files


def verify(archive, expected_rom=None, *, check_filename=True):
    with ZipFile(archive) as reader:
        entries = reader.infolist()
        names = [entry.filename for entry in entries]
        require(len(names) == len(set(names)) and len(names) == 50, 'Missing or duplicate entries')
        root = names[0].split('/')[0]
        manifest = reader.read(root + '/SHA256SUMS')
        hashes = parse_checksums(manifest)
        expected_paths = [f'{root}/{name}' for name in sorted(hashes.keys() | {'SHA256SUMS'})]
        require(names == expected_paths, 'Unexpected path or entry order')
        for entry in entries:
            require(entry.create_system == 3 and entry.external_attr == MODE
                    and entry.date_time == DATE and entry.compress_type == ZIP_DEFLATED,
                    f'Unexpected metadata for {entry.filename}')
        files = {name: reader.read(f'{root}/{name}') for name in hashes}
        for name, data in files.items():
            require(digest(data) == hashes[name], f'Content hash mismatch for {name}')
    linked = check_members(files, expected_rom)
    require(root == PREFIX + linked['rom_sha256'][:8], 'Archive folder names the wrong edition')
    filename = root + '.zip'
    require(not check_filename or archive.name == filename, f'Expected ZIP filename {filename}')
    return {
        'archive': filename, 'sha256': digest(archive.read_bytes()), 'bytes': archive.stat().st_size,
        'inventory_sha256': digest(manifest), 'files_including_manifest': len(names),
        **linked, 'files': hashes,
    }


def build(candidate, book, out, expected_rom):
    files = collect(candidate, book, expected_rom)
    root = PREFIX + digest(files['undertaking.gbc'])[:8]
    files['SHA256SUMS'] = checksum_text({name: digest(data) for name, data in files.items()})
    out.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=out, prefix='.kit-', suffix='.zip', delete=False) as tmp:
        stage = Path(tmp.name)
    try:
        with ZipFile(stage, 'w') as writer:
            for name, data in sorted(files.items()):
                entry = ZipInfo(f'{root}/{name}', DATE)
                entry.create_system = 3
                entry.external_attr = MODE
                writer.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        receipt = verify(stage, expected_rom, check_filename=False)
        stage.chmod(0o644)
        stage.replace(out / receipt['archive'])
        return receipt
    finally:
        stage.unlink(missing_ok=True)


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--candidate', type=Path, help='Candidate with player/, records/, LESSONS.html and LESSONS.json')
    mode.add_argument('--verify', type=Path, help='Check an existing Clock Edition ZIP')
    parser.add_argument('--book', type=Path, help='Folder with first-shift.pdf and gazetteer.pdf')
    parser.add_argument('--out', type=Path, help='Destination directory')
    parser.add_argument('--expected-rom', help='Expected SHA-256 digest of the linked cartridge')
    args = parser.parse_args()
    if args.expected_rom and not HEX.fullmatch(args.expected_rom):
        parser.error('--expected-rom must be a lowercase SHA-256 digest')
    if args.candidate and not all((args.book, args.out, args.expected_rom)):
        parser.error('--candidate needs --book, --out and --expected-rom')
    try:
        if args.verify:
            receipt = verify(args.verify, args.expected_rom)
        else:
            receipt = build(args.candidate, args.book, args.out, args.expected_rom)
    except (BadZipFile, OSError, ValueError, KeyError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
