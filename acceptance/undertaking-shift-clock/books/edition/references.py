"""Put a direct link on a page number, including when a line breaks after 'page'."""
from press import sw, mix, BRASS, PAPER, GOLD
import re

# These numbers name the companion book. They work on paper even when
# the two PDFs have been stored separately.
ATLAS_PAGES = {148, 154, 158, 194, 248, 260, 261, 264, 586}
CROSS = re.compile(r'\bpages?\s+(\d{1,3})\b(?:\s*(?:[-–]|\s+(?:to|and)\s+)\s*(\d{1,3})\b)?', re.I)

def inline_references(b):
    text = ''
    cells = []
    for run, font, size, x, y, width in b.tex[b.pid]:
        if text:
            text += ' '
        cells.append((len(text), len(text) + len(run), run, font, size, x, y))
        text += run

    def bounds(offset, length):
        for lo, hi, run, font, size, x, y in cells:
            if lo <= offset and offset + length <= hi:
                x1 = x + sw(run[:offset-lo], font, size)
                x2 = x + sw(run[:offset-lo+length], font, size)
                return x1, x2, y, size
        raise ValueError((b.pid, offset, text[offset:offset+length]))

    for m in CROSS.finditer(text):
        for j in (1, 2):
            if not m[j]:
                continue
            num = int(m[j])
            if num in ATLAS_PAGES:
                assert 'Atlas' in text, (b.pid, num)
                continue
            if not (0 < num <= len(b.pages)):
                b.fail('printed page number', m[0])
                continue
            target = b.pages[num-1]['id']
            x1, x2, y, size = bounds(m.start(j), len(m[j]))
            lo = x1
            if j == 1:
                first = m[0].split()[0]
                start, end, base, _ = bounds(m.start(), len(first))
                if abs(base-y)<.5 and 0 < x1-end < size:
                    lo = start
            existing = [t for p,t,x,v,w,h in b.links
                        if p==b.pid and x < (x1+x2)/2 < x+w and v < y-size*.35 < v+h]
            if existing:
                if existing != [target]:
                    b.fail('wrong existing page link', m[0], existing)
                continue
            col = GOLD if b.p.get('kind')=='story' else mix(b.acc, PAPER, .23)
            b.line(lo,y+2.3,x2,y+2.3,col,.55)
            b.link(lo-1.8,y-size*.85,x2-lo+4,size*1.12,target)
