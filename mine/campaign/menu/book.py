"""Build the cartridge's linked text. Layout uses the linked font's advances.

The data bank copies a single leaf to the Album. Links carry their page,
destination, actual x and width. No parser or ROM pointers survive a bank
change. The same linker is used for definitions and the illustrated book.
"""
import argparse
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
INFO = '\x87'
MAX_WIDTH = 146
COLUMNS = 39
MAX_LINKS = 12
C_BUDGET = 9500
SHEETS = 22


def enum_ids():
    source = (HERE.parent / 'hours/glossary.h').read_text()
    block = source.split('enum HoursGlossary {')[1].split('}')[0]
    ids = {}
    n = 0
    for word in block.split(','):
        name, _, value = word.strip().partition('=')
        if value:
            n = int(value)
        ids[name] = n
        n += 1
    return ids


def compile_book(root):
    def load(filename):
        return json.loads(filename.read_text())

    data = load(root / 'codex.json')
    face = (root / 'face.h').read_text().split('advance[] = {')[1].split('};')[0]
    advance = [int(n) for n in re.findall(r'\d+', face)]
    assert len(advance) == 93
    dest = root / 'menu'
    dest.mkdir(exist_ok=True)
    (dest / 'advances.inc').write_text('static const uint8_t advance[]={'+','.join(map(str,advance))+'};\n')
    ids = enum_ids()

    def width(text):
        return sum(8 if c == INFO else advance[ord(c)-32] for c in text)

    entries, aliases = {}, {}
    for path in sorted((HERE / 'entries').glob('*.json')):
        for key, obj in load(path).items():
            symbol, _, delta = key.partition('+')
            target = ids[symbol] + int(delta or 0)
            assert target not in entries and 0 <= target < 255, key
            assert width(obj['title']) <= 127 and len(obj['title']) <= 25, obj['title']
            assert obj['body'].isascii() and '[i]' not in obj['body'] and '\t' not in obj['body'], key
            entries[target] = dict(obj, symbol=key)
            for term in obj['terms']:
                term = term.strip().lower()
                assert term and term not in aliases, (term, key, aliases.get(term))
                aliases[term] = target
    required = set(range(ids['HI_TERM_COUNT'])) | set(range(100, 124)) | set(range(125, 137))
    required |= set(range(140, 147)) | set(range(148, 176)) | set(range(188, 191))
    required |= set(range(192, 200)) | set(range(201, ids['HI_EXCHANGE_LOCATION']+1))
    assert required == entries.keys(), (required - entries.keys(), entries.keys()-required)
    pattern = re.compile(r'(?<![A-Za-z0-9])(?:' + '|'.join(map(re.escape,
        sorted(aliases, key=lambda s: -len(s)))) + r')(?![A-Za-z0-9])', re.I)

    def tokens(text, self_id):
        # Keep a mark with its whole term, including any internal spaces.
        # Mark all occurrences except a self-reference in its own definition.
        raw = []
        start = 0
        for m in pattern.finditer(text):
            ref = aliases[m[0].lower()]
            if ref == self_id:
                continue
            raw.extend((t, None) for t in re.findall(r'\s+|\S+', text[start:m.start()]))
            raw.append((INFO + m[0], ref))
            start = m.end()
        raw.extend((t, None) for t in re.findall(r'\s+|\S+', text[start:]))
        group = []
        for token, ref in raw:
            if token.isspace():
                if group:
                    yield group
                group = []
            else:
                group.append((token, ref))
        if group:
            yield group

    def wrap(text, self_id=None):
        lines = []
        for para in text.strip().split('\n\n'):
            if not para.strip():
                continue
            if lines:
                lines.append(('', []))
            s, links = '', []
            groups = list(tokens(para, self_id))
            # Keep a coordinate, row or rank with its number. Never leave
            # a bare "8." at the start of a line after the word "row".
            for i in range(len(groups)-1, 0, -1):
                previous = groups[i-1][-1][0].lower()
                if (previous.split(' ')[-1].lstrip(INFO) in ('x', 'row', 'column', 'rank', 'level', 'shift')
                    and re.match(r'^\d+\b', groups[i][0][0])):
                    groups[i-1] += [(' ', None)] + groups.pop(i)
            for group in groups:
                word = ''.join(t for t, _ in group)
                if width(word) > MAX_WIDTH or len(word) > COLUMNS:
                    raise ValueError('overwide term '+repr(word))
                if s and (width(s+' '+word) > MAX_WIDTH or len(s)+1+len(word) > COLUMNS):
                    lines.append((s, links))
                    s, links = '', []
                if s:
                    s += ' '
                for t, ref in group:
                    if ref is not None:
                        links.append((width(s), width(t)-1, ref, 0))
                    s += t
            if s:
                lines.append((s, links))
        return lines

    def leaf_sizes(lines, limit, next_limit, link_limit=MAX_LINKS):
        # Avoid a page turn for the last line of a paragraph, and avoid
        # stranding a link at the far side of a blank row.
        while lines:
            end = min(limit, len(lines))
            while sum(len(l) for _, l in lines[:end]) > link_limit:
                end -= 1
            assert end
            if end < len(lines):
                gap = max([i for i, line in enumerate(lines[:end]) if not line[0]] or [0])
                if gap and gap >= end // 2 and len(lines)-gap-1 <= next_limit:
                    end = gap
                elif len(lines)-end == 1 and end > 3:
                    end -= 1
            part, lines = lines[:end], lines[end:]
            while part and not part[-1][0]:
                part.pop()
            while lines and not lines[0][0]:
                lines.pop(0)
            if part:
                yield part
            limit = next_limit

    leaves = []
    def add_lines(kind, ref, source, first_row, lines):
        assert first_row+len(lines) <= 17
        assert sum(len(ls) for _, ls in lines) <= MAX_LINKS
        for s, ls in lines:
            assert len(s) <= COLUMNS and width(s) <= MAX_WIDTH, (kind, ref, s)
            for x, length, t, book in ls:
                assert x + length < 150
                assert (book and t < len(data['records'])) or (not book and t in entries)
        leaves.append(dict(kind=kind, ref=ref, source=source, start=first_row, lines=lines))

    terms = {}
    for ref, obj in sorted(entries.items()):
        first = len(leaves)
        tech = 100 <= ref < 124
        creature = ids['HI_CREATURE_0'] <= ref <= ids['HI_CREATURE_6']
        line_count = 11 if tech else 13
        # In the field, the first panel shows the actual creature and a
        # practical description. Later pages can use the full LCD height.
        # The health and strength captions, or rank and prerequisite,
        # have their own targets in the cartridge's twelve-link table.
        budget = MAX_LINKS - 2 if creature or tech else MAX_LINKS
        for i, part in enumerate(leaf_sizes(wrap(obj['body'], ref), 9 if creature else line_count, line_count, budget)):
            add_lines('term', ref, 0, 8 if creature and not i else 4, part)
        terms[ref] = [first, len(leaves)-first]
        assert terms[ref][1] and terms[ref][1] <= 16, obj['title']

    books, alternates = {}, {}
    def compose(r, known):
        first = len(leaves)
        for index, p in enumerate(r['pages']):
            runs = p.get('known', p['runs']) if known else p['runs']
            text, prev, see = '', 0, []
            for run in runs:
                if run['role'] == 'body':
                    if text:
                        text += '\n\n' if prev+1 != run['row'] else ' '
                    text += run['text']
                    prev = run['row']
                elif run['role'] == 'link':
                    txt = INFO+run['text']
                    see.append((txt, [(0, width(txt)-1, p['targets'][len(see)], 1)]))
            assert len(see) == len(p['targets'])
            lines = wrap(text) + see
            y = 12 if p['template'] == 'specimen' else max(3, p['start']+2)
            for i, part in enumerate(leaf_sizes(lines, 17-y, 13)):
                # Bit seven denotes a text continuation of this engraving.
                add_lines('revealed' if known else 'book', r['id'], index|(128 if i else 0), y if not i else 4, part)
        assert 0 < len(leaves)-first <= 255
        return [first, len(leaves)-first]

    for r in data['records']:
        if r['kind'] == 'article':
            books[r['id']] = compose(r, False)
            if any('known' in p for p in r['pages']):
                alternates[r['id']] = compose(r, True)

    lessons = load(HERE / 'lessons.json')
    registry = (HERE.parent / 'tutorial.h').read_text().split('enum Lesson {')[1].split('}')[0]
    assert [a['id'] for a in lessons] == re.findall('TIP_[A-Z_]+', registry)[1:-1]
    lesson_pages = {}
    for ref, lesson in enumerate(lessons, 1):
        first = len(leaves)
        assert lesson['body'].isascii() and 0 < width(lesson['title']) <= 127
        for i, part in enumerate(leaf_sizes(wrap(lesson['body']), 10, 13)):
            add_lines('lesson', ref, 0, 7 if not i else 4, part)
        lesson_pages[ref] = [first, len(leaves)-first]
        assert 1 <= lesson_pages[ref][1] <= 16

    # Keep the generated index free of unrevealed heirloom names.
    index = sorted((k for k in terms if not 148 <= k < 172),
                   key=lambda k: (entries[k]['title'].lower(), k))
    groups = [[k for k in index if low <= entries[k]['title'][0].lower() <= high]
              for low, high in [('a', 'e'), ('f', 'l'), ('m', 'r'), ('s', 'z')]]
    assert [k for group in groups for k in group] == index and all(groups)
    assert max(map(len, groups)) <= 160
    def array(values, step=24):
        return ',\n'.join('    '+','.join(str(x) for x in values[i:i+step])
                           for i in range(0, len(values), step))

    def table(name, pairs, total):
        return 'static const LeafRange '+name+'[] = {\n'+array(
            ['{%u,%u}' % tuple(pairs.get(i, [0, 0])) for i in range(total)], 6)+'\n};\n'

    labels = ['static const char *const menu_labels[] = {',
              array([json.dumps(entries.get(i, {}).get('title', '')) for i in range(max(entries)+1)], 4),
              '};',
              'static const uint8_t alpha_ids[] = {', array(index), '};',
              'static const uint8_t alpha_starts[] = {',
              array([sum(map(len, groups[:i])) for i in range(5)]), '};']
    (dest/'labels.inc').write_text('\n'.join(labels)+'\n')
    # A bank function copies only the selected lines. It reads the original
    # illustration first, so its caption and specimen remain in register.
    segments = [[]]
    size = 0
    for i, page in enumerate(leaves):
        block = [page['source'], page['start'], len(page['lines'])]
        for text, links in page['lines']:
            block += [len(links)] + [n for link in links for n in link]
            block += list(text.encode('latin-1'))+[0]
        size += len(block)+2
        if size > C_BUDGET:
            segments.append([])
            size = len(block)+2
        segments[-1].append((i, block))
    assert len(segments) <= SHEETS, (len(segments), len(leaves))
    decl, dispatch = [], []
    for k in range(SHEETS):
        part = segments[k] if k < len(segments) else []
        src = '#include "menu/layout.h"\n'
        if part:
            offsets, stream = [], []
            for _, block in part:
                offsets.append(len(stream))
                stream.extend(block)
            fun = f'linked_text_{k}'
            src += '#include "menu/unpack.h"\n'
            src += 'static const uint16_t offsets[] = {\n'+array(offsets)+'\n};\n'
            src += 'static const uint8_t content[] = {\n'+array(stream)+'\n};\n'
            src += f'void {fun}(uint8_t leaf) MINE_BANKED\n{{\n    unpack_text(content+offsets[leaf]);\n}}\n'
            decl.append(f'void {fun}(uint8_t leaf) MINE_BANKED;')
            dispatch.append(f'    if (n<={part[-1][0]}u) {{ {fun}((uint8_t)(n-{part[0][0]}u)); return; }}')
            assert len(part) <= 255
        (dest/f'link_{k}.c').write_text(src)
    table_src = '\n'.join(decl)+'\n'
    table_src += table('terms', terms, max(terms)+1)
    table_src += table('books', books, len(data['records']))
    table_src += table('lesson_ranges', lesson_pages, len(lessons)+1)
    table_src += 'static const LeafRange *chapter(uint8_t id)\n{\n'
    table_src += '    if (R.ready && R.crisis) switch (id) {\n'
    for key, (first, length) in alternates.items():
        table_src += '    case %uu: { static const LeafRange here={%u,%u}; return &here; }\n' % (key, first, length)
    table_src += '    }\n    return books+id;\n}\n'
    table_src += 'static void print_leaf(uint16_t n)\n{\n'+'\n'.join(dispatch)+'\n    U.invalid=251;\n}\n'
    (dest/'book.inc').write_text(table_src)

    # A sorted prefix directory handles text assembled at runtime, e.g. an
    # order whose values were unknown when we compiled the cartridge.
    rows = sorted(aliases, key=lambda s: (s[:2], -len(s), s))
    buckets = [[] for _ in range(26)]
    for word in rows:
        assert 'a' <= word[0] <= 'z'
        buckets[ord(word[0])-97].append(word)
    words, offsets, refs = [], [], []
    for group in buckets:
        offsets.append(len(words))
        for word in group:
            words.append(json.dumps(word))
            refs.append(aliases[word])
    offsets.append(len(words))
    lookup = ['static const char *const keywords[] = {', array(words, 6), '};',
              'static const uint8_t destinations[] = {', array(refs), '};',
              'static const uint16_t buckets[] = {', array(offsets), '};']
    (dest/'aliases.inc').write_text('\n'.join(lookup)+'\n')
    report = dict(entries=entries, ids=ids, terms=terms, book=books, gated=alternates, index=groups,
                  aliases=aliases, lessons=lesson_pages, lesson_text=lessons, leaves=leaves, banks=[sum(len(b)+2 for _, b in p) for p in segments])
    (dest/'reader.json').write_text(json.dumps(report, indent=1)+'\n')
    print(len(terms),'terms,',len(books),'illustrated articles,',len(leaves),'reading panels,',
          sum(len(ls) for l in leaves for _,ls in l['lines']),'links,',len(segments),'banks')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('build', type=Path)
    compile_book(cli.parse_args().build)
