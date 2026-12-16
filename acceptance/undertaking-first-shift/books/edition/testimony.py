"""Illustrated testimony, relic and appeal registers for Undertaking."""
from press import (
    BRASS, FAINT, INK, L, M, MUTED, OUT, PAPER, PINE, R, U, WINE,
    Printer, data, mix, roman,
)
from front import panel_art
from lessons import block

DOCKET = data('docket')
CASES = {row['id']: row for row in DOCKET['cases']}
CASE_PAGES = {row['id']: row for row in data('cases')}
SUMMIT_PAGES = {row['id']: row for row in data('summit')}

GODS = {
    'bell': {
        'title': 'The Bell Below',
        'deck': 'Look for bronze that remembers a name, and a toll that sounds from beneath the listener.',
        'art': '@bell',
        'ore': 'Cinder',
        'omen': 'Every bell in Saint Orra strikes once. The echo stays under your feet.',
        'cue': 'On Corda’s Ferry receipt the buttons toll in pairs. At Strix’s dial the hands point to a bell. Read the last sign after filing or taking a private bargain. The trace follows the Sleeper on your deed.',
        'motive': ('The keeper of the death roll', 'The Bell seems to demand that the town count the people it lives by. In The Last Name the pipe asks who bought the dead man’s hour and whose hour was sold. Seal the Bell and you spend every night tolling for those on the roll.'),
        'rites': [
            ('Sealing the Bell', 'Glass, Coil, Seal', 'The second trial carries the highest unwarded harm.'),
            ('Crowning the Bell', 'Tonic, Cinder, Seal', 'If it takes the Queen’s chair, the crown becomes coin.'),
            ('Opening its gate', 'Cinder, Ichor, Seal', 'The Bell stamps your face on the town’s money.'),
        ],
        'case': 'cases-last-name',
    },
    'stag': {
        'title': 'The Hollow Stag',
        'deck': 'A hoofprint in the works can mark the line of a right of way older than the railway.',
        'art': '@stag',
        'ore': 'Salt',
        'omen': 'Antlers cover the viaduct. Your father’s wedding ring hangs in the velvet.',
        'cue': 'Look for velvet on Corda’s Ferry cuffs or branching wheels at Strix’s dial. At Droz’s Viaduct, the arches sprout antlers. Any of these receipts points to the same Sleeper, well before the waking portrait.',
        'motive': ('The claimant of the old roads', 'The Stag seems to hold the House to rights of passage it signed away. A cow’s gate becomes a dispute over a country’s roads. In The Hungry Mile a fenced drove road feeds the railway itself. The final bargain still governs where the herd may go.'),
        'rites': [
            ('Sealing the Stag', 'Coil, Glass, Seal', 'Check Coil first. The opening charge is the fiercest.'),
            ('Crowning the Stag', 'Tonic, Salt, Seal', 'If it takes the Bell’s chair, it takes the city bells as rent.'),
            ('Opening its gate', 'Salt, Ichor, Seal', 'Your antlers outgrow the die that strikes the new penny.'),
        ],
        'case': 'cases-road-witness',
    },
    'moth': {
        'title': 'The Moth Queen',
        'deck': 'Watch the silk, the glass and the faces of workers whose wages travel from one life to another.',
        'art': '@moth',
        'ore': 'Ichor',
        'omen': 'The snow stirs. A wing brushes the sun and every lamp goes out.',
        'cue': 'A wing appears in the hems on Corda’s Ferry receipt. At Vey’s Plates, a veil of scales falls. At Strix’s dial, a wing covers the clock. The receipt shows its sign whether you take the private terms or file.',
        'motive': ('The patron of borrowed lives', 'The Queen seems to regard a face or a body as a thing that can be lent for work. Ada’s lamp earned her a hundred borrowed hands. The favour kept her trade alive at the cost of her own rest. Seal the Queen and you inherit a century of unpaid wages.'),
        'rites': [
            ('Sealing the Queen', 'Glass, Coil, Seal', 'The Seal answers her hardest unwarded trial.'),
            ('Crowning the Queen', 'Tonic, Ichor, Seal', 'If she takes the Stag’s chair, she wears his hide.'),
            ('Opening her gate', 'Ichor, Ichor, Seal', 'Set aside two Ichor to pay both opening tributes.'),
        ],
        'case': 'cases-adas-face',
    },
}

CASEBOOK = {
    'bell': (
        'The Bell register',
        'Follow the missing hours from Corda’s crossing to the death roll and the clapper that helps seal Mount Orra.',
        '@dock',
        'Read two files together',
        'After salting the stubs in The Six Coats, you can take Strix’s timebook. Keep the Still Clock for a visit to Ash Chapel during the crisis.',
    ),
    'stag': (
        'The Stag register',
        'The rights of a cow, a widow and a drowned road lead to an heirloom for the crowning rite.',
        '@express',
        'Trace the rights of passage',
        'Each new case in this run of six begins with a verdict in the one above it. Look ahead for leases, a patent and a ward vote.',
    ),
    'moth': (
        'The Moth register',
        'Follow the chain of borrowed faces to the two verdicts that let Ada’s likeness rise from the glass.',
        '@mill',
        'Divide the investigation',
        'After A Full Bobbin, pursue The Lamp Ward and Stock in Transit together. Ada’s first hearing needs the ward verdict and her likeness needs the freight verdict.',
    ),
    'petitions': (
        'The petitions register',
        'Begin with wages, fares, a death bill or two burial claims, then trace the signatures that tie them together.',
        '@chapel',
        'Begin on two fronts',
        'Read Rill’s dues early to admit Mara’s appeal. Later, pursue Tomas’s census before you ask the court to hear both burial claims.',
    ),
}

# Each line names a gate, with a link to an earlier case where appropriate.
GATES = {
    'six-coats': [('Open from the start.', None)],
    'strix': [('The Six Coats, testimony 2', 'six-coats')],
    'days-red': [('Strix’s Spare Hour, testimony 3', 'strix')],
    'dead-quorum': [('A Day’s Red, testimony 2', 'days-red')],
    'hush-pipe': [('The Dead Quorum verdict', 'dead-quorum')],
    'last-name': [('The Hush Pipe, testimony 3', 'hush-pipe')],
    'one-cow': [('Open from the start.', None)],
    'widows-hound': [('A Gate for One Cow verdict', 'one-cow')],
    'droz': [('The Widow’s Hound verdict', 'widows-hound'), ('Lease the pit named on the lamp’s terms.', None)],
    'drowned-lane': [('Droz’s Third Signal verdict', 'droz'), ('Drainage I to sound the sluice.', None)],
    'hungry-mile': [('The Drowned Lane verdict', 'drowned-lane'), ('Commissioned line or active freight order to salt the wagon.', None)],
    'road-witness': [('The Hungry Mile verdict', 'hungry-mile'), ('One live ward vote for testimony 3.', None)],
    'second-sitting': [('Open from the start.', None)],
    'full-bobbin': [('The Second Sitting verdict', 'second-sitting')],
    'second-census': [('The Second Sitting verdict', 'second-sitting'), ('The Six Coats verdict for testimony 2.', 'six-coats')],
    'lamp-ward': [('The Second Sitting verdict', 'second-sitting'), ('A Full Bobbin verdict for testimony 3.', 'full-bobbin')],
    'stock-in-transit': [('A Full Bobbin verdict', 'full-bobbin')],
    'adas-face': [('The Lamp Ward verdict', 'lamp-ward'), ('Stock in Transit verdict for testimony 2.', 'stock-in-transit')],
    'bread': [('Open from the start.', None)],
    'standing-fare': [('Open from the start.', None)],
    'dust-register': [('Open from the start.', None)],
    'bare-rock': [('Bread on the Tally verdict for testimony 2.', 'bread'), ('Seal Court standing 42 to contest.', None)],
    'pledged-pew': [('Opens from the start.', None), ('The Second Census verdict for the public ruling.', 'second-census')],
    'weight-of-name': [('Two pit titles to weigh samples.', None), ('Act 2 needs Standing Fare', 'standing-fare'), ('Act 3 needs Pledged Pew', 'pledged-pew'), ('A Day’s Red verdict for court.', 'days-red')],
}

PRIVILEGES = {
    'dead-quorum': 'Automatic at election. Up to $12 off surety for the first verdict or $8 for the second.',
    'last-name': 'At the start of sealing, gain 3 resolve for the first verdict or 2 for the second.',
    'road-witness': 'At the start of crowning, gain 3 resolve for the first verdict or 2 for the second.',
    'adas-face': 'At the start of opening the gate, gain 3 resolve for the first verdict or 2 for the second.',
    'stock-in-transit': 'Reopen the spent Physic seal. Tonic demand rises to at least 3.',
}

PETITIONERS = {
    'bakers-warrant': ('Nella Venn', 'bread', 'six-coats'),
    'face-custody': ('Mara', 'second-sitting', 'pledged-pew'),
    'blank-keys': ('Eda Price', 'dead-quorum', 'bare-rock'),
    'gaolers-milk': ('Mrs Peel', 'one-cow', 'standing-fare'),
    'snow-watch': ('Otta Vale', 'strix', 'dust-register'),
    'sluice-boundary': ('Sima Reed', 'drowned-lane', 'weight-of-name'),
    'van-shelf': ('Miss Finch', 'stock-in-transit', 'droz'),
    'beds-mist': ('Dr Moss', 'dust-register', 'hush-pipe'),
}

HEARINGS = {
    'gaols': ('At the two gaols', 'Open all four gaol hearings from Saint Orra. Match the principal verdict and supporting testimony before you choose a sentence.', '@paper'),
    'heights': ('At Upper Survey House', 'Prepare as many of the four hearings as you can before travelling to Mount Orra. The Survey House opens before the election.', '@peak'),
}


def pages():
    result = []
    for kind, collection, prefix, suffix, route, sub in (
        ('case', CASEBOOK, 'cases', 'register', 'Select > Deed > Casebook & relics', 'Case directory'),
        ('appeal', HEARINGS, 'cases', 'register', 'Select > Deed > Court of Appeal', 'Appeal directory'),
        ('god', GODS, 'summit', 'portrait', 'Deed > The three paths', 'Portraits of the Sleepers'),
    ):
        for key, entry in collection.items():
            title, deck = (entry['title'], entry['deck']) if kind == 'god' else entry[:2]
            result.append({
                'id': f'{prefix}-{key}-{suffix}', 'kind': 'testimony', 'title': title,
                'deck': deck, 'route': route, 'sub': sub, 'subject': (kind, key),
            })
    return result


def inline_link(b, label, pid, x, y, size=12.0, font='Ser', colour=None, maxw=None):
    actual = b.text(label, x, y, font, size, colour or b.acc, maxw=maxw)
    b.link(x, y-size, actual, size+3, pid)
    return actual


def jump_pair(b, pairs, y):
    gap = 28
    cell = (U-gap)/2
    b.rule(L, y-10, R, FAINT, False)
    for i, (pid, label) in enumerate(pairs):
        b.jump(label, pid, L+i*(cell+gap), y, cell, size=12.6)


def draw_god(b, p, key):
    god = GODS[key]
    y = b.heading(p)
    art_end = panel_art(b, god['art'], L+4, max(y+12, 154), U-8)
    y = art_end+19
    b.cap('At the waking', L, y+2, 10.2, b.acc, sp=1.1)
    b.text(god['omen'], L+112, y+2, 'TextI', 13.7, INK, maxw=U-112, fit=True)
    col = (U-28)/2
    top = y+28
    end_l = block(b, ('A sign in the country', god['cue']), L, top, col, 14.0, lead=17)
    end_r = block(b, god['motive'], R-col, top, col, 14.0, lead=17)
    y = max(end_l, end_r)+19
    b.rule(L, y, R, FAINT, False)
    b.pic('@preview-'+god['ore'].upper(), L+3, y+8, 27)
    b.cap('Favoured ore', L+41, y+24, 9.8, b.acc, sp=1.05)
    b.text(god['ore'], L+146, y+25, 'Ser', 15.6, INK)
    b.cap('Three tributes in order', R, y+24, 9.8, b.acc, a='r', sp=1.05)
    y += 44
    for i, (rite, goods, consequence) in enumerate(god['rites']):
        row_y = y+36*i
        b.line(L, row_y-9, R, row_y-9, FAINT, .42)
        b.text(rite, L, row_y+4, 'Ser', 14.6, b.acc, maxw=152)
        b.text(goods, L+156, row_y+4, 'Text', 13.3, INK, maxw=152)
        b.text(consequence, L+310, row_y+4, 'Text', 12.0, MUTED, maxw=U-310, fit=True)
    if y+105 > 780:
        b.fail('portrait body meets links', y)
    jump_pair(b, ((god['case'], CASE_PAGES[god['case']]['title']),
                  ('summit-harm-table', SUMMIT_PAGES['summit-harm-table']['title'])), 784)
    b.footer()


def draw_casebook(b, p, key):
    _, _, art, title, intro = CASEBOOK[key]
    y = b.heading(p)+10
    panel_art(b, art, L+4, y+8, 206)
    end = block(b, (title, intro), L+230, y+4, U-230, 13.7, lead=16)
    top = max(end+13, 236)
    x_case, x_needs, x_use = L, L+174, L+350
    b.cap('Case and heirloom', x_case, top+6, 10.1, b.acc, sp=1)
    b.cap('Gates and prerequisites', x_needs, top+6, 8.95, b.acc, sp=.7)
    b.cap('Where to use it', x_use, top+6, 10.1, b.acc, sp=1)
    top += 15
    cycle = 'Petitions' if key == 'petitions' else key.title()
    stride = 81
    for i, row in enumerate(row for row in DOCKET['cases'] if row['cycle'] == cycle):
        y = top+i*stride
        if i % 2 == 0:
            b.rect(L-7, y, U+14, stride, mix(PAPER, b.acc, .037))
        b.line(L, y, R, y, FAINT, .5)
        slug = row['id'].removeprefix('cases-')
        inline_link(b, row['title'], row['id'], x_case, y+20, 15.2, maxw=169)
        b.para(row['relic'], x_case, y+25, 169, 'TextI', 13.7, 16, MUTED)
        n = b.num(row['id'])
        if n:
            b.text(f'{n:03d}', x_case, y+64, 'Demi', 10.6, b.acc)
            b.link(x_case, y+50, 31, 20, row['id'])
        ty = y+9
        for condition, earlier in GATES[slug]:
            bottom = b.para(condition, x_needs, ty, 164, 'Text', 12.45, 14.8, b.acc if earlier else INK)
            if earlier:
                b.link(x_needs, ty, 164, bottom-ty, 'cases-'+earlier)
            ty = bottom+1
        uy = b.para(row['where'], x_use, y+8, R-x_use, 'Demi', 11.55, 14.4, b.acc)
        uy = b.para(PRIVILEGES.get(slug, row['use']), x_use, uy+3, R-x_use, 'Text', 13.25, 15.5, INK)
        if max(uy, ty) > y+stride-2:
            b.fail('case row exceeds rule', row['title'], uy, ty, y)
    b.line(L, top+6*stride, R, top+6*stride, FAINT, .5)
    if key == 'petitions':
        onward = ('cases-gaols-register', 'At the two gaols')
    elif key == 'moth':
        onward = ('cases-petitions-register', 'The petitions register')
    elif key == 'stag':
        onward = ('cases-moth-register', 'The Moth register')
    else:
        onward = ('cases-stag-register', 'The Stag register')
    if top+6*stride > 766:
        b.fail('case table meets links', top)
    jump_pair(b, (('cases-heirloom-use', 'Claim an heirloom’s privilege'), onward), 784)
    b.footer()


BODIES = {
    'Bank': 'Exchange Bank', 'Chapel': 'Ash Chapel', 'Club': 'Cinder Club',
    'Engine': 'Engine Hall', 'Glassworks': 'Glassworks', 'Physic': 'Physic Row',
    'Seal Court': 'Seal Court', 'Union': 'Pit Union',
}


def appeal_order(s):
    label, remaining = s.split(' ', 1)
    fee, remaining = remaining.split(', ', 1)
    goods, standing = remaining.split(' (', 1)
    factions = []
    for effect in standing.rstrip(').').split(', '):
        body, delta = effect.rsplit(' ', 1)
        factions.append(f"{BODIES[body]} {delta.replace('−', '-')}")
    return label, fee.replace('/', ' / '), goods, ', '.join(factions)


def draw_hearings(b, p, key):
    _, _, art = HEARINGS[key]
    y = b.heading(p)+10
    panel_art(b, art, L+4, y+6, 201)
    block(b, ('Read the paired fees', 'The left amount follows the first verdict offered in the principal case. The right amount follows the second. Each hearing takes one signature.'), L+225, y+3, U-225, 13.7, lead=16)
    top = 252
    col = (U-31)/2
    subset = [row for row in DOCKET['appeals'] if row['where'].endswith('Gaol') == (key == 'gaols')]
    for i, row in enumerate(subset):
        y = top+i*123
        slug = row['id'].removeprefix('cases-')
        witness, principal, support = PETITIONERS[slug]
        b.line(L, y, R, y, BRASS, .55)
        inline_link(b, row['title'], row['id'], L, y+23, 17.4, maxw=310)
        b.text(row['where'], R-44, y+22, 'Demi', 11.35, MUTED, 'r')
        n = b.num(row['id'])
        if n:
            b.text(f'{n:03d}', R, y+23, 'Demi', 11.1, b.acc, 'r')
            b.link(R-29, y+10, 29, 20, row['id'])
        b.text(witness, L, y+42, 'TextI', 12.9, MUTED)
        if slug == 'bakers-warrant':
            b.text('Left fee after coin wages. Right fee after flour guarantee.',
                   L+108, y+42, 'Text', 11.8, MUTED)
        for j, (case, label) in enumerate(((principal, 'verdict'), (support, 'first testimony'))):
            pid = 'cases-'+case
            x = L+j*(col+31)
            wid = inline_link(b, CASES[pid]['title'], pid, x, y+63, 12.25, 'Demi')
            b.text(label, x+wid+7, y+63, 'TextI', 12.25, MUTED, maxw=col-wid-7)
        for j, order in enumerate(row['reward'].split('. ')):
            ruling, fee, goods, standing = appeal_order(order)
            x = L+j*(col+31)
            b.cap(ruling, x, y+88, 9.9, b.acc, sp=.9)
            b.text(f'Pay {fee}  •  Receive {goods}', x+77, y+88, 'Text', 12.5, INK, maxw=col-77)
            b.text(standing, x, y+109, 'Text', 13.0, MUTED, maxw=col)
        b.line(M, y+77, M, y+111, FAINT, .4)
    other = 'heights' if key == 'gaols' else 'gaols'
    jump_pair(b, (('cases-appeals-opening', 'Bring a witness to court'),
                  (f'cases-{other}-register', HEARINGS[other][0])), 784)
    b.footer()


DRAWERS = {'case': draw_casebook, 'appeal': draw_hearings, 'god': draw_god}


def draw(b, p):
    subject, key = p['subject']
    DRAWERS[subject](b, p, key)


if __name__ == '__main__':
    test_pages = pages()
    placeholders = [*CASE_PAGES.values(), *SUMMIT_PAGES.values()] + [
        {'id': 'contents', 'title': 'Contents'},
        {'id': 'index', 'title': 'Index'},
        {'id': 'chap-cases', 'title': 'The case files'},
        {'id': 'chap-summit', 'title': 'The mountain'},
    ]
    proof = Printer(test_pages+placeholders, OUT/'testimony.pdf')
    for n, page in enumerate(test_pages, 1):
        local = page['id'].split('-')[0]
        chapter = 'The case files' if local == 'cases' else 'The mountain'
        page.update(section=chapter, chap='chap-'+local, rn=roman(9 if local == 'cases' else 11),
                    sec=local, colour=PINE if local == 'cases' else WINE,
                    next=(('cases-opening', 'Open the Casebook') if local == 'cases' else ('summit-old-gods', 'The Old Gods')))
        proof.start(page, n, level=0)
        draw(proof, page)
        proof.finish()
    for n, page in enumerate(placeholders, len(test_pages)+1):
        proof.start(page, n, outline=False)
        proof.finish()
    proof.save()
