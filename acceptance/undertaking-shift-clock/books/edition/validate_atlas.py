"""Check the unified Atlas PDF, companion timing ledger and printed page map."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re

import pymupdf


HERE = Path(__file__).resolve().parent
FORBIDDEN_COPY = re.compile(r'\b(?:OHO-\d+|ONO-\d+|Acceptance criteria|Original evidence|Feature packet|86c5c497|Undertaking-Hours-Journal)\b',
                            re.IGNORECASE)


def json_file(path):
    return json.loads(path.read_text())


def verify(path):
    diagnostics = json_file(path.with_suffix('.json'))
    stem = path.with_suffix('')
    pages = json_file(Path(f'{stem}-pages.json'))
    timing = json_file(Path(f'{stem}-journeys.json'))
    manuscript = diagnostics['pages']
    assert not diagnostics['errors'], diagnostics['errors']
    assert not diagnostics['missing'], diagnostics['missing']
    assert all(pages[p['id']] == i for i, p in enumerate(manuscript, 1))

    pictures = diagnostics['pictures']
    all_pictures = {p[0] for used in pictures.values() for p in used}
    assert {p for p in all_pictures if p.startswith('@officer')} == {
        f'@officer{officer_id}' for officer_id in range(49)
    }
    assert {int(p.split('#')[1]) for p in all_pictures if p.startswith('atlas-sittings/')} == set(range(7, 48))
    made = Counter((pages[src], pages[dst]) for src, dst, *_ in diagnostics['links'])
    seen = Counter()
    link_collisions, layout_collisions = [], []
    words = 0
    with pymupdf.open(path) as pdf:
        contents = pdf.get_toc()
        assert len(pdf) == len(manuscript) == len(contents)
        assert all(1 <= p <= len(pdf) for _, _, p in contents)
        assert [item[2] for item in contents] == list(range(1, len(pdf) + 1))
        assert timing['rom_sha256'] in pdf[pages['colophon'] - 1].get_text()
        assert f"Undertaking-Clock-Edition-{timing['rom_sha256'][:8]}.zip" in pdf[pages['journal-start'] - 1].get_text()

        for i, page in enumerate(pdf, 1):
            item = manuscript[i - 1]
            body = page.get_text()
            words += len(body.split())
            assert len(body) > 24 and '\ufffd' not in body and not FORBIDDEN_COPY.search(body), item
            assert page.rect == pymupdf.Rect(0, 0, 648, 864), item
            links = page.get_links()
            assert links, item
            for link in links:
                assert link['kind'] == pymupdf.LINK_GOTO, (item, link)
                assert 0 <= link['page'] < len(pdf), (item, link)
                assert page.rect.contains(link['from']), (item, link)
                seen[(i, link['page'] + 1)] += 1
            for a, b in combinations(links, 2):
                area = (a['from'] & b['from']).get_area()
                if a['page'] != b['page'] and area > min(a['from'].get_area(), b['from'].get_area()) * .06:
                    link_collisions.append([i, item['id'], a['page'] + 1, b['page'] + 1, round(area)])
            for block in page.get_text('dict', flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)['blocks']:
                if block['type']:
                    continue
                for line in block['lines']:
                    for span in line['spans']:
                        assert page.rect.contains(pymupdf.Rect(span['bbox'])), (item, span['text'])
            for a, b in combinations(diagnostics['text'].get(item['id'], []), 2):
                overlap = min(a[3] + a[5], b[3] + b[5]) - max(a[3], b[3])
                if a[0] != b[0] and overlap > 1.25 and abs(a[4] - b[4]) < min(a[2], b[2]) * .73:
                    layout_collisions.append([i, item['id'], a[0], b[0]])
            raster = page.get_pixmap(matrix=pymupdf.Matrix(.5, .5),
                                     colorspace=pymupdf.csGRAY, alpha=False)
            assert len(set(raster.samples)) > 45, (item, 'missing drawing')

    assert made == seen, (made - seen, seen - made)
    assert seen[pages['atlas-welcome'], pages['journal-decisions']] == 1
    assert seen[pages['atlas-welcome'], pages['basics-controls']] == 1
    assert seen[pages['atlas-welcome'], pages['basics-aim']] == 1
    assert seen[pages['atlas-welcome'], pages['back']] == 1
    assert seen[pages['mine-orders'], pages['mine-working-gallery']] >= 1
    assert seen[pages['finder-05-4'], pages['trade-levies']] == 1
    assert seen[pages['finder-05-4'], pages['trade-tenders']] == 1
    assert seen[pages['finder-08-2'], pages['summit-road']] >= 1
    assert seen[pages['finder-08-2'], pages['summit-goods']] >= 1
    for group, count in (('cases', 24), ('appeals', 8)):
        rows = json_file(HERE / 'docket.json')[group]
        assert len(rows) == count and all(p['id'] in pages for p in rows)
    assert sum(len(pictures.get(q['id'], [])) for q in manuscript
               if re.fullmatch(r'finder-\d+-\d+', q['id'])) == 106
    assert timing['hold_frames'] == 4
    journeys = timing['journeys']
    assert len(journeys) == 100
    frame_count = tap_count = 0
    for counter, journey in enumerate(journeys, 1):
        previous = 0
        assert journey['number'] == counter
        assert journey['page'] == pages[f'journey-{counter:03d}']
        assert journey['page'] == pages['walk-' + journey['id']]
        source = HERE / 'scenes' / journey['id']
        trace = json_file(source / 'trace.json')
        assert trace['rom_sha256'] == timing['rom_sha256']
        assert trace['parent'] == journey['source_journey']
        assert trace['hold_frames'] == timing['hold_frames']
        journey_inputs = []
        for frame_index, shot in enumerate(journey['images'], 1):
            assert shot['number'] == frame_index
            assert previous == shot['from_frame'] <= shot['to_frame']
            assert all(previous <= t < shot['to_frame'] for t, key in shot['pad'])
            capture = trace['captures'][shot['capture']]
            assert shot['to_frame'] == capture['frame']
            assert shot['sha256'] == capture['sha256']
            assert hashlib.sha256((source / f"{shot['capture']}.png").read_bytes()).hexdigest() == shot['sha256']
            journey_inputs.extend(shot['pad'])
            picture_id = journey['id'] + '/' + shot['capture']
            page_id = manuscript[shot['page'] - 1]['id']
            assert picture_id in [entry[0] for entry in pictures[page_id]], (page_id, picture_id)
            previous = shot['to_frame']
            frame_count += 1
            tap_count += len(shot['pad'])
        assert all(t >= previous for t, key in journey['closing_pad'])
        tap_count += len(journey['closing_pad'])
        assert journey_inputs + journey['closing_pad'] == trace['pad']
    assert frame_count == 1017
    summary = dict(
        pages=len(manuscript), outline_entries=len(contents), internal_links=sum(seen.values()),
        words=words, native_staff_panels=49, commissioned_staff_insets=41, screen_finder_views=106, journeys=len(journeys), journey_views=frame_count,
        recorded_taps=tap_count, link_collisions=link_collisions,
        layout_collision_candidates=layout_collisions, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )
    Path(f'{stem}-check.json').write_text(json.dumps(summary, indent=2) + '\n')
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', nargs='?', type=Path, default=HERE / 'book' / 'gazetteer.pdf')
    report = verify(parser.parse_args().pdf)
    print(json.dumps(report, indent=2))
