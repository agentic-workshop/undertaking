"""Review the player manual as instructions, and check its two-volume references."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from manual import PAGES, OUT, SECTIONS, ROM, layout
from references import CROSS, ATLAS_PAGES

EXTERNAL = {
    148: 'region-reach-map', 154: 'region-inquiry-map', 158: 'region-city-map',
    194: 'chap-cases', 248: 'chap-summit', 260: 'summit-usurper',
    261: 'summit-ascendant', 264: 'summit-ledger', 586: 'chap-finder',
}
ANNOTATIONS = {'Turret', 'Shaft', 'Fungus', 'Pointer', 'Track'}


def read(name):
    return json.loads((OUT / f'{name}.json').read_text())


def main():
    if not __debug__:
        raise SystemExit('Run with Python assertions enabled.')
    layout()
    guide = read('first-shift')
    proof = read('first-shift-check')
    atlas = read('gazetteer-pages')
    assert not (guide['errors'] or guide['missing'] or proof['missing_fonts'] or proof['warnings'])
    assert [p['id'] for p in PAGES] == [q['id'] for q in guide['pages']]
    assert len(PAGES) == proof['pages'] == proof['outline']
    assert proof['sha256'] == sha256((OUT / 'first-shift.pdf').read_bytes()).hexdigest()
    num = {p['id']: p['n'] for p in guide['pages']}
    assert sorted(proof['candidates']) == sorted([
        [num['watch-wave'], 'over image', label, 'training/watch/saved-visit/plain/10-giant-at-the-shaft']
        for label in ANNOTATIONS
    ])
    assert ATLAS_PAGES == set(EXTERNAL)
    assert all(atlas[key] == n for n, key in EXTERNAL.items())
    assert len(PAGES) < min(ATLAS_PAGES)
    pairs = Counter((src, dest) for src, dest, *_ in guide['links'])
    totals = Counter()
    external = set()
    lengths = []
    checks = []
    for n, page in enumerate(PAGES, 1):
        key = page['id']
        runs = guide['text'][key]
        visible = ' '.join(r[0] for r in runs)
        tip = page.get('tip')
        if tip and len(tip) > 2 and re.search(r'\bpages? {', tip[1]):
            assert '{' + tip[2] + '}' in tip[1], (key, tip)
        assert not re.search(r'[{}*;—]|\bpage 0\b|\ufffd', visible), (key, visible)
        for m in CROSS.finditer(visible):
            for i in (1, 2):
                if not m[i]:
                    continue
                target = int(m[i])
                if target in EXTERNAL:
                    assert 'Atlas' in visible
                    external.add(target)
                    continue
                assert 1 <= target <= len(PAGES), (n, target)
                assert pairs[(key, PAGES[target-1]['id'])] > 0, (n, target)
                totals['printed_internal_numbers'] += 1
        for item in (page['body'] + [page['deck']] + list((page['tip'] or ())[:2]) +
                     [caption for _, caption in page['pictures']] + page.get('own_save', [])):
            totals['numbered_steps'] += bool(re.search(r'(?:^|\|)\d\|', item))
            for line in re.split(r'(?<=[.!?])\s+|(?<=[.!?]”)\s+|\|', item):
                if not line.strip() or line.isnumeric():
                    continue
                length = len(line.split())
                lengths.append(length)
                if length > 20:
                    checks.append([n, length, line])
    assert external == set(EXTERNAL)
    assert not checks, checks
    for key, expected in {
        'lessons': ['new-shift','loaf','works','away','verdict-trip','visits','glass',
                    'abbey-first-check','officer-careers','standing'],
        'own-house': ['election-list','watch-own','glass-rail','abbey-first-check','officer-own-save'],
        'statement': ['loaf'], 'box': ['works', 'verdict-trip'], 'own-provost': ['paths'],
        'summit-trip': ['gods', 'read-a-trial'], 'proof': ['refill', 'statement'], 'refill': ['proof'],
        'first-note': ['cart', 'bid'], 'note-date': ['first-note', 'own-house'],
        'remote-coal': ['verdict-trip', 'election-list'],
        'hire-otto': ['verdict-trip', 'election-list'], 'save': ['signs', 'new-shift', 'practice'], 'signs': ['save'], 'vesna': ['new-shift'],
        'provost': ['audience', 'paths'], 'canvass': ['lost-votes', 'ward-votes'], 'departure': ['pay'], 'rescue': ['fit','hire'], 'tally': ['departure'],
        'watch-own-arc': ['own-house'], 'glass-delivery': ['own-house'], 'glass-batch': ['glass-recipes'], 'other-paths': ['paths','portable'],
        'contents':[q['chap'] for q in SECTIONS],
    }.items():
        for target in expected:
            assert pairs[(key, target)], (key, target)
    for key in ('watch-own-arc', 'glass-delivery'):
        page = PAGES[num[key]-1]
        assert page['next'][0] == 'own-house' and pairs[key,'own-house'] >= 2
    assert all(term in ' '.join(x[0] for x in guide['text']['summit-trip'])
               for term in ('Seal the mountain', 'Crown a rival', 'Open the gate'))
    for key, terms in {
        'budget': ['Read Pit now', 'Check the till after the bell', 'Used 0/4', '$47'],
        'other-paths': ['If you swear an oath, choosing Warden or Ascendant breaks it', 'before any oath'],
        'vesna': ['Nine Bells at H08', 'four sacks'],
        'rock':['INFO','LEFT','$/ORE','DRILL ROW'],
        'survey':['19 LEFT','$8/ORE','32','33','$152'],
        'stock':['Ichor held','Ore at drills','55','53'],
        'glass-batch': ['Held 4', 'House $18', 'Held 2', 'House $47'],
        'batch-list': ['make just one Tonic', 'Finish the Coil and Seal rows','1 with the spare or 0 without it'],
        'summit-trip': ['Do not save here', 'Save to cartridge'],
        'read-a-trial':['27 left','Resolve 8','Held 0','Lose 0'],
        'gauges':['Flame 21','21 more ticks', '64 ticks', '96 ticks'],
        'bell':['1/4', '2/4', '3/4', 'New shift', '$27'],
        'restore':['Replace saved House','Cancel','SIGNED AND SEALED'],
        'signs':['Vesna Baths','review','cancel'],
        'vesna':['Sign','Ichor','Tonic'],
    }.items():
        visible = ' '.join(s[0] for s in guide['text'][key])
        assert all(word in ' '.join(visible.split()) for word in terms), (key, visible)
    result = dict(rom_sha256=ROM, pdf_sha256=proof['sha256'], **totals,
                  chapter_openers=len(SECTIONS), confirmed_lesson_links=10,
                  atlas_keys_checked=sorted(EXTERNAL.values()),
                  marked_illustration=dict(page=num['watch-wave'], labels=sorted(ANNOTATIONS)),
                  longest_sampled_sentence_words=max(lengths), checked_text_segments=len(lengths),
                  scope='Manuscript body, deck, picture captions, help boxes and own-save blocks. '
                        'Special diagrams and tables receive a separate visual review. '
                        'Counts describe a plain-language editing check. They do not certify a technical English standard.',
                  flagged_sentences=checks)
    (OUT / 'manual-usage-check.json').write_text(json.dumps(result, indent=2) + '\n')
    print('PASS', len(PAGES), 'pages,', sum(pairs.values()), 'links,', len(lengths), 'text segments')


if __name__ == '__main__':
    main()
