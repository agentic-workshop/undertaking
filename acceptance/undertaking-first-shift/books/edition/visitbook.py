"""Illustrated offline journal reference for House of Hours."""
from press import (
    BRASS, CHALK, COL, DEEP, FAINT, INK, L, M, MUTED, OUT, PAPER, PINE, R, U,
    ROM, WINE, Printer, mix,
)

from album import frame_key, frame_link

QA = '+companion/qa/evidence/'
CHAPTER = 'The playable journal'

# The four groups and their order match the tabs in the Field Book.
VISITS = {
    'Mines': [
        ('First steam', '0', 'deed/founding-pit',
         'The Growth note funds the lift. Check $58 in the pit and $0 in the House. The drill has 69 ore within reach, including 23 added at reopening.',
         'Draw surplus to hire a steward, or take command and prepare a second drill before the inspection.'),
        ('Shaw’s brief', '2¼', 'commission/forecast',
         'Inez Shaw has a second hand and orders to find coal. The House has $39 and can put money towards Red Abbey.',
         'Read Mine plan & budget and Danger forecast. Let the survey proceed, revise it or hold the purse for a second lease.'),
        ('Below the lift', '31¾', 'gallery/working-gallery',
         'The gallery is built. Four hands work the drills and tower. The bunker holds 31 sacks.',
         'Take command. Move Left once and Down six times. Switch to 3×. To build the gallery from shift 2¼, choose Below the lift (004) in JOURNAL.html.'),
        ('The cavern watch', '66¾', 'depths-check/cavern-watch',
         'Three waves have passed. A heavy drill and repaired sentry stand at depth 24.',
         'Take command. Go Right once, then Down to depth 24. To replay this start, choose The fourth wave (007) in JOURNAL.html. Journey 006 starts before construction at 31¾.'),
    ],
    'House': [
        ('A House patent', '16¼', 'public-office/appointment',
         'Shaw is Master of Works. Metallurgy I and Binding I are in the book. The Blue Tally paid down $20 of debt.',
         'Follow Lamp Round to Drainage I and Ventilation I. The two studies cost the entire $39 in the House purse.'),
        ('Two quiet watches', '16½', 'protection-patrol/red-abbey-installed',
         'Miss Cato is posted at Red Abbey. A shaft lamp rail stands and two patrol checks remain.',
         'Open Red Abbey’s Mine sheet, then Risk and Compare chances and cover. See what the lamp rail still does after the patrol expires.'),
        ('The empty office', '20½', 'vacancy/vacancy',
         'Mlle. Voss has left the Purse. The Foundry Article and its iron shutters have lost their second sponsor.',
         'Reappoint Voss through Company register and compare Darkness and Politics at Nine Bells.'),
        ('A veteran’s post', '37¼', 'chamber/veteran',
         'Lieutenant Shaw learned her trade in the mine. A term as regent gave her Chamber hand.',
         'Read Work on her full sheet. Promote her to Captain and post her back to the mine, or use her new authority at the Council.'),
    ],
    'City': [
        ('Bread on the Tally', '14½', 'petition/filed-18-2',
         'A dead stoker’s scrip turned up in the wages. The debt books have been compared and his widow is waiting.',
         'Open Petitions in Casebook & relics. Read who pays and whose standing moves under each proposed verdict.'),
        ('The Baker’s Warrant', '17', 'public-evidence/witness',
         'The House demanded wages in coin. A ferryman has given evidence and a bakehouse hand writes from Inkwell Gaol.',
         'Open Court of Appeal, read Nella’s testimony and compare the offers from the Pit Union and Exchange Bank.'),
        ('Glass for White Stair', '20', 'market-visit/express-offer',
         'There are three panes, $32 in the House and a paid line to White Stair. Eberl’s offer expires in four shifts.',
         'Compare selling two panes at the Exchange with the Express in Consignment Office. Read the fee and delivery time before signing.'),
        ('Three votes', '50', 'public-council/council',
         'The clock is running. The House has three live votes, two pits in arrears, a Seal and $120.',
         'Visit City Council and compare standing now, appointing a regent and helping the pits. Check time left for each.'),
    ],
    'Old Gods': [
        ('The Bell’s hour', '146½', 'bell-chapel/road-without-relief',
         'At Ash Chapel, Glass, Coil and a Seal are on hand. Six names are back on the roll. Four crisis shifts remain.',
         'Read the Warden plan under The three paths. Then open Heirloom Treasury and inspect The Bell’s Still Clock.'),
        ('The Stag’s road', '113½', 'stag-bond/the-bond-is-ready',
         'The milestone has walked into town. The Board wants tolls and the Union wants an open road.',
         'In The Road as Witness, compare the right of passage with a winter truce. Read the terms before offering the Seal.'),
        ('The Queen’s lamp', '138½', 'moth-evidence/ada-two-verdicts',
         'The first spinner’s lamp still burns. Ada’s face passes between the women of the mill.',
         'In Ada’s Winter Face, compare the price of a lamp at Ash Chapel with assigning her face to the mill.'),
        ('One last Seal', '115¼', 'stag-crown-tribute/resolve-before-ascent',
         'The House bought a winter truce and swore to crown the Hollow Stag. It still holds one Seal.',
         'Read the Usurper forecast under The three paths. Visit Mount Orra and check the price of defiance at the final trial.'),
    ],
}

# Question and answer labels follow the journal's Decisions list.
DECISIONS = {
    'work': [
        ('Sell locally or book the Express?',
         'The House starts with three Glass, $32 and Eberl’s four-shift offer for White Stair.',
         ('Send by express', 'Two panes for $38 gross. The $3 fee, family seal and one shift are the price of the delivery.'),
         ('Sell at the counter', 'Two panes for $28 at the Exchange. The sale takes ¼ shift. Left adjusts the lot before you sign.')),
        ('Shutters for all or a lamp on patrol?',
         'Shaw holds office and the House has $39 at shift 16. Compare Foundry Article with Lamp Round.',
         ('Ratify the Foundry Article', 'Read the $10 filing quote. Pay the second sponsor’s retainer separately. Metallurgy I must be in place.'),
         ('Study and fit Lamp Round', 'Drainage I ($15) and Ventilation I ($24) unlock Review selection. The link opens Shaw’s Orders tab.')),
    ],
    'cases': [
        ('Whose bread will the House secure?',
         'The widow holds company scrip. Her petition is ready for a verdict.',
         ('Demand wages in coin', 'Pay $5. The quote favours the Pit Union and costs standing with Eberl.'),
         ('Guarantee the bakehouse', 'Pay $3. The quote favours Eberl and costs standing with the Pit Union.')),
        ('Should Nella serve her sentence?',
         'The public wage verdict is already filed. Nella awaits an appeal at Inkwell Gaol.',
         ('Commute her sentence', 'Pay $4 and receive 1 Tonic. Standing rises with the Pit Union.'),
         ('Uphold her sentence', 'Pay $6 and receive 2 Glass. Standing rises with the Exchange Bank.')),
        ('Does a private settlement change the appeal?',
         'The private guarantee is already filed. The two offers now quote different fees.',
         ('Commute her sentence', 'Pay $6 and receive 1 Tonic after the private guarantee.'),
         ('Uphold her sentence', 'Pay $4 and receive 2 Glass after the private guarantee.')),
        ('Hear the witnesses or take the bond?',
         'A safety case has reached the owners. The Claret list can be brought into evidence.',
         ('Open the safety hearing', 'Pay $5 in this visit after the wash day ($9 before). The Pit Union gains standing at Falk’s expense.'),
         ('Take the repair bond', 'Pay $6. The quote favours Falk at the Pit Union’s expense.')),
    ],
    'gods': [
        ('Who may cross the Stag’s road?',
         'The Road as Witness is ready to file. The disputed road and the herd are waiting.',
         ('Record a right to pass', 'Offer $10 and 1 Seal. Compare the Pit Union’s standing with the Bank’s.'),
         ('Buy the House a truce', 'Offer $9 and 1 Seal. Read the Bank’s terms for a lane for the herd.')),
        ('Where should Ada’s face live?',
         'Ada’s Winter Face is ready to file. As part of the verdict, decide who will keep her lamp.',
         ('Give Ada her own lamp', 'Offer $6 and 1 Glass in this visit. The fee is $8 before Tomas has his papers.'),
         ('Assign her face to the mill', 'Offer $6 and 1 Seal. Read Cinder Club’s standing on the quote.')),
    ],
    'trials': [
        ('Will six more shifts save the ascent?',
         'Ash Chapel, four shifts left. The Still Clock is ready for its one use.',
         ('Let the clock strike', 'The quote offers six extra crisis shifts for ¼ shift of work.'),
         ('Climb without the clock', 'The link opens the road forecast at T4. Travel takes two shifts. The first two trials take two more.')),
        ('Can tribute carry the mountain rite?',
         'Both links open before the answer to Trial 2. Follow the next views to see each outcome.',
         ('Offer the three tributes', 'After giving Glass in Trial 1, the offer is 1 Coil for a loss of 1 resolve.'),
         ('Defy at the first two trials', 'After defying Trial 1, compare the displayed resolve with the 5 points demanded for defiance here.')),
        ('What will the last trial cost?',
         'The House has sworn to crown the Stag. The last trial begins with 3 resolve and one Seal.',
         ('Offer the Seal', 'Give 1 Seal and lose no resolve. The same screen also offers leverage.'),
         ('Defy the final demand', 'Keep the Seal and lose 3 resolve. The trial says you fall at zero.')),
    ],
}


def page(slug, title, deck, route, sub='Offline edition', **options):
    return dict(id='journal-' + slug, title=title, deck=deck, route=route,
                sub=sub, kind='visitbook', section=CHAPTER, **options)


def pages():
    return [
        page('start', 'Open the offline edition',
             'One folder gives you your own House, sixteen saved visits and an illustrated record you can play.',
             'PLAY.html', view='start'),
        page('visit', 'Begin a saved visit',
             'Pick a lesson already under way, then resume its House from the cartridge title.',
             'PLAY.html > Saved visits > Mines > Below the lift', view='visit'),
        page('controls', 'The two scales',
             'Set how large the screen appears, then choose how much of the mine you can see.',
             'Player toolbar > Number beside the book', view='controls'),
        page('transfer', 'Carry a journal between players',
             'Bring an older House forward, or take a changed visit with you as a saved file.',
             'Book icon > Guide & journal or Visit journal', view='transfer'),
        page('screen', 'Take over a recorded screen',
             'Choose an exact moment from the journal and continue from the matched cartridge display.',
             'JOURNAL.html > Journeys > The fourth wave (Journey 007)', view='screen'),
        page('features', 'Follow a patent into play',
             'Review a patent in a working estate, then take over and choose what to study.',
             'JOURNAL.html > Journeys > The Master of Works', view='features'),
        page('glass', 'Change the Glass lot',
             'Start with the original two-pane offer, then sign for one pane and keep the altered receipt.',
             'JOURNAL.html > Decisions > Sell locally or book the Express?', view='glass'),
        page('mines', 'Saved visits in the mines',
             'From first steam to a guarded copper cavern, pick a shaft and a problem to work.',
             'PLAY.html > Saved visits > Mines', view='visits', group='Mines'),
        page('house', 'Saved visits in the House',
             'Try a new study, a defence or a change of office with the original books in hand.',
             'PLAY.html > Saved visits > House', view='visits', group='House'),
        page('city', 'Saved visits in the city',
             'These visits reveal case premises, witnesses and the conditions for a late election.',
             'PLAY.html > Saved visits > City', sub='Case and election spoilers', view='visits', group='City'),
        page('old-gods', 'Saved visits with the Old Gods',
             'These visits reveal late hearings, relics and the approach to Mount Orra.',
             'PLAY.html > Saved visits > Old Gods', sub='Late story spoilers', view='visits', group='Old Gods'),
        page('decisions', 'The trade and industry choices',
             'Select a page and view to open a recorded decision.',
             'JOURNAL.html > Decisions', sub='Recorded outcomes on screen', view='choices', group='work'),
        page('hearings', 'The four civic choices',
             'Compare the unsigned offers for the wage petition, both appeals and the safety case.',
             'JOURNAL.html > Decisions', sub='Case and appeal spoilers', view='choices', group='cases'),
        page('bonds', 'The two late hearings',
             'These pairings reveal what the Stag and the mill ask of the House.',
             'JOURNAL.html > Decisions', sub='Late story spoilers', view='choices', group='gods'),
        page('ascent', 'The three ascent choices',
             'These pairings reveal the costs and offers on the road and at the trials.',
             'JOURNAL.html > Decisions', sub='Summit spoilers', view='choices', group='trials'),
    ]


def figure(b, key, x, t, w, caption, *, lcd=False):
    if lcd:
        y = b.frame(key, x, t, w, 3)
    else:
        y = b.pic(key, x, t, w)
        b.rect(x, t, w, y - t, stroke=BRASS, lw=.65)
    return b.para(caption, x, y + 8, w, 'TextI', 11.2, 13.4, MUTED)


def paragraph(b, title, body, x, t, w=U):
    b.text(title, x, t + 13, 'Ser', 16.8, b.acc, maxw=w, fit=True)
    return b.para(body, x, t + 23, w, 'Text', 13.45, 16)


def twin(b, t, left, right):
    b.line(M, t + 3, M, t + 104, FAINT, .55)
    return max(paragraph(b, *left, L, t, COL), paragraph(b, *right, M + 12, t, COL))


def jumps(b, t, left, right):
    for x, (label, pid) in ((L, left), (M + 12, right)):
        b.jump(label, pid, x, t, COL, size=12.1)


def start(b):
    y = figure(b, '#library', L + 25, 153, U - 50,
               'Saved visits begins below the skyline. The upper buttons open your campaign or the wider playtest record.')
    y = twin(b, y + 18,
             ('Unpack the complete kit',
              f'Extract Undertaking-First-Shift-{ROM[:8]}.zip. Keep the files and folders together. Open PLAY.html in your browser. The kit runs offline.'),
             ('Choose an entrance',
              'Open the campaign uses your main browser save. Saved visits, Playtest journal and LESSONS.html open separate copies. Export any progress you want to keep. Playtest journal contains spoilers.'))
    jumps(b, y + 24, ('Begin a saved visit', 'journal-visit'), ('Bring a saved House', 'journal-transfer'))
    jumps(b, y + 53, ('Take over a scene', 'journal-screen'), ('Sign your first deed', 'basics-deed'))


def visit(b):
    y = figure(b, '#visit', L + 30, 152, U - 60,
               'Pick a subject and then a shift. The illustrated leaf names the situation, an action to try and where to find it.')
    y = twin(b, y + 17,
             ('Start in the House',
              'Choose Play this visit. Press A at the title. Choose Resume the House. In Below the lift, check shift 31¾. The JOURNAL.html replay of the same name starts at shift 2¼, before construction.'),
             ('Keep a separate copy',
              'Download .sav gives you the starting checkpoint. To keep progress, choose Save to cartridge in the game and Export visit .sav from the book icon before Close visit.'))
    jumps(b, y + 27, ('All four mine visits', 'journal-mines'), ('All four House visits', 'journal-house'))
    jumps(b, y + 58, ('City visits · spoilers', 'journal-city'), ('Old Gods visits · spoilers', 'journal-old-gods'))


def controls(b):
    x = L + 224
    figure(b, QA + 'portrait', L + 5, 153, 198,
           'Two scales at once. The toolbar reads 2× while the mine itself uses the 3× detail lens.')
    y = paragraph(b, 'The whole screen', 'Tap the number beside the open book to alternate between the native size and a display fitted to the window. The picture shows the same part of the mine at either browser size.', x, 155, R - x)
    y = paragraph(b, 'The mine lens', 'In the mine, press Z and X together. On the touch pad, use two fingers to press A and B together. Release both before repeating. The same chord folds a map. Mine Command also offers a zoom order.', x, y + 16, R - x)
    y = paragraph(b, 'Pause, sound and files', 'Use the pause icon or Escape to pause the browser. Tap the speaker for sound. The open-book icon beside the scale opens the save tools. The four arrows and the labelled buttons below are the game pad.', x, y + 16, R - x)
    t = y + 18
    for position, file, legend in (
        (x + 3, 'mine-overview', '1× · Overview'),
        (R - 143, 'mine-detail', '3× · Detail'),
    ):
        figure(b, QA + file, position, t, 140, legend, lcd=True)
    b.note('The screen can fit a full shaft at 1×. Use 3× to read the people, equipment and ground close to your reticle.', label='In the mine')


def transfer(b):
    x = M + 14
    y = figure(b, '#sav-import', L + 35, 150, 197,
               'The campaign names the shift and asks before restarting. Save your current House first.')
    z = figure(b, '#visit-export', x + 28, 150, 196,
               'The visit book shows the latest saved shift. Export visit .sav sends that copy to your downloads.')
    y = paragraph(b, 'Open an older House',
                  'Export your main campaign before importing. In the campaign player’s book, choose Import .sav. Select an 8 KiB Undertaking save from versions 4 to 7. Confirm Open copy & restart, then choose Resume the House at the title.',
                  L, y + 15, COL)
    y = paragraph(b, 'Keep it under the new rules',
                  'Import opens a temporary copy. Saving that House in the campaign can replace the main browser save. Staff, workings and mine knowledge carry over. Old East permits expire. Keep the original export for the older cartridge.',
                  L, y + 16, COL)
    z = paragraph(b, 'Keep your own visit',
                  'In the House books, press Enter or Start and choose Save to cartridge. Open the book, choose Export visit .sav and check your downloads before you close. Reopening the visit starts from the original.',
                  x, z + 15, COL - 2)
    z = paragraph(b, 'Move a saved game',
                  'Use Export .sav in the campaign. Give each export a distinct name. In an emulator that matches battery saves by name, put a copy named undertaking.sav beside undertaking.gbc.',
                  x, z + 16, COL - 2)
    z = paragraph(b, 'Recover the previous save',
                  'Reopen previous save can offer one earlier campaign save. Export separately whenever you want to keep more than one branch.',
                  x, z + 16, COL - 2)
    jumps(b, max(y, z) + 19, ('Change and save the Glass lot', 'journal-glass'), ('In-game saving', 'basics-save'))


def screen(b):
    y = figure(b, '#browse', L + 33, 150, U - 66,
               'The slider under the picture follows the visit. The heading on the right names its current moment.')
    y = twin(b, y + 17,
             ('Find an unsigned moment',
              'Choose Journeys, then search by title. On a narrow screen open Index first. Use the slider or Left and Right to find a quote, field view or trial. Up and Down change entries. Recorded keys lists the presses.'),
             ('Take the controls',
              'Select Play this screen and wait for the live picture to match. Choose Take over when it appears. At the fourth wave the giant and sentry are already at depth 24. This copy is separate from the campaign. Save in the game, then export before Close visit.'))
    y = b.para('For the whole journey, use Play from shift and resume at the title. Starting save downloads that original book. A receipt comes after signature. For an unsigned choice, step back to the offer.',
               L, y + 18, U, 'Text', 13.1, 15.7)
    jumps(b, y + 21, ('Change a choice at the counter', 'journal-glass'), ('Save and export a branch', 'journal-transfer'))


def features(b):
    left = L + 22
    right = M + 28
    width = 225
    y = max(
        figure(b, 'public-office/patent-9', left, 160, width,
               'Metallurgy I. Read the current rank, the next effect and what the study costs.', lcd=True),
        figure(b, 'public-office/patent-11', right, 160, width,
               'Binding I. Both pages belong to the same House Patent Book.', lcd=True),
    )
    y = twin(b, y + 26,
             ('Find the journey',
              'In JOURNAL.html, choose Journeys and find The Master of Works. Step through the views until Review Metallurgy I. Choose Play this screen and wait for Take over.'),
             ('Try a different study',
              'On taking over, press B to return to the Patent Book. Change branches with Left or Right. Open a study and read its current rank and next effect before spending.'))
    y = b.para('On the cartridge, A on a marked [i] term opens the illustrated Codex. B returns to the same line in your working book.',
               L, y + 24, U, 'Text', 13.45, 16)
    jumps(b, y + 22, ('Work with the Patent Book', 'craft-book'), ('Visit A House patent', 'journal-house'))
    if b.p.get('atlas_link'):
        b.jump('Follow the recorded Master of Works journey', b.p['atlas_link'], L, y + 54, U)


def glass(b):
    y = figure(b, '#sale', L + 127, 149, 306,
               'The unsigned lot has two panes selected. The screen is still paused at Take over.')
    y = paragraph(b, 'Open the offer and change the quantity',
                  'In Decisions, open Sell locally or book the Express? Find Sell at the counter and choose Play at the decision. When the picture matches, choose Take over. Press Left once. Check Quantity 1 of 3 and House earns $14. Press Z or tap A to sign.',
                  L, y + 12)
    # Keep the full browser changes and the native receipt side-by-side.
    y = max(
        figure(b, '#one-glass', L + 13, y + 14, 243,
               'The revised offer leaves two Glass and quotes $46 in the House purse.'),
        figure(b, QA + 'one-pane', R - 180, y + 14, 176,
               'The signed receipt records one pane, $14 earned and cash rising from $32 to $46.', lcd=True),
    )
    t = b.para('Press X to close the receipt and return to the counter. Press Enter there to open the Guide, choose Save to cartridge, then use the book icon to Export visit .sav. Your copy has two Glass at shift 20¼. Reopening the decision starts at two panes on offer.',
               L, y + 16, U, 'Text', 13.15, 15.8)
    jumps(b, t + 12, ('Move the exported save', 'journal-transfer'), ('Compare both starting offers', 'journal-decisions'))


def visit_list(b, group):
    for index, (name, shift, shot, starting, exercise) in enumerate(VISITS[group]):
        t = 154 + 145 * index
        b.line(L, t, R, t, BRASS, .48)
        b.frame(shot, L + 4, t + 13, 126, 2.5)
        x = L + 151
        b.text(name, x, t + 29, 'Ser', 19, INK, maxw=R - x - 67)
        b.cap('Shift ' + shift, R, t + 27, 10.4, b.acc, 'r', 95, .65)
        y = b.para(starting, x, t + 39, R - x, 'Text', 13.5, 16)
        y = b.para(exercise, x, y + 6, R - x, 'Text', 13.25, 15.75)
        if y > t + 143:
            b.fail('visit row exceeds rule', name, y)
    targets = {
        'Mines': ('Mine Command', 'mine-command'),
        'House': ('Company register', 'house-sheets'),
        'City': ('Casebook · spoilers', 'cases-opening'),
        'Old Gods': ('Ascent offers · spoilers', 'journal-ascent'),
    }
    jumps(b, 755, ('How to begin a saved visit', 'journal-visit'), targets[group])
    if group == 'Mines':
        jumps(b, 783, ('Build the lower gallery (004)', 'walk-gallery'), ('Play the fourth wave (007)', 'walk-depths-check'))


def choice_row(b, row, t, targets=None):
    title, starting, first, second = row
    b.line(L, t, R, t, BRASS, .65)
    b.text(title, L, t + 22, 'Ser', 19, INK, maxw=U)
    y = b.para(starting, L, t + 30, U, 'Text', 13.5, 16.2)
    ends = []
    for index, (x, offer) in enumerate(((L, first), (M + 12, second))):
        label, detail = offer
        width = COL - 76 if targets else COL
        b.text(label, x, y + 17, 'Ser', 14.1, b.acc, maxw=width, fit=bool(targets))
        ends.append(b.para(detail, x, y + 25, COL, 'Text', 13.1, 15.7))
        if targets:
            target = targets[index]
            page = target['here']
            location = f"{b.num(page):03d} · view {target['num']:02d}"
            b.text(location, x + COL, y + 17, 'Demi', 9.8, b.acc, 'r')
            frame_link(b, x, y + 4, COL, 18, page, 'decision-' + frame_key(target))
    b.line(M, y + 6, M, max(ends) - 5, FAINT, .5)
    return max(ends)


def choices(b, group):
    if group == 'work':
        y = figure(b, '#decisions', L + 47, 149, U - 94,
                   'The sidebar lists eleven pairs. Choose Play at the decision to take over in JOURNAL.html.')
        y += 17
    elif group == 'gods':
        y = max(
            figure(b, 'stag-public/case-11-3-terms', L + 30, 162, 205,
                   'Right of passage. Read the due payment and both changes in standing before signing.', lcd=True),
            figure(b, 'moth-own-lamp/case-17-3-terms', R - 235, 162, 205,
                   'Ada’s lamp. The terms on this quote ask for Glass.', lcd=True),
        ) + 21
    else:
        y = 157
    pairs = b.p.get('journey_pairs')
    for i, row in enumerate(DECISIONS[group]):
        y = choice_row(b, row, y, pairs[i] if pairs else None) + 17
    if group == 'cases':
        for x, shot, label in (
            (L + 62, 'public-uphold/quote-commute', '$4 after public wages'),
            (R - 187, 'private-commute/quote-commute', '$6 after the guarantee'),
        ):
            figure(b, shot, x, y + 1, 125, label, lcd=True)
    elif group == 'gods':
        b.note('Both answers to each hearing award the same heirloom. Read its terms after filing, then check the resolve forecast for your chosen path.',
               top=701, bottom=748, label='The award')
    elif group == 'trials':
        t = y + 6
        for index, (shot, label) in enumerate((
            ('bell-clock/six-shifts-quoted', 'Still Clock · before use'),
            ('warden/trial-2', 'Warden · second trial'),
            ('stag-crown-tribute/trial-3', 'Usurper · last trial'),
        )):
            figure(b, shot, L + 4 + index * 191, t, 170, label, lcd=True)
    if group == 'work':
        jumps(b, 769, ('Change the Glass quantity', 'journal-glass'), ('Civic choices · spoilers', 'journal-hearings'))
    elif group == 'cases':
        jumps(b, 795, ('Find saved city visits', 'journal-city'), ('Old Gods choices · spoilers', 'journal-bonds'))
    elif group == 'gods':
        jumps(b, 769, ('Find saved Old Gods visits', 'journal-old-gods'), ('Ascent choices · spoilers', 'journal-ascent'))
    else:
        jumps(b, 769, ('Read resolve and harm', 'summit-resolve'), ('Save your own outcome', 'journal-transfer'))


def draw(b, p):
    b.heading()
    view = p['view']
    if view == 'visits':
        visit_list(b, p['group'])
    elif view == 'choices':
        choices(b, p['group'])
    else:
        {
            'start': start, 'visit': visit, 'controls': controls, 'transfer': transfer,
            'screen': screen, 'features': features, 'glass': glass,
        }[view](b)
    b.footer()


if __name__ == '__main__':
    book = pages()
    for index, p in enumerate(book):
        p.update(sec='journal', rn='XII', chap='journal-start', colour=PINE)
        if index + 1 < len(book):
            next_page = book[index + 1]
            p['next'] = (next_page['id'], next_page['title'])
    printer = Printer(book, OUT / 'visitbook.pdf', draft=True)
    for number, p in enumerate(book, 1):
        printer.start(p, number, level=0)
        draw(printer, p)
        printer.finish()
    printer.save()
