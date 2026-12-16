#!/usr/bin/env python3
"""Build or verify the complete, offline First Shift player ZIP."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
RECORD = HERE.parent
ROM = '185fe5a6e5d8b46abebe6531c28ca1576f622571bb50dc704f366276cb71ca07'
SYMBOLS = '5477d2ebce23a54aae52ae29fd94e5543a017fb6f5b3641c3093e715f13733d0'
ROOT = 'Undertaking-First-Shift-' + ROM[:8]
BOOKS = {
    'first-shift': 'guide/Undertaking-Your-First-Shift.pdf',
    'gazetteer': 'guide/Undertaking-Playthrough-Atlas-Expanded.pdf',
}
SAVES = [
    ('checkpoints', 'lessons/checkpoints', 10),
    ('field-checks/checkpoints', 'examples/coal', 3),
    ('continuation/checkpoints', 'examples/house', 6),
    ('verdicts/checkpoints', 'examples/house', 1),
]


def check(ok, explanation):
    if not ok:
        raise ValueError(explanation)


def digest(blob):
    return sha256(blob).hexdigest()


def fingerprints():
    files = {'undertaking.gbc': ROM, 'undertaking.noi': SYMBOLS,
             'REPLAY.json': 'd25a00b7fb9e753b1d2e62b56be078579008168bd2d6da15e717ae1c19dab824',
             'binjgb-LICENSE.txt': '0c7d27d26e67e23c978028103e74fae3c3ba63987dceb488b3ac5f3cd318f3e7'}
    for line in (RECORD / 'playtest/offline/KIT-SHA256SUMS').read_text().splitlines():
        hexdigest, name = line.split('  ', 1)
        files[name] = hexdigest
    check(len(files) == 24, 'Expected four players, sixteen visits and the linked ROM inputs')
    for name, src in [('START-HERE.txt', 'START-HERE.txt'), ('EXAMPLES.txt', 'EXAMPLES.txt'),
                      ('START-HERE.html', 'welcome.html.in')]:
        files[name] = digest((HERE / src).read_bytes())
    for folder, dest, count in SAVES:
        saves = sorted((RECORD / 'lessons' / folder).glob('*.sav'))
        check(len(saves) == count, f'Expected {count} saves in {folder}')
        for save in saves:
            check(save.stat().st_size == 8192, f'Wrong journal length in {save.name}')
            files[dest + '/' + save.name] = digest(save.read_bytes())
    for stem, name in BOOKS.items():
        receipt = json.loads((RECORD / f'books/checks/{stem}-check.json').read_text())
        check(receipt.get('pages', 0) > 0 and not receipt.get('warnings'), f'Invalid receipt for {stem}')
        files[name] = receipt['sha256']
    check(len(files) == 49, 'Unexpected number of files or duplicate name')
    return files


def manifest(hashes):
    return ''.join(f'{value}  {name}\n' for name, value in sorted(hashes.items())).encode('ascii')


def verify(archive):
    checked = fingerprints()
    with ZipFile(archive) as reader:
        names = reader.namelist()
        check(len(names) == len(set(names)) == len(checked) + 1, 'Missing or duplicate entries')
        expected = {ROOT + '/' + name for name in [*checked, 'SHA256SUMS']}
        check(set(names) == expected, 'Archive contains an unexpected path or is incomplete')
        check(reader.read(ROOT + '/SHA256SUMS') == manifest(checked), 'Inventory differs')
        for name, value in checked.items():
            info = reader.getinfo(ROOT + '/' + name)
            check(info.external_attr >> 16 == 0o100644, 'Unexpected file mode')
            check(digest(reader.read(info)) == value, f'Content mismatch for {name}')
    return {'archive': ROOT + '.zip', 'sha256': digest(archive.read_bytes()),
            'bytes': archive.stat().st_size, 'inventory_sha256': digest(manifest(checked)),
            'files_including_manifest': len(checked) + 1, 'rom_sha256': ROM, 'files': checked}


def build(args):
    inputs = {name: args.kit / name for name in fingerprints()}
    inputs.update({'LESSONS.html': args.lessons, 'START-HERE.html': HERE / 'welcome.html.in',
                   'START-HERE.txt': HERE / 'START-HERE.txt', 'EXAMPLES.txt': HERE / 'EXAMPLES.txt'})
    for stem, name in BOOKS.items():
        inputs[name] = args.book / (stem + '.pdf')
    for folder, dest, _ in SAVES:
        for save in (RECORD / 'lessons' / folder).glob('*.sav'):
            inputs[dest + '/' + save.name] = save
    checksums = fingerprints()
    args.out.mkdir(parents=True, exist_ok=True)
    archive = args.out / (ROOT + '.zip')
    with NamedTemporaryFile(dir=args.out, prefix='.proof-', suffix='.zip', delete=False) as tmp:
        stage = Path(tmp.name)
    try:
        with ZipFile(stage, 'w') as z:
            for name in sorted([*inputs, 'SHA256SUMS']):
                data = manifest(checksums) if name == 'SHA256SUMS' else inputs[name].read_bytes()
                if name != 'SHA256SUMS':
                    check(digest(data) == checksums[name], f'Unqualified file {name}')
                entry = ZipInfo(ROOT + '/' + name, (2026, 12, 15, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                z.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        verdict = verify(stage)
        stage.chmod(0o644)
        stage.replace(archive)
        return verdict
    finally:
        stage.unlink(missing_ok=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--kit', type=Path, help='Folder of tested offline players and visit saves')
    parser.add_argument('--lessons', type=Path, help='Tested LESSONS.html')
    parser.add_argument('--book', type=Path, help='Output folder with first-shift.pdf and gazetteer.pdf')
    parser.add_argument('--out', type=Path, help='Destination folder')
    parser.add_argument('--verify', type=Path, help='Check an existing archive and show its inventory')
    args = parser.parse_args()
    if not args.verify and None in (args.kit, args.lessons, args.book, args.out):
        parser.error('Provide --verify ZIP or all of --kit, --lessons, --book and --out')
    receipt = verify(args.verify) if args.verify else build(args)
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
