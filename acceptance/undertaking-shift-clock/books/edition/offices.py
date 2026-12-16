from first_shift import *
from portrait_insets import draw_inset


def _ticket_mark(b,x,y,kind,r):
 colours=(PINE,'593675','984518','a13937','2f6482')
 colour=colours[kind]
 if kind==0:
  b.dot(x,y,r*.76,None,colour,1)
 elif kind==1:
  b.diamond(x,y,r,colour)
 elif kind==2:
  b.poly([(x,y-r),(x+r,y+r*.75),(x-r,y+r*.75)],colour)
 elif kind==3:
  b.rect(x-r*.75,y-r*.75,r*1.5,r*1.5,colour)
 else:
  b.dot(x,y,r*.76,colour)


def _patrol_count(b,p):
 t=mast(b,p)
 own=p['own_save']
 height=prose(b,own,0,0,U-26,14.55,18.7,gap=6,draw=False)+20
 b.rect(L,t,U,height,mix(PAPER,b.acc,.066))
 b.rect(L,t,2.25,height,b.acc)
 prose(b,own,L+13,t+10,U-26,14.55,18.7,gap=6)
 top=t+height+16
 col=(U-20)/2
 bottom=max(figure(b,shot,L+i*(col+20),top,col,199,i+1) for i,shot in enumerate(p['pictures']))
 bodyfit(b,p['body'],L,bottom+13,U,tipline(b,p),goal=15.6,minimum=14.2,method='top',gap=9)
 foot(b)


def _defence_tickets(b,p):
 t=mast(b,p)
 panels=(
  ('Keep Cato','Current cover at Shift 32',(52,4,7,0,1)),
  ('Cato + new patrol','Preview a second patrol',(62,2,0,0,0)),
  ('No steward','Preview a vacant post',(34,7,13,3,7)),
 )
 tile=13.9
 for i,(title,note,counts) in enumerate(panels):
  mid=L+(i+.5)*U/3
  b.text(title,mid,t+24,'Ser',18,INK,'c')
  b.text(note,mid,t+44,'Sans',11.1,MUTED,'c')
  b.rect(mid-64,t+55,128,128,PARCH)
  marks=[j for j,n in enumerate(counts) for _ in range(n)]
  assert len(marks)==64
  for k,kind in enumerate(marks):
   _ticket_mark(b,mid+((k%8)-3.5)*tile,t+119+((k//8)-3.5)*tile,kind,5.7)
  b.text(f'{counts[0]} quiet in 64',mid,t+208,'TextB',16,PINE,'c')
 b.line(L,t+223,R,t+223,FAINT,.58)
 legend=('Quiet','Darkness','Wilds','Politics','Crime')
 for i,label in enumerate(legend):
  x=L+(i+.5)*U/5
  _ticket_mark(b,x-30,t+245,i,6)
  b.text(label,x-15,t+249.3,'Demi',11.15,TYPE)
 b.line(L,t+265,R,t+265,FAINT,.58)
 limit=tipline(b,p)
 bodyfit(b,p['body'],L,t+285,U,limit,goal=16.1,method='top',gap=13)
 foot(b)


def _hiring_choices(b,p):
 t=mast(b,p)
 col=(U-24)/2
 cards=[
  (16,'hall/interview-16','Otto Dorn','Mine 4  •  $12',
   'At level 2, Trackwise adds 1 Rail authority and subtracts 1 Mine authority.'),
  (7,'hall/interview-07','Miss Finch','Ward 4  •  $15',
   'At level 2, Restless adds 1 Rail authority and subtracts 1 Ward authority.'),
 ]
 bottoms=[]
 for i,(officer,shot,name,terms,caption) in enumerate(cards):
  x=L+(col+24)*i
  draw_inset(b,officer,x+3,t+5,75)
  b.text(name,x+95,t+37,'Ser',20.4,INK)
  b.cap(terms,x+95,t+57,9.8,b.acc,sp=1.1)
  bottoms.append(figure(b,(img(shot),caption),x,t+98,col,207))
 y=max(bottoms)
 b.line(L,y+13,R,y+13,FAINT,.58)
 limit=tipline(b,p)
 bodyfit(b,p['body'],L,y+29,U,limit,goal=16.1,method='top',gap=12)
 foot(b)


def offices():
 types['patrol-count']=_patrol_count
 types['defence-tickets']=_defence_tickets
 types['hiring-choices']=_hiring_choices
 ch('red-abbey','Patrols and officers',
    'Check danger, protect a mine and give an officer an order.','The House')
 story('red-abbey','Patrols and officers',
  'Find out how long a patrol lasts and what your steward can do.',
  '@officer5',
  ['The mine rolls for trouble at set times. A patrol covers the next two rolls. '
   'In Two quiet watches, compare three ways to protect Red Abbey.',
   'In A House patent, check Inez Shaw’s rank and assign Lamp Round. '
   'Her crew checks the lamps and lowers Darkness at her mine.'],
  [('abbey-first-check','Check your mine or practise at Red Abbey'),
   ('officer-own-save','Develop an officer in your campaign'),
   ('officer-careers','Practise Lamp Round at Nine Bells'),
   ('election-list','Continue to the Council checklist')])

 leaf('abbey-first-check','Read the patrol count',
  'A patrol covers two scheduled checks, even if both are quiet. A trip uses a check only when one is due.',
  ['!Computer lesson|1|In *LESSONS.html*, open *Two quiet watches*. Click *Play lesson*. Click the game. Press *A*. Choose *Resume the House*. Check *Red Abbey*, *Shift 16* and *Miss Cato*.',
   '2|Open *Mine sheet*. Press *Right* twice for *Risk*. Choose *Compare chances and cover*. At Shift 16 all 64 possible results are quiet.',
   '3|Read page {abbey-second-check} first. Press *B* twice. At Red Abbey, choose *Run one shift* three times. Check for 19 below the brass dial. Open *Mine sheet*, then *Risk*. Scroll to *Permanent protection*. Check *Patrols left 1*.'],
  pics=(('ra/03-local-forecast-before','Forecast, Shift 16. Next check in 3 office shifts. Patrols left 2.'),
        ('ra/04-first-check-used','Mine sheet, Risk tab, Shift 19. Permanent protection shows Patrols left 1.')),
  kind='patrol-count',
  own_save=['!Your own campaign|1|Resume your House on cartridge or in *Undertaking.html*. At your mine, press *Select*. On *Desk*, choose *Here*, then *Mine sheet*.',
            '2|Press *Right* twice for *Risk*. Choose *Compare chances and cover*. Read *Next check in* and *Patrols left*.',
            '3|Press *Right* for *Defences*. At zero patrols, choose *Two patrol checks $12*. '
            'If a check is due when you sign, it can use one patrol right away. Press *B* to cancel or choose *Sign* to buy. '
            'Check *Patrols left*. Press *B* to close the receipt. Press *B* twice to leave the forecast.'])

 side('abbey-second-check','Pay wages through the next check',
  'This lesson starts with a cold boiler and an idle drill at Red Abbey. At Shift 19, $22 covers eleven shifts at $2 each.',
  ('ra/05-send-pay-money','Time 1/4 is the time to sign. Used 2/4 means two quarters have passed. Read 19 below the brass dial.'),
  ('ra/07-local-forecast-after','At shift 32, check Patrols left 0. The next check is in 13 office shifts.'),
  ['!Fund the pit till|1|Press *B* until Red Abbey shows *Mine works*. Open *Hands, rigs and coal*. Check *Away payroll $2*. '
   'Press *B*. Choose *Mine works*, then *Send to pit $24*. Choose *Sign*. That raises the till to $46. The next 13 shifts cost $26 in wages.',
   '!Run to Shift 32|2|Press *Select*. From *Desk*, press *Right* twice for *Works*. Choose *Run the works*. Choose *Run three shifts* four times. Choose *Run one shift* once. Check for *Shift 32*.',
   '!Read the result|3|Press *Select*. Go to *Desk*. Choose *Here Red Abbey*. Open *Mine sheet*. Press *Right* twice for *Risk*. Choose *Compare chances and cover*. Check *Patrols left 0*. The second check was quiet.',
   'At shift 32, Darkness has 4 chances in 64, Wilds has 7 and Crime has 1. Politics has 0. The screen shows *Quiet 52 in 64*.'],
  ('If the pit is short','If the pit has wages and no income, keep cash for repairs first. Divide the rest by Away payroll. Round down. Run at most that many shifts.'),reverse=True)

 leaf('abbey-tickets','Compare patrol and steward cover',
  'Each grid has 64 tickets for one service check at Shift 32. Open a quote to compare its effect.',
  ['1|From *Forecast*, press *Right* for *Defences*. Open *Two patrol checks $12*. With Cato and fresh patrols, Darkness drops from 4 to 2. Wilds and Crime fall to 0. Press *B* to cancel.',
   '2|Open *Choose a steward*. Open *Recall from duty*. With a vacant post, all four dangers increase. *Repair authority* falls from 3 to 0. Press *B* to cancel. Press *B* again for *Defences*.',
   'Cato can fix faults rated 3 or less if the pit can pay. To check, press *Left* for *Forecast*. Open *How repairs are priced*. Press *B*, then *Right* for *Defences*.'],
  tip=('Before a four-shift trip','The forecast says the check is in 13 shifts. You can wait to buy cover if you return in four shifts.'),
  kind='defence-tickets')

 side('abbey-works','Compare permanent defences',
  'At Shift 32, compare two pairs. Choose a lamp rail or an iron grille. Choose a wage court or a pay chest vault. You can also upgrade the grade.',
  ('ra/08-defences-darkness','On Defences, With steward compares Darkness odds with and without Cato. Lasting work shows the lamp rail’s effect.'),
  ('ra/11-lamp-built','Built means the lamp rail is in place. Blocked means you cannot install the iron grille as well. You can still choose a separate defence below.'),
  ['At Shift 32 the patrol has ended. Read *Lasting work*. The lamp rail takes Darkness from 20 to 4 in 64.',
   '1|From *Defences*, choose *See fit and conflict*. Check for *Shaft lamp rail Built* and *Iron shaft grille Blocked*. '
   'You already have the rail. You can still review *Wage court $16* for Politics or *Pay chest vault $18* for Crime.',
   '!Preview the next grade|2|Press *B* until you return to Red Abbey. Choose *Service & patrols*. Press *Right* for *Protection*. Choose *Review investment*. The $20 upgrade lowers Darkness from 4 to 2 and Wilds from 7 to 5. It stays with the holding. Press *B* to close the quote.'],
  ('Compare the effects','The grade upgrade reduces several dangers. The lamp rail removes more Darkness tickets at Red Abbey.'),reverse=True)

 pic('abbey-from-town','Read a forecast from town',
  'Use the town figure to estimate risk without patrols. Check the patrol count and covered odds at the mine.',
  ('mail/03-remote-forecast-without-patrol','Town forecast, Shift 17. Wilds is 9 in 64.'),
  ['1|Read the save box before resetting *Two quiet watches*. At the title screen, press *A*. Choose *Resume the House*. '
   'At Red Abbey, open *Regional map*. Press *Right* twice. Press *Down* for *Saint Orra*. Press *A*. Choose *Set out*.',
   '2|At *Shift 17*, press *Select*. From *Desk*, press *Right* twice for *Works*. Scroll to *Mines and wards*. Move past *Titles & signed reports*. Choose *Red Abbey* from the mine list below it. Press *Right* twice for *Risk*. Choose *Compare chances and cover*.',
   'The one-shift ride leaves both patrol checks. For last shift’s report, choose *Dated statement*. '
   'Check *Filed shift 16* and *Report age 1 shift*. Press *B* for the forecast. Press *B* twice for *Works*.',
   'To compare odds from the same shift, use the ticket grids on page {abbey-tickets}.'],
  ('Before you reset','Reset lesson discards this copy. To keep it, use Save to cartridge. Choose Export lesson .sav from the book button.','practice'),
  next=('officer-hire','Compare hires in your campaign'),width=279,beside=2)

 leaf('officer-hire','Compare hire quotes',
  'Compare the candidates in your main campaign on either device, or in the town lesson. The quotes are free to read.',
  ['1|Press *Select*. From *Desk*, press *Right* for *Staff*. Choose *Search the hiring hall*. *Free seats* counts staff places left.',
   '2|Use *Left* and *Right* to switch trades. Mine officers run pits. Rail officers oversee routes. Ward officers look after city districts. '
   'On deed 51A7, find Dorn under *Mine* and Finch under *Ward*. At each interview, choose *Review retainer*. '
   'Check the fee and *Time*. Press *B* twice to return to the hall.',
   '3|To hire in your own save, reopen the retainer quote. Choose *Sign* for the candidate you want. On the receipt, open *Choose an appointment* or press *B* to leave. Use page {officer-own-save} to check the post before you appoint.'],
  tip=('Meet the seven candidates','In the Hiring Hall, go to the fourth tab, Portraits. Use Up or Down to turn the portraits. Choose Open interview to read the officer’s terms.'),
  kind='hiring-choices')

 pic('officer-own-save','Develop an officer in your save',
  'Lamp Round needs a mine post, level 1, Lieutenant and Ventilation I. Choose a Mine officer or one with Methodical.',
  ('supplemental/inez-shaw-promotion-quote','Promotion quote for step 2. Lieutenant needs 8 XP and costs $8.'),
  ['!Read the record|1|Press *Select*. In *Staff*, choose *Company register* and an officer. Open *Read complete sheet*. Press *Right* for *Work*. See the officer’s authority. '
   'A post is their job. Levels come from experience. Rank comes from promotion. Craft improves through work in that trade.',
   '!Set the post and rank|2|Press *B* for the record. Open *Choose a working post*. Choose your leased mine. Check *Vacates* for the post they will leave. '
   'Sign for $0 and one quarter. Press *B* twice. Open *Review promotion*. Check XP and the fee. Sign if you need Lieutenant or higher. Press *B* to return.',
   '!Check and assign the order|3|Open *Choose tactical kit*. In *Orders*, choose the [i] line for *Lamp Round*. Check *Post*, *Rank*, *Service level* and *Patent*. '
   'If the officer needs a different trade or quirk, choose another officer in the register.',
   'Press *B* for *Orders*. If needed, choose *Study Ventilation I*. Buy Drainage I first if you see *Study Drainage*. Read prices in *Review purchase*. Press *B* twice after each receipt.',
   'In *Orders*, choose *Review selection*. Sign for $0 and one quarter. Press *B* to close the receipt. Check *Set and in service*.'],
  ('Leave these screens','Press B to return through the officer record and Staff. From the mine, use the Risk forecast on page {abbey-first-check} to compare Darkness.'),width=178,beside=2)

 pic('officer-careers','Read Shaw’s officer record',
  'Computer lesson. Shaw runs Nine Bells and holds a House office alongside her working post.',
  ('lamp/03-shaw-rank-and-office','At the start, Shaw is a level 1 Lieutenant with 16 XP. Her office is Master of Works.'),
  ['!Load A House patent|1|If a lesson is open, save and export it before closing if you want to keep it. '
   'In *LESSONS.html*, click *Play lesson* for *A House patent*. Click the game. Press *A* at the title. Choose *Resume the House*. At Saint Orra, press *Select*. On *Desk*, check *Shift 16* and *1/4 elapsed*.',
   '!Read the next rank|2|Keep the promotion unsigned for this run. From *Desk*, press *Right* for *Staff*. Choose *Company register*, then *Inez Shaw*. '
   'Open *Review promotion*. *Bestow Captain* would cost $16 and needs 12 more XP. Press *B* to cancel. Shaw still needs Ventilation I for Lamp Round.',
   '*Master of Works* adds 1 Mine and 1 Rail authority across the House. In *Read complete sheet*, choose the *Work* tab to see Shaw’s authority. Press *B* to return to Shaw’s record.'],
  ('Keep this lesson open','Use the same save through page {lamp-round-service}. Leave the promotion unsigned to keep all $39 for the studies.'),width=250,beside=1)

 pair('lamp-round','Unlock Lamp Round',
  'Preview both patents for free. This run spends $39 and three quarters to buy the patents and set the order.',
  ('lamp/04-lamp-round-locked','From Staff, choose Company register, Inez Shaw and Choose tactical kit. In Orders, find Study Ventilation I.'),
  ('lamp/07-ventilation-24','Ventilation I uses the last $24 and one quarter.'),
  ['1|In *A House patent*, press *Select*. From *Desk*, press *Right* twice for *Works*. Choose *Danger forecast*. Check that Darkness at *Nine Bells* is *3 in 64*.',
   '!Buy Drainage I|2|Press *Select*. From *Desk*, press *Right* for *Staff*. Choose *Company register*. Choose *Inez Shaw*. Open *Choose tactical kit*. In *Orders*, choose *Study Ventilation I*. Choose *Study Drainage*. Choose *Review purchase*. Check the $15 price. Choose *Sign*.',
   '!Buy Ventilation I|3|Press *B* to close the receipt. Press *B* again to return to Ventilation I. Choose *Review purchase*. Check the $24 price. Choose *Sign*. Press *B* to close the receipt. Press *B* again to return to Shaw’s orders.'],
  ('Three quarters left in Shift 16','Drainage I costs $15 and one quarter. Ventilation I costs $24 and one quarter. Lamp Round costs $0 and the final quarter.'),width=240)

 pair('lamp-round-service','Put Lamp Round in service',
  'Ventilation I reduces Darkness at every holding. With Lamp Round, Shaw’s crew tends the lamps at her own mine.',
  ('lamp/09-nine-bells-with-patents','At Shift 16, Ventilation I alone reduces Darkness at Nine Bells from 3 to 1 in 64.'),
  ('lamp/10-lamp-round-in-service','Set and in service confirms that Shaw is using Lamp Round at Nine Bells.'),
  ['1|Press *Select*. From *Desk*, press *Right* twice for *Works*. Choose *Danger forecast*. Check that Darkness at *Nine Bells* is *1 in 64*.',
   '!Assign Lamp Round|2|Assigning the order costs $0 and ends *Shift 16*. Press *Select*. From *Desk*, press *Right* for *Staff*. Choose *Company register*. Choose *Inez Shaw*. Open *Choose tactical kit*. Press *Left* if *Drills* is open. Under *Lamp Round* in *Orders*, choose *Review selection*. Choose *Sign*. Press *B* to close the receipt. Check for *Set and in service*.',
   '!Check the effect of Lamp Round|3|At *Shift 17*, return to *Danger forecast*. In this lesson, Darkness is *0 in 64* at Nine Bells. Wilds and Crime each remain at *2 in 64*.',
   'In *Orders*, choose the order’s [i] line. Read *Post*. Lamp Round needs a mine. Ward Hearing needs a ward.'],
  ('Return to your campaign','Close lesson discards this copy. Export it first to keep it. Open Undertaking.html or return to your cartridge. Resume your House.','own-house'),
  next=('election-list','Continue to the Council checklist'),width=237)
