"""Illustrated mine reference plates for the Undertaking guide."""
from press import (
    BRASS, CHALK, DEEP, FAINT, GOLD, HM, INK, L, MINT, MUTED, NIGHT,
    OUT, PINE, R, U, Image, Printer,
)
from plates import callout

ASSETS = OUT / 'mineral-assets'
PLATES = [
    ('lenses', 'One cell through two lenses',
     'Use 1× to survey the mine. Switch to 3× to inspect a worker, rail or rock cell.',
     'Field > A+B', 'The two lenses'),
    ('gauges', 'The eight field gauges',
     'Check the gauges for a stalled mine. Open MINE STATUS for details.',
     'MINE COMMAND > MINE STATUS', 'Field instruments'),
    ('strata', 'A surveyor’s rock cabinet',
     'Check the rock type before cutting a new route. Use INFO to confirm water or hard rock.',
     'Field > A > INFO', 'The survey cabinet'),
    ('glints', 'Inspect a flashing seam',
     'Rare ore flashes while stock remains. Water also moves. Put the reticle on the cell, press A, then choose INFO.',
     'Field > A > INFO', 'Seam specimens'),
    ('transit', 'Four stages of ore transport',
     'Follow ore from the drill to the truck. Use MINE READINGS to find where it stops.',
     'MINE COMMAND > MINE STATUS > MINE READINGS', 'Ore in transit'),
    ('machines', 'Recognise the working machinery',
     'Identify the machine by its shape. Check the pad, steam and staffing it needs.',
     'Field > A > INFO', 'Machines and tracks'),
    ('stations', 'Check whether a station is staffed',
     'A stool marks a vacant station. At 3×, look for the assigned hand beside the machine.',
     'Hands, rigs and coal > Stations', 'The crew register'),
    ('bestiary', 'The seven creatures below',
     'Identify each creature by its outline. Check its damage and target to decide where to place a turret.',
     '', 'Mine bestiary'),
    ('braces', 'A giant in the act of bracing',
     'Watch for the bracing pose. A shot during the eight-tick brace can stop a giant from shoving the cart.',
     'Field > A+B', 'Mine bestiary'),
]


def pages():
    return [
        dict(id='mine-' + key, kind='mineral', title=title, deck=deck, route=route, sub=sub)
        for key, title, deck, route, sub in PLATES
    ]


def crop(name):
    return ASSETS / (name + '.png')


def make_crops():
    ASSETS.mkdir(parents=True, exist_ok=True)
    with Image.open(HM / 'supplemental/mine-overview.png') as src:
        src.crop((0, 128, 160, 144)).save(crop('gauges'))
        for i in range(8):
            x, y = 40 * (i % 4), 128 + 8 * (i // 4)
            src.crop((x, y, x + 40, y + 8)).save(crop('gauge-' + str(i)))
    with Image.open(HM / 'scenes/mine-current/crowded-towers.png') as src:
        src.crop((20, 31, 143, 80)).save(crop('dense-watch'))


def line_label(b, label, top, x=L, right=R):
    b.cap(label, x, top, 10.25, sp=1.25)
    b.line(x, top + 7, right, top + 7, BRASS, .62)


def paragraph(b, s, x, t, w, z=13.35, lead=16.2, col=INK, limit=None):
    y = b.para(s, x, t, w, 'Text', z, lead, col)
    if limit is not None and y > limit + .1:
        b.fail('mineral text height', s[:55], y, limit)
    return y


def label(b, s, x, y, col=None, a='l', w=None):
    b.text(s, x, y, 'Ser', 16.5, col or b.acc, a, maxw=w)


def specimen(b, art, x, t, box, fill=NIGHT):
    from press import dims
    iw, ih = dims(art)
    z = min(box / iw, box / ih)
    b.rect(x, t, box, box, fill, BRASS, .62)
    b.pic(art, x + (box - iw * z) / 2, t + (box - ih * z) / 2, iw * z)


def numeral(b, n, x, t, dark=False):
    b.dot(x, t, 9.2, DEEP if dark else b.acc, GOLD if dark else None, 1.15)
    b.text(str(n), x, t + 3.5, 'Bold', 10.1, CHALK, 'c')


def arrow(b, x, y, u, v, col=BRASS, sw=1.3):
    from math import atan2, cos, sin
    a = atan2(v - y, u - x)
    b.line(x, y, u, v, col, sw)
    b.poly([
        (u - 7 * cos(a) - 3.6 * sin(a), v - 7 * sin(a) + 3.6 * cos(a)),
        (u, v),
        (u - 7 * cos(a) + 3.6 * sin(a), v - 7 * sin(a) - 3.6 * cos(a)),
    ], None, col, sw, False)


def finish(b, jump, tip=None, note='Field note'):
    if tip:
        b.note(tip, top=735, bottom=784, label=note)
    b.jump(jump[0], jump[1], L, 794, U)
    b.footer()


def lenses(b):
    w, t = 260, 193
    series = [
        (L + 3, '1× overview', 'mine-gallery-1x',
         ((76, 84, 9, 8, 63, 82), (84, 66, 8, 17, 99, 72), (88, 65, 16, 8, 113, 58))),
        (R - 3 - w, '3× detail', 'mine-gallery-3x',
         ((84, 68, 23, 23, 64, 68), (105, 69, 23, 23, 128, 66), (130, 21, 20, 15, 132, 39))),
    ]
    for x, title, screen, marks in series:
        label(b, title, x, 177)
        b.frame('supplemental/' + screen, x, t, w, 3)
        for i, (cx, cy, aw, ah, tx, ty) in enumerate(marks, 1):
            z = w / 160
            callout(b, x + (cx - aw / 2) * z, t + (cy - ah / 2) * z, aw * z, ah * z, MINT, .9)
            xx, yy = x + tx * z, t + ty * z
            span = max(abs(tx - cx) / (aw / 2), abs(ty - cy) / (ah / 2))
            end_x = x + (cx + (tx - cx) / span) * z
            end_y = t + (cy + (ty - cy) / span) * z
            b.line(xx, yy, end_x, end_y, DEEP, 2.35)
            b.line(xx, yy, end_x, end_y, MINT, .9)
            numeral(b, i, xx, yy, True)
    entries = [
        ('Same chosen cell', 'The reticle brackets the same rock one column west of the shaft at depth 10. The larger square spans one cell at 3×.'),
        ('One continuous shaft', 'Find the blue shaft at 1×. At 3×, follow its uprights and cable to see the cage route.'),
        ('One shared working row', 'Look for rail beside the shaft in the right-hand gallery. At 3× you can see the rail and machine on the same pad.'),
    ]
    for i, (head, body) in enumerate(entries):
        y = 459 + i * 76
        b.line(L, y, R, y, FAINT, .5)
        numeral(b, i + 1, L + 11, y + 21)
        label(b, head, L + 31, y + 26)
        paragraph(b, body, L + 31, y + 33, U - 52, limit=y + 74)
    paragraph(b, 'Both views keep the same gauges. One firing tick passes between these two views, so the fuel reading falls from 14 to 13.',
              L, 696, U, 12.6, 15.35)
    finish(b, ('Inspect the field', 'mine-command'),
           'Press A and B together to change lens. Release both buttons before changing again. Start pauses the shift so you can study a busy scene.',
           'Lens controls')


def gauges(b):
    strip = crop('gauges')
    b.frame(strip, L + 5, 173, U - 10, 5)
    entries = [
        ('Pit cash', '76 in the till. Use the pit’s accounts to read the arrears and the balance available for works.'),
        ('Ore extracted', '48 units cut so far. Use Ore sold in ACCOUNTS to see what has reached market.'),
        ('Crew activity', '1 means the crew is active. Read the Stations register for the hand at each individual post.'),
        ('Threats', '0 creatures in the field. When danger is present an exclamation mark appears beside the skull.'),
        ('Steam', '8/6 means eight steam supplied for six requested. Check again when the cage and the watch are moving.'),
        ('Firing ticks', '15 ticks of the lit charge remain. Read the bunker separately to count the sacks in store.'),
        ('Reticle depth', '4 is the chosen cell’s depth. Follow this figure when matching a survey’s DRILL ROW.'),
        ('Truck load', '0/8 means the docked or returning truck has no load against a capacity of eight.'),
    ]
    for i, (head, body) in enumerate(entries):
        row, col = divmod(i, 2)
        x = L + col * 286
        y = 253 + row * 93
        b.pic(crop('gauge-' + str(i)), x, y + 5, 85)
        label(b, head, x + 96, y + 19, w=178)
        paragraph(b, body, x, y + 29, 263, 13.1, 15.45, limit=y + 83)
    line_label(b, 'When an exclamation mark appears', 640)
    b.frame('@show-WARNINGS', L + 5, 673, 201, 4)
    paragraph(b, 'At the till it signals arrears. Beside the skull it signals a live threat. Open ACCOUNTS for money and MINE READINGS for the wave.',
              L + 230, 664, U - 230, limit=724)
    finish(b, ('Open the mine books', 'mine-readings'),
           'The same strip stays beneath either lens. Press Select in the field to find the three tabs of MINE STATUS.',
           'From the field')


def strata(b):
    items = [
        ('field-SHALE_A', 'Shale', 'Look for broken diagonal strokes on a dark ground.'),
        ('field-SLATE_B', 'Slate', 'Look for compact slanting marks set in parallel.'),
        ('field-BEDDING_C', 'Bedded rock', 'Broad folds mark layers of ordinary rock. Inspect before you dig.'),
        ('HOURS_HARD', 'Hard rock', 'Close-packed, crossing bands mark a face you cannot cut.'),
        ('HOURS_WATER_1', 'Aquifer', 'Horizontal streaks move across the cell. Research Drainage I before cutting here.'),
        ('HOURS_CAVERN', 'Natural cavern', 'Broken edges enclose a dark open pad. Light it as you advance.'),
        ('field-GALLERY_FLOOR_LIT', 'Lit gallery floor', 'A continuous ledge marks an open cell. Lay a rail for a wagon here.'),
        ('field-GALLERY_LAMP', 'Lamp', 'A square light hangs under the roof and makes the fitted floor easier to read.'),
        ('field-AIR_STRUT', 'Open support', 'A timber upright gives an open span a straight edge against the rock.'),
    ]
    line_label(b, 'Rock and workings at 3×', 170)
    for i, (art, title, body) in enumerate(items):
        row, col = divmod(i, 3)
        x = L + col * 193
        y = 193 + row * 181
        specimen(b, '@' + art, x + 43, y, 88)
        label(b, title, x + 87, y + 111, a='c', w=174)
        b.para(body, x, y + 121, 174, 'Text', 13.0, 15.2, INK, 'c')
        b.line(x, y + 166, x + 174, y + 166, FAINT, .48)
    finish(b, ('Survey a working row', 'mine-geology'),
           'Press A on the cell, then choose INFO. AQUIFER identifies water. Check another row if the current cut is blocked.',
           'At the face')


def glints(b):
    for i, (name, key, body) in enumerate([
        ('Cleavable Copper', 'COPPER', 'The highlight moves along the crack. A heavy drill cuts four units at a time.'),
        ('Foxfire', 'FOXFIRE', 'The green highlight moves across the crystal. Use a heavy drill and allow two extra ticks per cut.'),
    ]):
        t = 172 + 154 * i
        line_label(b, name, t)
        glint_boxes = ((0, 0, 0, 0), (11, 8, 6, 5), (7, 11, 7, 5)) if i == 0 else (
            (0, 0, 0, 0), (9, 1, 6, 5), (10, 4, 7, 5))
        for j in range(3):
            x = L + 8 + j * 90
            face = '@HOURS_' + key + '_' + str(j)
            specimen(b, face, x, t + 21, 65)
            b.pic(face + '-small', x + 23, t + 92, 19)
            ax, ay, aw, ah = glint_boxes[j]
            if aw:
                px = 65 / 24
                callout(b, x + ax * px, t + 21 + ay * px, aw * px, ah * px, GOLD, .75)
        b.cap('3×', L + 277, t + 58, 10.2, sp=.55)
        b.cap('1×', L + 277, t + 106, 10.2, sp=.55)
        paragraph(b, body, L + 329, t + 23, U - 329, limit=t + 97)
        b.cap('Successive views', L + 139, t + 127, 9.1, BRASS, 'c', sp=1.05)
    line_label(b, 'Other seams at 3×', 478)
    for i, (art, title, detail, desc) in enumerate([
        ('field-IRONSTONE_A', 'Ironstone', 'Grade 1 · $5', 'Pale grains on a dark seam. Ordinary drill or heavy drill.'),
        ('field-COPPER_B', 'Copper ore', 'Grade 2 · $8', 'Copper-coloured grains. Work with a heavy drill.'),
        ('field-VIOLET_ORE', 'Violet ore', 'Grade 3 · $12', 'Green edges around a violet face. Work with a heavy drill.'),
        ('HOURS_COAL', 'Coal', 'Fuel for the bunker', 'Dark glassy ribbon. Ordinary drill or heavy drill.'),
    ]):
        x = L + i * 143
        specimen(b, '@' + art, x + 22, 504, 86)
        label(b, title, x + 65, 613, a='c', w=132)
        b.text(detail, x + 65, 632, 'Demi', 11.1, MUTED, 'c', maxw=132)
        b.para(desc, x + 2, 642, 127, 'Text', 12.6, 15, INK, 'c')
    finish(b, ('Compare seam yields and drill requirements', 'mine-minerals'),
           'In ORE SURVEY, LEFT is the quantity remaining and $/ORE is the unit price. DRILL ROW is exactly one cell above the seam. Put the drill on that row.',
           'Read ORE SURVEY')


def transit(b):
    stages = [
        ('preview-CART', 'Wagon', 'From drill to shaft',
         'The load starts at the inward pad beside the drill. The wagon stays on the lower rail lane, even where a drill occupies the same pad.'),
        ('preview-CAGE', 'Cage', 'From shaft to surface',
         'Watch the cable and cage marker in the shaft. At the surface, coal goes to the bunker. Ore waits for the crane.'),
        ('crane3', 'Crane', 'From cage to truck',
         'Look for a load at the hook and a truck beside the crane. The crane waits if the receiving space is full or holds a different grade.'),
        ('preview-TRUCK', 'Truck', 'From the pit to market',
         'The truck leaves when full or after the loading wait. The pit receives cash on sale. Read ACCOUNTS for the sale and pit cash.'),
    ]
    x0, y0 = L + 22, 201
    b.rect(L, 157, U, 225, DEEP, BRASS, .75)
    b.cap('At the surface', L + 18, 179, 9.7, GOLD, sp=1.2)
    b.cap('In the gallery', L + 19, 369, 9.7, GOLD, sp=1.2)
    points = [(x0 + 25, 285), (x0 + 162, y0), (x0 + 314, y0), (x0 + 447, y0)]
    a, z = points[0], points[1]
    for yy in [a[1] + 28, a[1] + 34]:
        b.line(a[0] + 37, yy, z[0] + 36, yy, BRASS, 1.05)
    for xx in [z[0] + 29, z[0] + 43]:
        b.line(xx, z[1] + 48, xx, a[1] + 36, BRASS, .95)
    arrow(b, a[0] + 83, a[1] + 20, z[0] + 13, a[1] + 20, GOLD)
    arrow(b, z[0] + 54, a[1] + 3, z[0] + 54, z[1] + 70, GOLD)
    arrow(b, z[0] + 81, z[1] + 38, points[2][0] - 9, z[1] + 38, GOLD)
    arrow(b, points[2][0] + 81, z[1] + 38, points[3][0] - 9, z[1] + 38, GOLD)
    for i, ((art, title, _, _), (x, y)) in enumerate(zip(stages, points), 1):
        specimen(b, '@' + art, x, y, 70)
        numeral(b, i, x + 1, y + 1, True)
        b.text(title, x + 35, y - 10, 'Ser', 14.4, CHALK, 'c')
    for i, (_, title, sub, body) in enumerate(stages):
        x = L + i % 2 * 286
        y = 402 + i // 2 * 146
        b.line(x, y, x + 274, y, FAINT, .55)
        numeral(b, i + 1, x + 11, y + 22)
        label(b, title, x + 28, y + 27)
        b.cap(sub, x, y + 49, 9.7, MUTED, sp=.85)
        paragraph(b, body, x, y + 58, 261, limit=y + 138)
    finish(b, ('Work out where the load is waiting', 'mine-freight'),
           'If the wagon reaches the shaft but the load stays below, inspect the cage, then the crane. Both need steam to carry the goods onward.',
           'Watch the load')


def machines(b):
    entries = [
        ('staff-17', 'Drill', '2 steam', 'The brass rig cuts ironstone and coal. The hand stands in the recess to its right in this view.'),
        ('staff-21', 'Heavy drill', '3 steam', 'The broad green-edged rig works richer ore as well as ironstone and coal. The cut size depends on the seam.'),
        ('staff-26', 'Turret', '2 steam', 'The red turret raises its barrel to aim. Place it where it can cover the approach from the shaft.'),
        ('staff-30', 'Arc turret', '3 steam', 'The arc turret has a green head. Reserve the lit pad farther from the shaft for its capacitor.'),
    ]
    line_label(b, 'Staffed on ordinary rail', 177)
    for i, (art, name, steam, desc) in enumerate(entries):
        x = L + 285 * (i % 2)
        t = 196 + 170 * (i // 2)
        specimen(b, '@' + art, x, t, 90)
        label(b, name, x + 104, t + 17, w=168)
        b.cap(steam, x + 104, t + 36, 10.25, MUTED, sp=.75)
        paragraph(b, desc, x + 104, t + 44, 166, 12.7, 15.15, limit=t + 133)
        b.line(x, t + 140, x + 272, t + 140, FAINT, .55)
    line_label(b, 'The lower lane', 532)
    for i, (art, name, desc) in enumerate([
        ('field-RAIL_LIT', 'Ordinary rail', 'Find the straight rail and bright sleepers on the lower edge of the working pad.'),
        ('field-RAIL_FAST_LIT', 'Fast rail', 'Look for the metal plates between the sleepers. Upgrade one existing rail pad at a time.'),
    ]):
        x = L + i * 285
        specimen(b, '@' + art, x, 558, 74)
        label(b, name, x + 87, 575, w=183)
        paragraph(b, desc, x + 87, 584, 175, 13.1, 15.7, limit=663)
    finish(b, ('Check the fitting and its place', 'mine-fittings'),
           'Lay rail on the pad next to the drill, towards the shaft. The cart stops there to load ore.',
           'Leave a berth')


def stations(b):
    line_label(b, 'Vacant and posted at 3×', 177)
    for col, (name, keys, side) in enumerate([
        ('Drill', ('site-16', 'staff-16'), 'Right recess'),
        ('Turret', ('site-24', 'staff-24'), 'Left recess'),
    ]):
        x = L + col * 288
        label(b, name, x, 205)
        for j, key in enumerate(keys):
            xx = x + 12 + 130 * j
            specimen(b, '@' + key, xx, 221, 86)
            where = 57 if col == 0 else 0
            callout(b, xx + where + .7, 221.5, 27.5, 56.1, MINT, .85)
            sx = xx + (95 if col == 0 else -9)
            ux = xx + (74 if col == 0 else 10)
            uy = 221 + (10 if j == 0 else 8) * 86 / 24
            arrow(b, sx, uy - 12, ux, uy, MINT, 1.05)
            b.cap('Vacant' if j == 0 else 'Posted', xx + 43, 330, 9.8, MUTED, 'c', sp=.95)
        b.text(side, x + 120, 353, 'It', 13, b.acc, 'c')
    line_label(b, 'A turret raises its barrel', 381)
    for i, (art, desc) in enumerate([
        ('staff-25', 'Rising'), ('staff-26', 'Raised'), ('staff-27', 'Firing'),
    ]):
        x = L + 105 + i * 128
        specimen(b, '@' + art, x, 405, 66)
        b.cap(desc, x + 33, 489, 9.5, MUTED, 'c', sp=1)
    line_label(b, 'Check posts in a crowded gallery', 538)
    pic = crop('dense-watch')
    b.frame(pic, L + 4, 561, 307, 4)
    paragraph(b, 'Consecutive towers share one rail line. Each figure or stool belongs to just one tower. In Stations, match the post by column and depth, then read Posted or Vacant.',
              L + 333, 558, U - 333, limit=665)
    paragraph(b, 'The lower lane stays visible even as a cart crosses a machine pad.',
              L, 694, U, 12.8, 15.6)
    finish(b, ('Hire and post a hand', 'mine-payroll'),
           'If a sound, staffed turret does not fire, open INFO. Check steam and whether a live target is in range.',
           'Quiet turret')


def bestiary(b):
    items = [
        ('preview-FUNGUS', 'Fungus', '6 HP · hit 2', 'A bright cap on two small feet. The first wave starts at the shaft foot. Put the watch where it can cover the entry.'),
        ('preview-VINE', 'Vine', '5 HP · hit 1', 'A high green loop on a thin stalk. This quick approach gives a short firing window. Cover it from a distance.'),
        ('preview-OOZE', 'Ooze', '12 HP · hit 4', 'A low blue body with a bright eye. Its slow approach gives time for more shots. Keep it away from machinery.'),
        ('GIANT_FUNGUS_0', 'Giant Fungus', '13 HP · hit 3', 'A wide red cap over jointed roots. Watch for the dip and forward lean before the one-cell shove.'),
        ('BELL_MITE_0', 'Bell mite', '4 HP · hit 1', 'A small brass bell on pointed legs. It goes after moving carts and can brake a wagon for twelve ticks.'),
        ('GIANT_OOZE_0', 'Giant Ooze', '19 HP · hit 5', 'A crest rolls above the broad blue skirt. It can push the target up to two cells.'),
        ('FLINTBACK_0', 'Flintback', '9 HP · hit 3', 'Pale spikes above a dark shell. It seeks the nearest intact tower. Check staffing and steam at the target turret.'),
    ]
    for i, (art, name, power, body) in enumerate(items):
        y = 157 + i * 79
        b.line(L, y, R, y, FAINT, .55)
        specimen(b, '@' + art, L + 5, y + 8, 63)
        label(b, name, L + 82, y + 28, w=153)
        b.cap(power, L + 82, y + 48, 10.1, MUTED, sp=.88)
        paragraph(b, body, L + 232, y + 15, U - 233, 13.15, 15.85, limit=y + 76)
    finish(b, ('Work through the first waves', 'mine-creatures'),
           'Vine and Ooze can exchange places in the opening sequence. A small creature or a moving cart can trigger a giant’s brace.',
           'Wave order')


def braces(b):
    for i, (art, title, desc) in enumerate([
        ('GIANT_FUNGUS', 'Giant Fungus', 'The broad cap dips and leans into the next cell. It moves the target one cell if the next cell is clear.'),
        ('GIANT_OOZE', 'Giant Ooze', 'The crest flicks forward above the eye. It can push the target up to two cells. A blocked cell stops the shove.'),
    ]):
        top = 166 + 173 * i
        line_label(b, title, top)
        for j, (pose, labeltext) in enumerate([(0, 'Walking'), (2, 'Bracing')]):
            x = L + 9 + j * 134
            specimen(b, '@' + art + '_' + str(pose), x, top + 22, 106)
            b.cap(labeltext, x + 53, top + 147, 10, MUTED, 'c', sp=1)
            if pose == 2:
                callout(b, x + 46, top + 28, 58, 48, MINT, 1.0)
        arrow(b, L + 119, top + 68, L + 136, top + 68)
        paragraph(b, desc, L + 286, top + 34, U - 286, 13.75, 17.3, limit=top + 113)
    line_label(b, 'A shove along connected rail', 524)
    y, x0, bw = 552, L + 35, 118
    for i in range(4):
        x = x0 + i * bw
        b.rect(x, y, bw, 81, DEEP, BRASS, .45)
        b.line(x, y + 65, x + bw, y + 65, BRASS, 1.35)
        b.line(x, y + 71, x + bw, y + 71, BRASS, 1.15)
        for xx in range(5, bw, 14):
            b.line(x + xx, y + 64, x + xx - 2, y + 74, BRASS, .52)
    b.pic('@GIANT_OOZE_1', x0 + 25, y + 4, 68)
    b.pic('@preview-CART', x0 + bw + 29, y + 12, 59)
    arrow(b, x0 + 1.7 * bw, y + 32, x0 + 2.61 * bw, y + 32, MINT)
    arrow(b, x0 + 2.63 * bw, y + 32, x0 + 3.61 * bw, y + 32, MINT)
    for i, head in enumerate(['Giant', 'Moving wagon', 'First landing', 'Second landing']):
        b.cap(head, x0 + (i + .5) * bw, 652, 9.35, MUTED, 'c', maxw=113, sp=.67)
    paragraph(b, 'A blocked landing ends the shove. A moved wagon keeps its cargo and pauses for eight ticks before hauling resumes.',
              L, 673, U, 13.5, 16.3, limit=723)
    finish(b, ('Read the cavern watch account', 'mine-giants'),
           'Watch the tower as the giant’s outline changes. A hit during the brace can hold the wagon in its original cell.',
           'Interrupt it')


PLATE_DRAW = dict(
    lenses=lenses, gauges=gauges, strata=strata, glints=glints, transit=transit,
    machines=machines, stations=stations, bestiary=bestiary, braces=braces,
)


def draw(b, p):
    b.heading(p)
    PLATE_DRAW[p['id'].removeprefix('mine-')](b)


if __name__ == '__main__':
    make_crops()
    sample = pages()
    printer = Printer(sample, OUT / 'mineral.pdf')
    for n, p in enumerate(sample, 1):
        p.update(section='The workings', rn='III', sec='mine', colour=PINE)
        printer.start(p, n, level=0)
        draw(printer, p)
        printer.finish()
    printer.save()
