"""Three printable maps of deed 51A7."""
import math
from collections import Counter

from press import (
    BONE, FAINT, INK, L, MUTED, OUT, PAPER, R, ROM, U,
    Printer, data, hx, mix,
)

REACH = data('atlas-data')
INQUIRIES = data('inquiry-map')
CITY = data('city-grid')
STOPS = REACH['locations']
FILES = INQUIRIES['files']
DOORS = CITY['doors']
STATION_AT = {(s['x'], s['y']): s for s in STOPS}
WITNESS_AT = {(s['x'], s['y']): (f, s) for f in FILES for s in f['stops']}
DOOR_AT = {(s['x'], s['y']): s for s in DOORS}
TERRAIN = (
    ('e7d9b3', '9b833f'),  # Gorse moor
    ('c0cbb0', '52694a'),  # Pine wood
    ('ccc5ca', '706275'),  # High crag
    ('b5ccd1', '437783'),  # Orra River
    ('d9b9a6', 'a3654d'),  # Ash field
    ('b9c9b9', '627c64'),  # Reed fen
    ('e7c9a2', '99623e'),  # Parish
    ('c5aec2', '70486d'),  # The split
)
FILE_INK = ('77374c', '205854', '7a4d25', '4b4976', '923c29',
            '28576e', '57703e', '734b71', '735819')
WARD_PAPER = ('f0d6b8', 'd7dfc0', 'e3cfe3', 'ebd3cc')
ROAD_EDGE, ROAD_FILL = 'b29a78', 'fcf0d5'
WATER_EDGE, WATER_FILL = '34576d', '81a6b4'
STATION, CHARTER = '46364b', '88502f'
WORKSHOP, OFFICE = '285751', '684155'
RULE = 'ad987c'
SUBTLE_LINE = 'e1d0b1'


def pages():
    return [
        dict(id='region-reach-map', kind='cartography', title='Map of the Reach',
             sub='Deed 51A7 · Regional survey',
             deck='From Mount Orra to the outer charters, find every station on the 51A7 survey.',
             route='Works > Regional map'),
        dict(id='region-inquiry-map', kind='cartography', title='The country witnesses',
             sub='Deed 51A7 · Central survey',
             deck='The eight central stations frame the twenty-seven witnesses. Find each of an inquiry’s three stops before you set out.',
             route='Works > Regional map'),
        dict(id='region-city-map', kind='cartography', title='Saint Orra street plan',
             sub='Deed 51A7 · Saint Orra',
             deck='Follow Gilt Canal through the four wards and find all nine doors on the developed 51A7 plan.',
             route='Exchange > Street directory'),
    ]


def address(x, y, padded):
    col = f'{x + 1:02d}' if padded else str(x + 1)
    return f'{chr(65 + y)}{col}'


def validate():
    assert all(d['deed'] == '51A7' and d.get('atlasROM_SHA256', d['romSHA256']) == ROM
               for d in (REACH, INQUIRIES, CITY))
    assert len(REACH['terrainRows']) == 13
    assert all(len(row) == 17 for row in REACH['terrainRows'])
    assert {k for row in REACH['terrainRows'] for k in row} == set(range(8))
    river = {(x, y) for y, row in enumerate(REACH['terrainRows'])
             for x, k in enumerate(row) if k == 3}
    assert {(r['x'], r['y']) for r in REACH['riverPath']} == river
    assert len(STATION_AT) == len(STOPS) == 20
    assert len(FILES) == 9 and all(len(f['stops']) == 3 for f in FILES)
    inner = {(x, y) for x in range(5, 12) for y in range(4, 9)}
    assert inner - STATION_AT.keys() == WITNESS_AT.keys()
    assert len(WITNESS_AT) == 27
    for (x, y), s in STATION_AT.items():
        assert address(x, y, True) == s['address']
        assert REACH['terrainLegend'][REACH['terrainRows'][y][x]]['key'] == s['terrain']
    for (x, y), (_, s) in WITNESS_AT.items():
        assert address(x, y, True) == s['address']
    assert len(DOOR_AT) == len(DOORS) == 9
    assert Counter(d['type'] for d in DOORS) == {'workshop': 4, 'public office': 5}
    for (x, y), d in DOOR_AT.items():
        assert address(x, y, False) == d['address']
    assert len(CITY['lots']) == 13 * 11
    for lot in CITY['lots']:
        x, y = lot['x'], lot['y']
        assert CITY['roadMaskRows'][y][x] == lot['roadMask']
        assert CITY['waterMaskRows'][y][x] == lot['waterMask']
        assert CITY['wardRows'][y][x] == lot['wardIndex']
        assert CITY['lotKindRowsByStage']['2'][y][x] == CITY['kindLegend'][lot['kindCode']]['char']


validate()


def hexagon(x, t, pitch):
    r = pitch / math.sqrt(3)
    return [(x, t-r), (x+pitch/2, t-r/2), (x+pitch/2, t+r/2),
            (x, t+r), (x-pitch/2, t+r/2), (x-pitch/2, t-r/2)]


def symbol(b, x, t, scale, kind, col):
    """Engraved terrain signs used on the survey and in its key."""
    def path(points, weight=.58, closed=False):
        b.poly([(x + scale*u, t + scale*v) for u, v in points],
               None, col, weight, closed)

    def trees(offset, rise):
        path([(offset-2.1, rise+1), (offset, rise-3.2), (offset+2.1, rise+1)], .67, True)
        path([(offset, rise+1.3), (offset, rise+3.5)], .53)

    if kind == 0:
        for u, v in ((-4, 1.7), (0, -2.0), (3.8, 1.3)):
            path([(u-1.7, v+.7), (u, v-.65), (u+1.6, v+.7)], .58)
    elif kind == 1:
        trees(-3.0, .3)
        trees(2.7, -.8)
    elif kind == 2:
        path([(-6, 2.5), (-2, -3.2), (.8, .8), (3.1, -2.5), (6, 2.5)], .73)
        path([(-3.6, .2), (-2, -.4), (-.7, .6)], .54)
    elif kind == 3:
        for v in (-1.6, 1.5):
            path([(-6, v), (-3, v-.7), (0, v), (3, v+.7), (6, v)], .72)
    elif kind == 4:
        for u, v, r in ((-4.8,-.4,.45), (-1.2,2.1,.60), (2.1,-2.1,.55), (4.4,1.6,.4), (-2.1,-2.3,.36)):
            b.dot(x + scale*u, t + scale*v, r*scale, col)
    elif kind == 5:
        path([(-6, 3.2), (6, 3.2)], .55)
        path([(-2, 2), (-4.1, -2), (-2, -.8), (-1.3, -3.2), (-.3, .7)], .56)
        path([(2, 2), (2.8, -1.3), (4.3, -2.2)], .58)
    elif kind == 6:
        path([(-5, 2.8), (-5, -.5), (-2, -2.8), (1, -.5), (1, 2.8)], .61, True)
        path([(1, 2.8), (4.5, 2.8), (4.5, .2), (2.6, -1.5), (1, .1)], .58)
        path([(-2, 2.8), (-2, 1.1)], .55)
    elif kind == 7:
        path([(-5, -3.5), (-1.4, -1.1), (-2, .2), (1.7, 1.0), (1.2, 2.0), (5, 3.5)], .78)
        path([(-2, .2), (-4, 1.6), (-4.6, 3.1)], .51)
        path([(1.7, 1.0), (2.7, -.8), (5, -1.8)], .51)


def label(b, value, x, y, a='c', z=10.5, col=MUTED):
    b.text(value, x, y, 'Demi', z, col, a)


def hexbase(b, origin, pitch, xs, ys, *, inset=False):
    xx, tt = origin
    center = lambda x, y: (
        xx + pitch * (x-xs.start+(y & 1)/2),
        tt + pitch * math.sqrt(3)/2 * (y-ys.start),
    )
    gap = pitch/2 + (13 if inset else 12)
    for x in xs:
        label(b, f'{x+1:02d}', center(x, ys.start)[0], tt-pitch/math.sqrt(3)-12)
    for y in ys:
        row = chr(65+y)
        baseline = center(xs.start, y)[1]+3.5
        label(b, row, xx-gap, baseline)
        label(b, row, center(xs.stop-1, ys.start+1)[0]+gap, baseline)
        for x in xs:
            u, v = center(x, y)
            kind = REACH['terrainRows'][y][x]
            tint, ink = TERRAIN[kind]
            b.poly(hexagon(u, v, pitch), mix(PAPER, tint, .66 if inset else 1),
                   mix(RULE, tint, .36), .5)
            if not inset and kind != 3:
                symbol(b, u, v, .91, kind, ink)
    trace = []
    # Start and finish along the centre of the open edges of the survey.
    steps = [(r['x'], r['y']) for r in REACH['riverPath'] if r['y'] in ys and r['x'] in xs]
    for x, y in steps:
        trace.append(center(x, y))
    if trace:
        top, end = trace[0], trace[-1]
        radius = pitch/math.sqrt(3)
        trace = [(top[0], top[1]-radius)] + trace + [(end[0], end[1]+radius)]
        b.poly(trace, None, '6796a1' if inset else '4c7e8c', 3.5 if inset else 5.5, False)
        b.poly(trace, None, 'a7cbd0' if inset else '91b8bf', 1.2 if inset else 2.6, False)
    return center


def number(b, no, x, t, col, square=False, size=8.4):
    if square:
        b.rect(x-size,t-size,size*2,size*2,col,BONE,.6)
    else:
        b.dot(x,t,size,col,BONE,.65)
    b.text(str(no),x,t+3.5,'Bold',10.1,BONE,'c')


def reach(b):
    center = hexbase(b, (69, 193), 30, range(17), range(13))
    for i, stop in enumerate(STOPS, 1):
        central = i <= 8
        number(b, i, *center(stop['x'], stop['y']), STATION if central else CHARTER,
               central)
    b.rule(L, 538, R, RULE)
    for i, sign in enumerate(REACH['terrainLegend']):
        x = L+13+(i%4)*140
        t = 556+(i//4)*29
        tint, ink = TERRAIN[i]
        b.poly(hexagon(x,t,19),tint,RULE,.45)
        symbol(b,x,t,.83,i,ink)
        b.text(sign['label'],x+18,t+4.2,'Text',12.75,INK)
    b.line(L, 606, R, 606, RULE, .55)
    start_charter = L+224
    b.cap('Central destinations', L, 626, 10.2, STATION, sp=1.05)
    b.cap('Outlying charters', start_charter+6, 626, 10.2, CHARTER, sp=1.05)
    b.line(start_charter-5, 615, start_charter-5, 778, FAINT, .55)
    for i, stop in enumerate(STOPS):
        col, row = divmod(i, 4)
        central = i < 8
        x = L + col*112 + (5 if not central else 0)
        t = 647+37*row
        number(b,i+1,x+9,t,STATION if central else CHARTER,central)
        b.text(stop['name'],x+24,t+2.6,'TextB',11.6,INK,maxw=87,fit=True)
        label(b, stop['address'], x+24, t+16.2, a='l', col=STATION if central else CHARTER)
    b.para('Count across the chosen row from 01. Red Abbey is square 2 at F07. Check the destination name on the cartridge before you press A.',
           L, 791, U, z=11.2, lead=13.4, col=MUTED)


def inset_station(b, x, t, stop):
    b.dot(x,t-8,5.5,BONE,STATION,.8)
    b.rect(x-2.0,t-10,4.0,4.0,STATION)
    w = 66
    b.rect(x-w/2,t+1,w,16,mix(PAPER,BONE,.5))
    b.text(stop['name'],x,t+13,'TextB',11.75,STATION,'c',w-3,fit=True)


def inset_inquiry(b, x, t, index, f, s):
    ink = FILE_INK[index]
    b.rect(x-32,t-19,64,37,PAPER)
    b.line(x-26,t-18,x+26,t-18,ink,.64)
    b.cap(f['name'],x,t-5.8,9.2,ink,'c',56,.45)
    b.text(s['name'],x,t+11.5,'TextB',13.1,INK,'c',62,fit=True)


def inquiry(b):
    center = hexbase(b, (104, 218), 67, range(5,12), range(4,9), inset=True)
    index = {f['name']: i for i, f in enumerate(FILES)}
    for pos, stop in STATION_AT.items():
        if 5 <= pos[0] <= 11 and 4 <= pos[1] <= 8:
            inset_station(b, *center(*pos), stop)
    for pos, (f, s) in WITNESS_AT.items():
        inset_inquiry(b, *center(*pos), index[f['name']], f, s)
    b.rule(L, 507, R, RULE)
    b.cap('Three addresses to a file', L, 529, 10.2, b.acc, sp=1.1)
    for i, f in enumerate(FILES):
        col = i % 3
        row = i // 3
        x, y = L+190*col, 553+42*row
        b.line(x, y-8, x+7, y-8, FILE_INK[i], 2)
        b.text(f['name'],x+14,y-3.3,'TextB',14.4,FILE_INK[i])
        b.text('   ·   '.join(s['address'] for s in f['stops']),
               x+14,y+13,'Demi',10.7,INK)
    b.line(L,674,R,674,RULE,.55)
    left = ('Find a witness', 'Count across the chosen row from 06. On 51A7, find G08 for Vesna Baths. '
            'The hex can read Open ground. Check the name in the caption.')
    right = ('Follow the account', 'After you sign, scroll down to Follow. Choose an unfinished stop '
             'to see its journey quote. You can visit the witnesses in any order.')
    for x, (head, body) in ((L, left), (L+291, right)):
        b.text(head, x, 704, 'Ser', 16.5, b.acc)
        b.para(body, x, 714, 261, z=13.1, lead=16.4)
    b.para('These labels mark every witness. On the cartridge, an unsigned witness has the ordinary terrain picture.',
           L, 789, U, z=11.2, lead=13.4, col=MUTED)


def arms(mask):
    for bit, dx, dy in ((1,0,-1), (2,1,0), (4,0,1), (8,-1,0)):
        if mask & bit:
            yield dx, dy


def stroke_ways(b, center, pitch, key, paint):
    c = b.c
    c.saveState()
    c.setLineCap(0)
    for col, weight in paint:
        c.setStrokeColor(hx(col))
        c.setLineWidth(weight)
        for lot in CITY['lots']:
            mask = lot[key]
            if not mask:
                continue
            x, t = center(lot['x'],lot['y'])
            # The small junction disc closes the inner corners of bent arms.
            b.dot(x,t,weight/2,col)
            for dx, dy in arms(mask):
                b.line(x,t,x+dx*pitch/2,t+dy*pitch/2,col,weight)
    c.restoreState()


def lot_sign(b, x, t, kind, tint):
    col = mix(tint, MUTED, .64)
    if kind == 'park':
        for u,v,s in ((-6,2,2.8),(-.5,-4,3.3),(5,3.5,3)):
            b.dot(x+u,t+v,s,mix(tint,'728054',.34),col,.48)
            b.line(x+u,t+v+s,x+u,t+v+s+1.8,col,.55)
    elif kind in ('terrace','guildhall','market','watch'):
        for left, top, w, h in {
            'terrace': ((-8,-4,7,8),(1,-4,7,8)),
            'guildhall': ((-8,-5,16,10),(-5,-8,10,3)),
            'market': ((-8,-4,5,8),(-2,-4,5,8),(4,-4,5,8)),
            'watch': ((-4,-5,8,10),(-2,-7,4,2)),
        }[kind]:
            b.rect(x+left,t+top,w,h,mix(tint,col,.14),col,.52)
            b.line(x+left,t+top+h/2,x+left+w,t+top+h/2,col,.44)
    elif kind == 'quay':
        for i in (-3,0,3):
            b.line(x-6,t+i,x+6,t+i,col,.5)


def city(b):
    pitch = 37
    left, top = 83.5, 177.5
    center = lambda x, y: (left + pitch*(x+.5), top+pitch*(y+.5))
    for x in range(13):
        label(b,str(x+1),center(x,0)[0],top-10)
    ward_rows = CITY['wardRows']
    for y in range(11):
        cy = center(0,y)[1]
        label(b,chr(65+y),left-14,cy+3.7)
        label(b,chr(65+y),left+13*pitch+14,cy+3.7)
    for lot in CITY['lots']:
        xx, yy = lot['x'], lot['y']
        x,t = center(xx,yy)
        tint = WARD_PAPER[lot['wardIndex']]
        b.rect(x-pitch/2,t-pitch/2,pitch,pitch,tint,SUBTLE_LINE,.42)
        lot_sign(b,x,t,lot['kind'],tint)

    stroke_ways(b,center,pitch,'waterMask',((WATER_EDGE,18), (WATER_FILL,14)))
    # The roads cross on top of the canal at both bridges and at the Exchange.
    stroke_ways(b,center,pitch,'roadMask',((ROAD_EDGE,9), (ROAD_FILL,6.2)))
    for y, row in enumerate(ward_rows):
        for x, ward in enumerate(row):
            xx, yy = left+x*pitch, top+y*pitch
            if x and row[x-1] != ward:
                b.line(xx,yy,xx,yy+pitch,'755b66',.77,[1.5,2.25])
            if y and ward_rows[y-1][x] != ward:
                b.line(xx,yy,xx+pitch,yy,'755b66',.77,[1.5,2.25])
    b.rect(left,top,pitch*13,pitch*11,None,RULE,.9)
    for bridge in CITY['bridgeLots']:
        x,t = center(bridge['x'],bridge['y'])
        for dt in (-5.2,5.2):
            b.line(x-11,t+dt,x+11,t+dt,OFFICE,1.35)
            b.dot(x-11,t+dt,1.65,OFFICE)
            b.dot(x+11,t+dt,1.65,OFFICE)
    for i, door in enumerate(DOORS,1):
        shop = door['type'] == 'workshop'
        number(b,i,*center(door['x'],door['y']),WORKSHOP if shop else OFFICE,shop,9.2)
    b.rule(L,603,R,RULE)
    for i, ward in enumerate(CITY['wards']):
        x = L + i*140
        b.rect(x,615,11,10,WARD_PAPER[i],RULE,.48)
        b.text(ward['name']+' ward',x+17,624,'Text',11.4,INK)
    b.line(L,642,L+14,642,ROAD_EDGE,6)
    b.line(L,642,L+14,642,ROAD_FILL,4.2)
    b.text('Street', L+20,646,'Text',11.6,INK)
    b.line(L+86,642,L+101,642,WATER_EDGE,6)
    b.line(L+86,642,L+101,642,WATER_FILL,4.2)
    b.text('Gilt Canal', L+107,646,'Text',11.6,INK)
    for y in (639.7,644.3):
        b.line(L+199,y,L+214,y,OFFICE,1.1)
    b.text('Veil Bridge C6   ·   Sable Bridge I6   ·   Covered crossing at F7',
           L+221,646,'Text',11.5,INK,maxw=U-221)
    b.line(L,660,R,660,RULE,.55)
    for i, door in enumerate(DOORS,1):
        col, row = divmod(i-1,3)
        x = L + 190 * col
        t = 680 + 29 * row
        shop = door['type'] == 'workshop'
        number(b,i,x+9,t,WORKSHOP if shop else OFFICE,shop)
        b.text(door['name'],x+25,t+4.1,'TextB',13,INK,maxw=125,fit=True)
        label(b, door['address'], x+172,t+4,'r',col=WORKSHOP if shop else OFFICE)
        b.line(x+25,t+13,x+172,t+13,SUBTLE_LINE,.45)
    b.para('Squares mark workshops. Circles mark public doors. In the Street directory, press A to find a door, then press A again to enter.',
           L, 761, U, z=12.3, lead=15, col=INK)
    b.para('Earlier in the game, the outer banks may still be marsh.',
           L, 793, U, z=11.2, lead=13.4, col=MUTED)


def draw(b, p):
    b.heading(p)
    {
        'region-reach-map': reach,
        'region-inquiry-map': inquiry,
        'region-city-map': city,
    }[p['id']](b)
    b.footer()


if __name__ == '__main__':
    plates = pages()
    for p in plates:
        p.update(section='The Reach', rn='VII', chap='region-reach-map',
                 sec='region', colour='285751')
    b = Printer(plates, OUT/'cartography.pdf')
    for i, p in enumerate(plates, 1):
        b.start(p, i, level=0)
        draw(b, p)
        b.finish()
    b.save()
    assert not b.errors, b.errors
