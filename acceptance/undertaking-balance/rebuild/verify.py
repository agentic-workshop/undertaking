"""Check a build folder against the seven released R8 product hashes."""

import argparse
import hashlib
import json
from pathlib import Path


MANIFEST = (Path(__file__).resolve().parents[2] / 'undertaking-survey'
            / 'release' / 'ce9aaf07' / 'checks' / 'rebuild.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Folder containing the seven build products')
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error(f'{args.folder} is not a directory')

    products = json.loads(MANIFEST.read_text())['products']
    matches = 0
    for name, expected in products.items():
        try:
            data = (args.folder / name).read_bytes()
        except OSError as error:
            print(f'FAIL {name} ({error.strerror})')
            continue
        actual = hashlib.sha256(data).hexdigest()
        if actual == expected:
            matches += 1
            print(f'PASS {name} {actual}')
        else:
            print(f'FAIL {name}\n  expected {expected}\n  actual   {actual}')
    print(f'{matches}/{len(products)} products match')
    return int(matches != len(products))


if __name__ == '__main__':
    raise SystemExit(main())
