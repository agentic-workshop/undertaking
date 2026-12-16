"""The 51A7 hiring hall, in the order of its interview leaves."""
from portrait_insets import draw_inset
from press import (
    BRASS, FAINT, INK, L, MUTED, OUT, PAPER, R, TYPE, U, WINE,
    Printer, data, dims, mix, roman,
)

TRADES = ('Mine', 'Rail', 'Ward')
LEAVES = ('first', 'second', 'third', 'fourth')
AUTHORITY = ('Mine', 'Rail', 'Ward', 'Regency')
QUIRKS = {
    'Practical': 'Mine +1, Ward & Regency −1',
    'Trackwise': 'Rail +1, Mine −1',
    'Tactful': 'Ward & Regency +1, Rail −1',
    'Methodical': 'Ward & Regency +1, Mine −1',
    'Stubborn': 'Mine +1, Rail −1',
    'Restless': 'Rail +1, Ward & Regency −1',
}

# Posting advice is specific to the starting terms on deed 51A7.
ADVICE = {
    0: 'Give Shaw Nine Bells first. Mine 4 takes eight Darkness pressure away, and Practical builds on her strongest authority at level 2.',
    1: 'Compare Voss with Cato at the same $9 fee. Choose Voss when you expect to transfer her to a mine after level 2.',
    2: 'Kurz starts at Mine 3. Keep him on a productive pit long enough for Stubborn to add to his authority.',
    3: 'Aster brings Ward 4 to Glassworks for $13. Trackwise makes her a candidate for the Depot once she has served.',
    4: 'Give Rill an early ward. Stubborn raises his Mine authority at level 2 while leaving his Ward and Regency intact.',
    5: 'Post Cato at Red Abbey for Rail cover against Wilds and Crime. A posting at Dove Relay lets Trackwise strengthen her own trade.',
    6: 'Use Fenn as steward or regent at 5 authority. If you plan to move him underground, wait for Practical to take effect.',
    7: 'Finch starts at Ward 4. Recheck her Rail and Ward ratings once Restless comes into force, especially if Dove Relay is vacant.',
    8: 'Ames gives the Depot Rail 5 immediately. Tactful favours a later civic transfer if you can fill his old post.',
    9: 'For $9, Kohl starts at Mine 3. Check her Rail rating once Trackwise takes effect and ahead of any support lease.',
    10: 'Moss has Mine 4 and a quirk that builds on it. Retain him when other mine officers are posted elsewhere.',
    11: 'Place Arno at Seal Court when it needs Ward 5. Stubborn opens a second option underground as she gains experience.',
    12: 'Put Eck at a rail holding when Rail 5 will help it survive the next check. Compare Baer for the same start at $16.',
    13: 'Give Beck the founding pit when Shaw is needed elsewhere. He starts at Mine 4 and gains from Practical.',
    14: 'Brunn gives Mine 4 for $12. Build a second Practical steward before taking on another pit.',
    15: 'Use Calder’s Mine 5 on a threatened pit. At level 2, Tactful helps her take ward work or the regency.',
    16: 'Post Dorn at a productive pit while you save for the Depot. Trackwise makes it worth comparing his next posting.',
    17: 'Erlen starts at Mine 5 and Stubborn favours a long mining career. Set aside her $20 fee before you take a deep lease.',
    18: 'Falk is a $16 route to Mine 5. Compare his Rail rating at level 2 before committing him to a second post.',
    19: 'Gant can start at Mine 5 and later serve as regent. Check for a mine replacement before moving him to the city.',
    20: 'Start Hess with a productive pit. At level 2, Methodical favours a ward vacancy or civic service.',
    21: 'Use Iver for Mine 3 if you have $8 to spare. Tactful gives him a stronger reason to move to town at level 2.',
    22: 'Jost starts at Mine 5. Review her Rail authority after Trackwise takes effect if the Depot also needs cover.',
    23: 'Keep Kern on deep service if you can fund it. Practical and a mining specialty can raise his starting Mine 4.',
    24: 'Pay $16 for Mine 5 if Lenz is your next pit steward. Restless makes a later Relay appointment worth a quote.',
    25: 'Baer brings Rail 5 for $16, with Trackwise ahead. Compare her with Eck and Ames before staffing the Depot.',
    26: 'Retain Brice for Rail 3 at $11. Recheck Mine authority when Practical activates if you need to open a second pit.',
    27: 'Clay is the $8 Rail 3 interview. Give her a productive rail posting to get Trackwise working for you.',
    28: 'Dres gives Rail 3 for $10. Tactful suits an eventual ward posting if the House has an affordable rail replacement.',
    29: 'Eder can fill a rail post for $11. Restless strengthens her own trade at level 2.',
    30: 'Fosse starts with Rail 3. Let him earn Rail craft if he must stay at the Depot once Stubborn takes effect.',
    31: 'Goll gives Rail 4 immediately. Practical helps her move underground if a new mine lease opens.',
    32: 'Start Haan at a rail holding you can keep in service. Stubborn makes her a potential mine deputy at level 2.',
    33: 'Ilse gives Rail 3 for $12. Methodical gives him a civic option once he has the experience to use it.',
    34: 'Use Jirak at the Depot while Rail 4 serves the line. Keep her in mind for a future ward or regency.',
    35: 'Keep Katz at a productive rail post if you want Rail craft. Consider moving him underground when Stubborn takes effect.',
    36: 'Lane brings Rail 4 to the Relay for $13. Trackwise will raise that authority as she gains experience.',
    37: 'Abel can give Physic Row Ward 5. Stubborn makes her a useful mine reserve once she has served.',
    38: 'Give Borel a ward when you need Ward 3 for $11. Stubborn helps if you later need to move her into mine service.',
    39: 'Start Cern at Engine Hall for Ward 5. Restless gives him a reason to quote a rail posting at level 2.',
    40: 'Duret starts with Ward 5 for $18. Use her at Seal Court if you want that rating and a future mine option.',
    41: 'Appoint Emer as regent before 24 XP to earn Civic service there. Tactful also strengthens her Regency at level 2.',
    42: 'Use Ewald for Ward 4. Compare her Rail after Trackwise takes effect if a support post needs a replacement.',
    43: 'Grabe supplies Ward and Regency 5 for $16. Trackwise offers a later rail transfer if the city can spare her.',
    44: 'For $12, Hulme starts at Ward 4. Practical makes her a better mine candidate at level 2.',
    45: 'Start Ise with Ward 5 in town. At level 2, compare his Rail rating if you have bought a support lease.',
    46: 'Julien is the $9 Ward 3 interview. A House office is also open to her at Retained rank.',
    47: 'Koll starts at Ward 5. Consider a later Relay appointment, since Restless adds Rail while taking a point from city work.',
}

DECKS = (
    'The complete 51A7 register, arranged by trade and by the order of the interviews.',
    'Choose between immediate mine authority and a later transfer to the railway or city.',
    'Compare specialists for a second lease before drawing the money from your working pit.',
    'Look beyond the retainer to see which mines these four officers could keep running.',
    'Choose a steward for a rail holding or send a rail officer to cover an exposed mine.',
    'Read past today’s Rail rating if the next lease will need an experienced steward.',
    'Compare strong opening railway authority with a deputy you can develop in service.',
    'Match an economical Rail appointment to the line you need to keep running.',
    'Choose an affordable ward steward or a regent to cover the city while you are away.',
    'Compare the protection you need at a ward with the authority you may want elsewhere.',
    'Keep the wards staffed while deciding who can leave for the railway, the mines or the regency.',
    'Prepare a civic appointment before leaving Saint Orra to attend to the estate.',
)

# Each note gives one decision and a linked reading in the rest of the guide.
NOTES = (
    ('Other deeds', 'Order, grades, fees and quirks can vary. Shaw always heads Mine with Practical and an $8 base fee. Recruiting can reduce the fee.', 'Interview for the post', 'house-hire'),
    ('Two orders', 'Allow a quarter to retain an officer and another quarter to appoint them. Read the clock before signing either order.', 'Appoint, transfer or recall', 'house-appointments'),
    ('Repair money', 'Authority 5 can meet force 5. That mine still needs $19 in its till for the $13 repair and the $6 reserve.', 'Keep the steward able to repair', 'house-repairs'),
    ('First terms', 'All four ratings and fees are for Retained officers before Recruiting. Rank, service and conduct can change authority.', 'Authority and active quirks', 'house-quirks'),
    ('Mine cover', 'On deed 51A7, Cato’s Mine 2 takes four pressure from Wilds and Crime apiece at Red Abbey. Read the quote for the resulting odds.', 'Two quiet watches at Red Abbey', 'house-quiet-watches'),
    ('Earn service', 'A productive post earns experience. At 24 XP, the current job determines the officer’s specialty when level 2 arrives.', 'Levels and promotions', 'house-service'),
    ('Read the move', 'Transferring a steward immediately vacates their old post. Take both forecasts into account before signing.', 'Appoint, transfer or recall', 'house-appointments'),
    ('Mail & cover', 'A working Dove Relay hastens the mail and takes three pressure from both Wilds and Crime at other holdings.', 'What changes the odds', 'house-guard'),
    ('Two duties', 'An officer can hold one working post and one House office at once. Choose each appointment separately.', 'Offices that serve the estate', 'house-offices'),
    ('Recruiting', 'Every Recruiting rank cuts $1 from the fee and adds 3 starting XP and 3 loyalty. At Recruiting V, loyalty adds 1 starting authority.', 'Interview for the post', 'house-hire'),
    ('City guard', 'Your city presence adds three guard to ward support. While you are away, a live regent adds their full Regency authority.', 'Post a specialist before departure', 'house-specialists'),
    ('Once per deed', 'Retirement can free a seat after duties and mail are cleared. The House may sign each name only once per deed.', 'Appoint, transfer or recall', 'house-appointments'),
)


def page_id(trade, leaf):
    return f'roster-{trade.lower()}-{LEAVES[leaf]}'


def span(leaf):
    return f'{1 + 4 * leaf}–{4 + 4 * leaf}'


def pages():
    roster = data('roster')
    assert sorted(o['id'] for o in roster) == list(range(48))
    result = []
    for trade in TRADES:
        officers = sorted(
            (officer for officer in roster if officer['vocation'] == trade),
            key=lambda officer: officer['hall_position'],
        )
        assert [o['hall_position'] for o in officers] == list(range(1, 17))
        for leaf in range(4):
            group = officers[4 * leaf:4 * (leaf + 1)]
            result.append({
                'id': page_id(trade, leaf),
                'kind': 'portraits',
                'title': 'The hiring hall' if not result else f'{trade} interviews {span(leaf)}',
                'deck': DECKS[len(result)],
                'route': 'Staff > Search the hiring hall',
                'sub': f'{trade} · Deed 51A7',
                'trade': trade,
                'leaf': leaf,
                'officers': [officer['name'] for officer in group],
                'dossiers': group,
                'note': NOTES[len(result)],
            })
    return result


def navigation(b, p):
    """The three tabs and four leaves match the order on the cartridge."""
    top = 152
    y = top + 17
    wash = mix(PAPER, b.acc, .068)
    b.rect(L, top, U, 28, wash)
    b.line(L, top, R, top, FAINT, .45)
    b.line(L, top + 28, R, top + 28, FAINT, .45)
    for i, trade in enumerate(TRADES):
        x = L + 32 + 64 * i
        active = trade == p['trade']
        b.cap(trade, x, y, 10.5, b.acc if active else MUTED, 'c', 52, 1)
        if active:
            b.line(x - 20, top + 23, x + 20, top + 23, b.acc, 1.05)
        b.link(x - 31, top, 62, 28, page_id(trade, 0))
    b.line(L + 198, top + 6, L + 198, top + 22, FAINT, .65)
    b.cap('Interviews', L + 216, y, 10.1, MUTED, sp=.75)
    for leaf in range(4):
        x = L + 320 + 66 * leaf
        active = leaf == p['leaf']
        b.text(span(leaf), x, y, 'Bold' if active else 'Demi', 11.8, b.acc if active else MUTED, 'c')
        if active:
            b.line(x - 18, top + 23, x + 18, top + 23, b.acc, 1.05)
        b.link(x - 29, top, 58, 28, page_id(p['trade'], leaf))


def dossier(b, officer, x, top, w, trade, commissioned=False):
    name = officer['name']
    pic = f"@officer{officer['id']}"
    native_w, native_h = dims(pic)
    if (native_w, native_h) != (160, 40):
        b.fail('portrait dimensions', name, native_w, native_h)
    b.line(x, top, x + w, top, BRASS, .65)
    b.text(f"{officer['hall_position']:02}", x, top + 19, 'Ser', 14.4, b.acc)
    b.diamond(x + 25, top + 14.9, 1.75, BRASS)
    b.cap(officer['origin'], x + 34, top + 18, 10.2, MUTED, sp=.95)
    b.text(name, x, top + 45, 'Ser', 22.5, INK, maxw=w - 67)
    b.text(f"${officer['fee']}", x + w, top + 44, 'Ser', 20.0, b.acc, 'r')
    if commissioned and 7 <= officer['id'] <= 47:
        inset = 77
        strip = w - inset - 11
        inset_left = x + w - inset
        b.pic(pic, x, top + 64, strip)
        b.cap('On the cartridge', x, top + 124.5, 7.4, b.acc, maxw=strip, sp=.62)
        b.text(officer['history'], x, top + 143, 'TextI', 12.8, MUTED, maxw=strip, fit=True)
        draw_inset(b, officer['id'], inset_left, top + 53, inset)
        b.cap('Commissioned art', inset_left + inset / 2, top + 143, 7.1,
              b.acc, 'c', inset, .57)
    else:
        b.pic(pic, x, top + 53, w)
        b.text(officer['history'], x, top + 53 + w / 4 + 17, 'TextI', 13.2, MUTED, maxw=w)

    for i, stat in enumerate(AUTHORITY):
        mid = x + w * (i + .5) / 4
        primary = stat == trade or (stat == 'Regency' and trade == 'Ward')
        b.cap(stat, mid, top + 157, 10.0, b.acc if primary else MUTED, 'c', w / 4 - 2, .64)
        b.text(
            str(officer['stats'][stat.lower()]), mid, top + 177,
            'Ser', 17.2, b.acc if primary else TYPE, 'c',
        )
    b.line(x, top + 186, x + w, top + 186, FAINT, .45)
    b.text(officer['quirk'], x, top + 202, 'TextB', 13.1, b.acc)
    b.text(QUIRKS[officer['quirk']], x + w, top + 202, 'Text', 11.6, TYPE, 'r', w - 68)

    y = b.para(ADVICE[officer['id']], x, top + 213, w, 'Text', 13.5, 15.9)
    if y > top + 261:
        b.fail('dossier overflow', name, y - top)


def draw(b, p):
    heading_bottom = b.heading(p)
    if heading_bottom > 151:
        b.fail('heading exceeds navigation', heading_bottom)
    navigation(b, p)
    b.text('Starting ratings · Before promotions and Recruiting', L, 197, 'TextI', 11.4, MUTED)
    b.text('Quirk effects begin at level 2', R, 197, 'TextI', 11.4, MUTED, 'r')

    width = (U - 24) / 2
    for i, officer in enumerate(p['dossiers']):
        x = L + (i % 2) * (width + 24)
        top = 212 + (i // 2) * 265
        dossier(b, officer, x, top, width, p['trade'], commissioned=p.get('commissioned_insets', False))

    label, note, link_label, target = p['note']
    b.note(note, top=750, bottom=790, label=label)
    compare = p.get('compare')
    if b.num(target):
        b.jump(link_label, target, L, 793, width if compare else U, size=11)
    if compare:
        label, destination = compare
        b.jump(label, destination, R - width, 793, width, size=11)
    b.footer()


if __name__ == '__main__':
    sample = pages()
    for i, p in enumerate(sample):
        p.update(section='The hiring hall', rn=roman(5), chap=sample[0]['id'], colour=WINE)
        if i < len(sample) - 1:
            following = sample[i + 1]
            p['next'] = (following['id'], following['title'])
    printer = Printer(sample, OUT / 'portraits.pdf', draft=True)
    for i, p in enumerate(sample, 1):
        printer.start(p, i, level=0)
        draw(printer, p)
        printer.finish()
    printer.save()
    assert not printer.errors
