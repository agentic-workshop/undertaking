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
  ('Preview 1','New patrol with Cato on duty',(62,2,0,0,0)),
  ('Preview 2','Vacant steward post',(34,7,13,3,7)),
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
  ['Miss Cato manages Red Abbey. A patrolman arrives with mud up to his knees. “All quiet,” he says. Cato pays him in full.',
   '“We pay for the watch,” she says, “even when the only thing it catches is mud.” The lesson starts with two patrol checks left.'],
  [('abbey-first-check','Check my mine or play the patrol lesson'),
   ('abbey-works','Compare permanent defences'),
   ('officer-own-save','Develop an officer in my own save'),
   ('officer-careers','Play the Lamp Round lesson')])

 leaf('abbey-first-check','Read the patrol count',
  'A patrol covers two scheduled checks, even if both are quiet. A trip uses a check only when one is due.',
  ['!Computer lesson|1|In *LESSONS.html*, open *Two quiet watches*. Click *Play lesson*. Click the game. Press *A*. Choose *Resume the House*. Check *Red Abbey*, *Shift 16* and *Miss Cato*.',
   '2|Open *Mine sheet*. Press *Right* twice for *Risk*. Choose *Compare chances and cover*. At Shift 16 all 64 possible results are quiet.',
   '3|Read page {abbey-second-check} first. Press *B* twice. At Red Abbey, choose *Run one shift* three times. At *Shift 19*, reopen *Risk*. Scroll to *Permanent protection*. Check for *Patrols left 1*.'],
  pics=(('ra/03-local-forecast-before','At Shift 16, the next check is in 3 shifts. Two patrol checks remain.'),
        ('ra/04-first-check-used','At Shift 19, the second Risk screen shows Patrols left 1.')),
  kind='patrol-count',
  own_save=['!Your own campaign|1|Close the lesson if open. Resume your House. At your mine, press *Select*. On *Desk*, choose *Here*, then *Mine sheet*.',
            '2|Press *Right* twice for *Risk*. Choose *Compare chances and cover*. Read *Next check in* and *Patrol checks left*.',
            '3|Press *Right* for *Defences*. If none remain, choose *Two patrol checks $12*. An order that ends a shift can use one check now. Press *B* to cancel. To buy, choose *Sign*. Check *Patrols left*. Close the receipt. Press *B* twice to leave.'])

 side('abbey-second-check','Pay wages through the next check',
  'Red Abbey needs $26 for 13 shifts of wages. At Shift 19, the pit till has only $22.',
  ('ra/05-send-pay-money','Time 1/4 shows how long signing takes. Used 2/4 means two quarters of this shift have already passed.'),
  ('ra/07-local-forecast-after','At Shift 32, no patrol checks remain. The next service check is in 13 shifts.'),
  ['!Fund the pit till|1|Press *B* until the Red Abbey menu shows *Mine works*. For the $2 *Away payroll*, open *Hands, rigs and coal*. Press *B* to return. Choose *Mine works*. Choose *Send to pit $24*. Choose *Sign* to fund the pit.',
   '!Run to Shift 32|2|Press *Select*. From *Desk*, press *Right* twice for *Works*. Choose *Run the works*. Choose *Run three shifts* four times. Choose *Run one shift* once. Check for *Shift 32*.',
   '!Read the result|3|Press *Select*. Go to *Desk*. Choose *Here Red Abbey*. Open *Mine sheet*. Press *Right* twice for *Risk*. Choose *Compare chances and cover*. Check for *Patrol checks left 0*. The second check was quiet.',
   'Darkness 4, Wilds 7 and Crime 1 use 12 tickets. Politics uses 0. The other 52 are quiet.'],
  ('If the pit is short','If the pit has no income, keep cash for repairs first. Divide the rest by Away payroll. Round down. Run at most that many shifts.'),reverse=True)

 leaf('abbey-tickets','Compare patrol and steward cover',
  'Each grid has 64 tickets for one service check at Shift 32. Open a quote to compare its effect.',
  ['1|From *Forecast*, press *Right* for *Defences*. Open *Two patrol checks $12*. Preview 1 keeps Cato on duty. Darkness drops from 4 to 2. Wilds and Crime fall to 0. Press *B* (*X* on a keyboard) to leave the quote unsigned.',
   '2|Open *Choose a steward*. Open *Recall from duty* to preview a vacant post. In preview 2, all four dangers increase. *Repair authority* falls from 3 to 0. Press *B* to leave the quote unsigned. Press *B* again for *Defences*.',
   'A steward runs the site while you are away. Cato can fix faults of severity 3 or less if the pit can pay. Keep enough cash in the pit till for repairs.'],
  tip=('Before a four-shift trip','The forecast says the check is in 13 shifts. You can wait to buy cover if you return in four shifts.'),
  kind='defence-tickets')

 side('abbey-works','Compare permanent defences',
  'Continue Two quiet watches at Shift 32. Miss Cato already has a shaft lamp rail at Red Abbey. Check what it protects and which other work it blocks.',
  ('ra/08-defences-darkness','On Defences, With steward compares Darkness odds with and without Cato. Lasting work shows the lamp rail’s effect.'),
  ('ra/11-lamp-built','Built means the lamp rail is in place. Blocked means you cannot install the iron grille as well. You can still choose a separate defence below.'),
  ['At Shift 32 the patrol has ended. Read *Lasting work*. The lamp rail takes Darkness from 20 to 4 in 64.',
   '1|From *Defences*, choose *See fit and conflict*. Check for *Shaft lamp rail Built* and *Iron shaft grille Blocked*. The lamp rail covers Darkness and blocks the grille for Wilds. *Wage court $16* covers Politics and conflicts with *Pay chest vault $18* for Crime. You can build one work from each pair.',
   '!Preview the next grade|2|Press *B* until you return to Red Abbey. Choose *Service & patrols*. Press *Right* for *Protection*. Choose *Review investment*. The $20 upgrade lowers Darkness from 4 to 2 and Wilds from 7 to 5. It stays with the holding. Press *B* to close the quote.'],
  ('Compare the effects','The grade upgrade reduces several dangers. The lamp rail removes more Darkness tickets at Red Abbey.'),reverse=True)

 pic('abbey-from-town','Read a forecast from town',
  'Computer lesson. The town forecast leaves out active patrols. Check the forecast at the mine to see their effect.',
  ('mail/03-remote-forecast-without-patrol','The town view at Shift 17 leaves active patrols out. It shows Wilds 9 in 64. Before the trip, the site view showed Wilds 0 in 64 at Shift 16.'),
  ['1|Click *Reset lesson* in *Two quiet watches*. Wait for the title screen. Press *A*. Choose *Resume the House*. At Red Abbey, open *Regional map*. Press *Right* twice. Press *Down* to highlight *Saint Orra*. Press *A*. Choose *Set out*.',
   '2|At *Shift 17*, press *Select*. From *Desk*, press *Right* twice for *Works*. Scroll to *Mines and wards*. Move past *Titles & signed reports*. Choose *Red Abbey* from the mine list below it. Press *Right* twice for *Risk*. Choose *Compare chances and cover*.',
   'The odds in town omit patrols and include permanent works. For the last filed report, choose *Dated statement*. Check *Filed shift 16* and *Report age 1 shift*. Press *B* for the forecast. Press *B* twice for *Works*.',
   '!Before a longer trip|Visit your holding. Check who is in charge. Check that the till can cover wages and repairs. Read the countdown to the next check.'],
  ('Travel and patrols','The ride to Saint Orra takes one shift. Both patrol checks remain. If keyboard input fails after a reset, click the game screen.'),width=279,beside=2)

 leaf('officer-hire','Compare hire quotes',
  'Compare the candidates in your main campaign on either device, or in the town lesson. The quotes are free to read.',
  ['1|Press *Select*. From *Desk*, press *Right* for *Staff*. Choose *Search the hiring hall*. Check *Seats open* before you hire.',
   '2|Use *Left* and *Right* to change trades. On deed 51A7, look for Dorn under *Mine* and Finch under *Ward*. Open each interview. Choose *Review retainer*. Check the fee and *Time*. Press *B* twice to return to the hall.',
   '3|To hire in your own save, reopen the retainer quote. Choose *Sign* for the candidate you want. On the receipt, open *Choose an appointment* or press *B* to leave. Use page {officer-own-save} to check the post before you appoint.'],
  tip=('Before a hire or transfer','A hire fills an open officer seat. An appointment fills a working post. The officer’s old post becomes vacant after a transfer.'),
  kind='hiring-choices')

 pic('officer-own-save','Develop an officer in your save',
  'For Lamp Round, check the mine post, level 1, Lieutenant and Ventilation I. Use a Mine officer or an officer with Methodical.',
  ('supplemental/inez-shaw-promotion-quote','Example for a Retained officer. Lieutenant requires 8 XP and costs $8. The quote shows the extra authority and time.'),
  ['!Read the officer’s record|1|Press *Select*. From *Desk*, press *Right* for *Staff*. Choose *Company register*. Choose an officer. Open *Read complete sheet*. Press *Right* for *Work*. Compare Mine, Rail and Ward authority. Press *B* for the officer’s record.',
   '!Appoint and promote|2|The working post is where the officer serves. To move them, open *Choose a working post*. Choose your leased mine. Read *On file* and *Incoming*. *Vacates* names the post they leave. *Sign* costs $0 and one quarter. Press *B* twice from the receipt.',
   'Officers earn XP on productive shifts. At 24 XP they reach level 2. Their quirk changes their scores. At a mine they also gain Mine craft. To change rank, open *Review promotion*. Check the XP and fee. Choose *Sign* if you qualify. Press *B* to close the quote or receipt.',
   '!Assign Lamp Round|3|Open *Choose tactical kit*. On *Orders*, open the [i] line for *Lamp Round*. Check *Post*, *Rank*, *Service level* and *Patent*. These are minimum requirements.',
   'Press *B* for *Orders*. If you hold Ventilation I, skip the studies. Otherwise choose *Study Ventilation I*. Buy Drainage I first if you see *Study Drainage*. Get the price in *Review purchase*. Press *B* twice after each receipt.',
   'In *Orders*, choose *Review selection*. Check which order you will replace. Choose *Sign* for $0 and one quarter. Press *B* to close the receipt. Check *Set and in service*.'],
  ('Leave these screens','Press B to return through the officer record and Staff. From the mine, use the Risk forecast on page {abbey-first-check} to compare Darkness.'),width=178,beside=2)

 pic('officer-careers','Read Shaw’s officer record',
  'Computer lesson. Shaw runs Nine Bells and holds a House office alongside her working post.',
  ('lamp/03-shaw-rank-and-office','At the start, Shaw is a level 1 Lieutenant with 16 XP. Her office is Master of Works.'),
  ['!Load A House patent|1|If a lesson is open, click *Close lesson*. In *LESSONS.html*, click *Play lesson* for *A House patent*. Click the game screen. Press *A* at the title. Choose *Resume the House*. At Saint Orra, press *Select*. On *Desk*, check *Shift 16* and *1/4 elapsed*.',
   '!Read the next rank|2|From *Desk*, press *Right* for *Staff*. Choose *Company register*. Choose *Inez Shaw*. Choose *Review promotion*. Check *Bestow Captain*, *Experience 16 / 28* and the $16 fee. She needs 12 more XP. Press *B* to leave the quote unsigned. She already has the rank, level and trade for Lamp Round. She still needs Ventilation I.',
   '*Master of Works* adds 1 Mine and 1 Rail authority across the House. In *Read complete sheet*, choose the *Work* tab to see Shaw’s authority. Press *B* to return to Shaw’s record.'],
  ('Keep this lesson open','Use the same save through page {lamp-round-service}. Leave the promotion unsigned to keep all $39 for the studies.'),width=250,beside=1)

 pair('lamp-round','Unlock Lamp Round',
  'Budget $39 and three quarters. Drainage I costs $15. Ventilation I costs $24. Assigning Lamp Round costs $0 and one quarter.',
  ('lamp/04-lamp-round-locked','From Staff, choose Company register, Inez Shaw and Choose tactical kit. In Orders, find Study Ventilation I.'),
  ('lamp/07-ventilation-24','Ventilation I uses the last $24 and one quarter.'),
  ['1|In *A House patent*, press *Select*. From *Desk*, press *Right* twice for *Works*. Choose *Danger forecast*. Check that Darkness at *Nine Bells* is *3 in 64*.',
   '!Buy Drainage I|2|Press *Select*. From *Desk*, press *Right* for *Staff*. Choose *Company register*. Choose *Inez Shaw*. Open *Choose tactical kit*. In *Orders*, choose *Study Ventilation I*. Choose *Study Drainage*. Choose *Review purchase*. Check the $15 price. Choose *Sign*.',
   '!Buy Ventilation I|3|Press *B* to close the receipt. Press *B* again to return to Ventilation I. Choose *Review purchase*. Check the $24 price. Choose *Sign*. Press *B* to close the receipt. Press *B* again to return to Shaw’s orders.'],
  ('Check the study before the order','The lesson starts 1/4 into the shift. The studies use two quarters. Assigning Lamp Round uses the final quarter.'),width=240)

 pair('lamp-round-service','Put Lamp Round in service',
  'Ventilation I reduces Darkness at every holding. Lamp Round adds protection only at the mine where Shaw serves.',
  ('lamp/09-nine-bells-with-patents','At Shift 16, Ventilation I alone reduces Darkness at Nine Bells from 3 to 1 in 64.'),
  ('lamp/10-lamp-round-in-service','Set and in service confirms that Shaw is using Lamp Round at Nine Bells.'),
  ['1|Press *Select*. From *Desk*, press *Right* twice for *Works*. Choose *Danger forecast*. Check that Darkness at *Nine Bells* is *1 in 64*.',
   '!Assign Lamp Round|2|Assigning the order costs $0 and ends *Shift 16*. Press *Select*. From *Desk*, press *Right* for *Staff*. Choose *Company register*. Choose *Inez Shaw*. Open *Choose tactical kit*. Press *Left* if *Drills* is open. Under *Lamp Round* in *Orders*, choose *Review selection*. Choose *Sign*. Press *B* to close the receipt. Check for *Set and in service*.',
   '!Check the effect of Lamp Round|3|At *Shift 17*, return to *Danger forecast*. In this lesson, Darkness is *0 in 64* at Nine Bells. Wilds and Crime each remain at *2 in 64*.',
   'In *Orders*, choose the order’s [i] line. Read *Post*. Lamp Round needs a mine. Ward Hearing needs a ward.'],
  ('Leave the lesson','Click Close lesson. For another job, return to page {own-house}. For the Council, turn the page.','own-house'),width=237)
