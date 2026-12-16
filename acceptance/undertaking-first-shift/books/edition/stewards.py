from first_shift import *

def departure(b,p):
 t=mast(b,p)
 items=[
 ('@cave','Will the rig still earn?','Choose Hands, rigs and coal. Open Stations. Check for Posted and a condition above zero. A worker at a broken drill still earns wages.','new-rig'),
 ('@mill','Can the boiler stay lit?','Open Fuel locker. Six sacks last three shifts at two per shift. For a remote order, use the bunker route below.','bid'),
 ('@desk','Can the pit pay its people?','Open Mine works. Check Arrears for unpaid bills. Leave enough in the pit for wages. Keep House cash for coal.','pay'),
 ('@rider','Who can handle trouble?','Check the steward’s name at the mine. Open Mine sheet. Go to Risk. Check the next danger and how many patrol checks remain.','abbey-first-check'),
 ('@mail','How old is this report?','Open Pit statement. Check Filed shift and Report age. If a rider is still on the way, the last sale may be missing.','statement'),
 ]
 h=107
 for i,(art,title,copy,pid) in enumerate(items):
  y=t+i*h
  b.line(L,y,R,y,FAINT,.5)
  b.frame(art,L+3,y+(h-135*dims(art)[1]/dims(art)[0])*.5,135,3)
  b.text(title,L+159,y+25,'Ser',16.3,b.acc,maxw=U-202,fit=True)
  b.text('%02d'%b.num(pid),R,y+24,'Demi',12.0,PINE,'r')
  end=b.para(copy,L+159,y+36,U-162,'Text',14.6,17.65)
  if end>y+h-3:b.fail('departure',i,end-y)
  b.link(L,y,U,h-1,pid)
 tipline(b,p);foot(b)
types['departure']=departure

def stewards():
 ch('works','While you’re away','Keep two mines working.','Your fourth sitting')
 story('works','Keep two mines running',
  '“How long will you be away?” asks Inez. “We have five sacks of coal. That gives you two shifts.”',
  '@pit',
  ['Red Abbey produces Cinder. If you lease it, your House can collect Cinder without buying it in town. Both mines will need wages and coal.',
   'Buy fuel first. If you studied Haulage I, fit a fast cart. Then set a limit on automatic coal purchases.',
   'Continue after the tally box. Your cash and fuel can differ from ours. For optional computer practice, load Back from town on page {practice}.'],
  [('first-note','Pay for coal and track'),('departure','Check the mine before you travel'),('fund-lease','Lease Red Abbey from the Shift 9 save')])
 pair('first-note','Reserve cash for coal and rail',
  'Keep the loan open. Buy fuel before you improve the track. Our House starts Shift 7 with $39. On the coal route, use your own balance.',
  ('w/founding-note-before','The Bank has received $36. Due $40 is the rest of the $76 you agreed to repay.'),
  ('w/four-sacks-quote','Four sacks cost $8. This leaves the House $31, enough to send $24 to the pit.'),
  ['1|At *Nine Bells*, choose *Mine works*. Choose *Opening agreement*. Check *Due*. The option *Settle now* pays the full amount from House cash. Press *B* to leave the loan open.',
   '2|Choose *Crew and fuel*. Choose *Fuel locker*. Choose *Buy coal x4*. Check the total. Choose *Sign*. Check the bunker. We have nine sacks. After an early verdict, three may remain. In that case, buy four more.',
   '3|Press *B* until you see *Mine works*. Without Haulage I, return to Nine Bells and use page {bid}. With Haulage I, check pit cash. At $34 or more, return to Nine Bells for page {cart}. If the pit has less, check House cash. If you can spare $24, choose *Send to pit $24*. Choose *Sign*. Return to Nine Bells.'],
   ('Check the pit till','The pit needs $24 in reserve and $10 for the cart. Our transfer left $7 in the House and $52 in the pit. If short, choose Run the works. Choose Work a gang. Check both balances.'))
 pair('cart','Fit a fast cart',
  'Haulage I improves every ordinary rail to 110% of its original speed. A section with FAST CART runs at 220%.',
  ('w/fit-fast-cart-quote','The pit has $52. After the reserve, it can spend $28. The fitting costs $10.'),
  ('w/fast-cart-operating-info','FAST CART at X 11 DEPTH 8 confirms that you upgraded this square. The other rails keep their current speed.'),
  ['1|Choose *Take command*. From the lift, press *Right* once. Press *Down* four times. Press *A*. Check for *RAIL* at *X 11 DEPTH 8*, between the shaft and the new drill.',
   '2|Choose *FAST CART $10*. Check the cost under *PLACE ORDER?* Press *A* to confirm. The pit pays $10.',
   '3|On the same square, press *A*. Choose *INFO*. Check for *FAST CART*. Press *B* twice to return to the mine. Press *B* once more to open Nine Bells.'],
  ('If you cannot fit it','HAULAGE IN PATENT BOOK means you need the study on page {study}. NEED 6 means the pit needs $6 more after its reserve.','study'))
 side('bid','Set up automatic coal orders',
   'A standing bid sets the coal price limit for one mine. The clerk checks it before each away shift, including shifts you finish in the pit books.',
   ('w/fuel-policy-quote','The clerk buys four sacks at a time. A $3 limit per sack caps the purchase at $12.'),
   ('w/fuel-policy-signed','Orders filled 0 means the rule is active but the clerk has bought no coal yet. The bunker has seven sacks.'),
   ['1|At Nine Bells, choose *Hands, rigs and coal*. Choose *Fuel locker*. Press *Right* for *Standing bid*. Choose *Up to $3 per sack*.',
    '2|Before each away shift, the clerk tries to buy four sacks if the bunker has two or fewer. The price must be $3 or less. The pit must be able to produce ore and pay wages.',
    '3|Check House cash. The clerk needs the price of four sacks plus *$12*. You can set this bid with $7. A delivery at $3 per sack needs *$24*.',
    '4|Choose *Sign*. This costs one quarter. Our order ended Shift 7. The House now has $33.'],
   ('If coal runs low during live play','Buy coal yourself in Fuel locker. The clerk checks the bid before an away shift. To cancel the rule, choose Withdraw standing bid.','cold'),reverse=True)
 pair('wages','Earn $6 while the mine works',
  'A paid job takes one shift. Your House receives your wages and any cash the mine can send during that shift.',
  ('w/gang-paid','The job pays $6. Nine Bells sends $12. House cash change shows the total of $18.'),
  ('w/founding-note-after','Due fell from $40 to $30. The Bank took $5 from each of two $20 sales.'),
  ['1|Press *Select*. Go to *Desk*. Choose *Here Nine Bells*. Choose *Mine works*. Choose *Run the works*. If *The shift bell* opens, press *A*.',
   '2|Choose *Work a gang +$6* once. Check *House cash change*. The crew sold four units for $20. Wages cost $3. The Bank took $5. The pit already had its $28 reserve, so it sent you $12.',
   '3|Press *B* to return to *Mine works*. Choose *Opening agreement*. Check the balance. The first sale paid the Bank $5 when the bid order ended Shift 7. The next sale paid it another $5 while you worked.'],
   ('Check before leaving','In this example, Shift 9 starts with $51 in the House, $28 in the pit and five sacks of coal. If you skipped Haulage or signed at a different time, check the next lease and fuel prices before leaving.'))
 leaf('departure','Before you leave the pit','Return to Nine Bells. Check these five items before you spend time on the road. Each row links to the instructions for that check.',kind='departure',
   tip=('Save before travelling','Press Start. Choose Save to cartridge. Wait for Signed and sealed. From town, open Works, then Titles & signed reports. Select your mine. The route to Coal bunker is on page {remote-coal}.','remote-coal'))
 pair('lease','Find Red Abbey on the map',
  'Check the price before you leave. Reading the offer costs nothing. Set out spends the travel time.',
  ('w/second-mine-objective','Find Red Abbey moves the pointer to the mine on the regional map.'),
  ('w/red-abbey-travel','The road is two map spaces long. The trip takes one shift. The lease costs $53.'),
  ['1|Press *Select*. Go to *Desk*. Choose *Lease a second mine*. If *The long game* opens, press *A*. Choose *Find Red Abbey*.',
   '2|Check the mine name. Press *A*. Read *Trip* and *Lease*. We have $51. We need $53 for the lease. We also need cash for coal.',
   '3|Press *B* to close the travel offer. Press *Select*. Go to *Desk*. Choose *Here Nine Bells*. Continue on page {fund-lease}. The next page is a separate practice trip.'],
  ('Allow for the next coal order','If you arrive with $60, a $53 lease leaves $7. The clerk cannot buy four sacks and keep $12 in reserve. Check the coal price first.','bid'),next=('fund-lease','Save for the lease'))
 side('away','Test the standing bid',
  'Optional computer test. To continue your campaign on either device, stay at Nine Bells. Go to page {fund-lease}.',
  ('r/red-abbey-arrived','The lease includes a drill and $28 in the new pit. You can work for pay here before you buy.'),
  ('r/standing-bid-filled','Orders filled 1 means one delivery. All pits paid $12 totals what the House spent on automatic deliveries to all mines.'),
  ['1|In *LESSONS.html*, open *A second mine*. Choose *Play lesson*. Click the game. Press *A* at the title. Choose *Resume the House*. Follow steps 1 and 2 on page {lease}. Choose *Set out*. Close Quill’s note.',
   '2|At Red Abbey, leave the lease unsigned. Choose *Run the works*. Choose *Work a gang*. You earn $6. Nine Bells sends $12. The House has $69. The mine has one sack left.',
   '3|Choose *Work a gang* again. You earn $6. No payment arrives from the mine this shift. The clerk pays $12 for coal. That leaves *$63*.',
   '4|Press *Select*. Go to *Works*. Choose *Coal bunker*. Check for *Nine Bells*. Press *Right* for *Standing bid*. Check *Orders filled 1*. You had one sack. Four arrived. The boiler used two. Three remain.'],
  ('Choose which House to use next','For your campaign, choose Close lesson. Return to Undertaking.html or your handheld. For practice, choose Reset lesson. Press A. Choose Resume the House. Check for Shift 9 and $51.'))
 pair('fund-lease','Save enough for a second mine',
  'Continue at Nine Bells. If you stopped, resume your save from page {departure}. For computer practice, use A second mine on page {practice}.',
  ('red/buy-four-before-road-quote','Nine Bells has five sacks. The House pays $12 for four more. That leaves $39.'),
  ('red/second-local-job-before-road','Two jobs at $18 each bring House cash to $75. The last job earned $6 in pay and $12 from the mine.'),
  ['1|At *Nine Bells*, choose *Hands, rigs and coal*. Choose *Fuel locker*. Choose *Buy coal x4*. Check the price. Choose *Sign*. Our bunker holds *nine sacks*.',
   '2|Press *B* until you see Nine Bells. Choose *Mine works*. Choose *Run the works*. Choose *Work a gang* twice. Check for *Shift 11* and *House $75*. Five sacks remain.',
   '3|Press *Select*. On *Desk*, choose *Lease a second mine*. Choose *Find Red Abbey*. Press *A*. Check that the trip takes *one shift*. Check the lease price.'],
   ('Budget for the next delivery','Allow $77 for a $53 lease and a bid at $3 a sack. We have $75. We can run one shift after arrival. Check the bunker. If necessary, buy the next load yourself on page {remote-coal}.','remote-coal'))
 pair('red-lease','Lease Red Abbey',
  'Each mine has its own pit till, fuel and workers. The House pays for the lease and becomes responsible for both mines.',
  ('red/lease-quote-with-reserve','The House has $75. A $53 lease leaves $22. The lease also makes the House responsible for upkeep.'),
  ('red/red-starter-drill-posted','Drill 7,8 already has a worker. The mine has no steward yet. You can hire one later.'),
  ['1|Choose *Set out*. If Quill appears, press *A*. Check for *Red Abbey*. Our House still has $75. Nine Bells now has three sacks. If home has less, check the bunker before you sign.',
   '2|Choose *Take the lease*. Allow $53 plus $24 for a full bid. We have $75 and will order coal ourselves. Choose *Sign*. This takes a quarter. We keep $22. The pit has $28.',
   '3|Choose *Hands, rigs and coal*. Press *Right* for *Stations*. Check for *Posted*. Press *Left* for Crew. Choose *Fuel locker*. Red Abbey starts with *16 sacks*.',
   '4|Press *B* until you return to Red Abbey.'],
   ('If you cannot afford the lease','Press B to close the quote. Choose Run the works. Choose Work a gang. Each job pays $6. Check fuel after each shift. When you can pay, press B until Red Abbey appears. Repeat step 2.'))
 pair('cinder-report','Collect your first Cinder',
  'Work one shift at Red Abbey. Both mines operate during that shift. The House receives cash and goods from two places.',
  ('red/titles-two-open-mines','Open means the holding can operate. Check its crew and fuel too. Nine Bells has a report age of one shift.'),
  ('red/red-cinder-warehouse','Cargo received 1 Cinder shows the last delivery. Warehouse now 1 Cinder shows the stock you can use.'),
  ['1|At Red Abbey, choose *Mine works*. Choose *Run the works*. Choose *Work a gang* once. The House balance rises from $22 to *$53*.',
   '2|Press *Select*. Go to *Works*. Scroll down to *Mines and wards*. Choose *Titles & signed reports*. Check that both mines say *Open*.',
   '3|Choose *Red Abbey*. On *Accounts*, check *Filed ore sold*. Three units brought in $15. After costs of $2, this mine earned *$13*.',
   '4|Press *Down* until you see *Cargo received*. The House also received *one Cinder*. You can sell it or use it in a recipe. Coal for the boiler has a separate count.'],
   ('Choose what to do next','For a manual fuel delivery, turn the page. To hire Otto and let the standing bid buy fuel, skip to page {hire-otto}. Both examples start here.','hire-otto'),icon=0)
 side('remote-coal','Refill Nine Bells from Red Abbey',
  'Stay at Red Abbey. You can buy fuel for Nine Bells from here. Its bunker gives the current count, even when the report is old.',
  ('red/nine-bells-bunker-from-red-abbey','Check the name above the count. This bunker belongs to Nine Bells. It has one sack. A sack now costs $1.'),
  ('red/remote-four-sack-top-up-receipt','The House paid $4. Nine Bells has five sacks. The 14 sacks at Red Abbey are untouched.'),
  ['1|From Red Abbey’s report, press *B* for *Titles & signed reports*. Choose *Nine Bells*. Press *Right* for *Steward*.',
   '2|Choose *Read work order*. Choose *Survey and instruct*. Choose *Coal bunker*. Check for *Nine Bells*. We have only one sack at home.',
   '3|Choose *Buy coal x4*. Check for *Nine Bells*. If it says *Red Abbey*, press *B*. Repeat step 1. Check the price. Choose *Sign*. Nine Bells has *five sacks*.',
   '4|Press *Start*. Choose *Save to cartridge*. Wait for *SIGNED AND SEALED*. We are at *Shift 13* with three quarters used.'],
  ('Continue your campaign','For the last clue, go to page {verdict-trip}. If you gave a verdict, check fuel. Open Regional map. Tap Right once and Down twice. Check for Nine Bells. Press A. Choose Set out. Continue on page {election-list}.','verdict-trip'),reverse=True,next=('verdict-trip','Find the last clue'))
 pair('hire-otto','Put Otto in charge of Red Abbey',
  'Optional route from page {cinder-report}. Stay at Red Abbey. Open the Nine Bells bunker on page {remote-coal}. Stop before the purchase.',
  ('otto/otto-interview','Otto Dorn has Mine 4. His Trackwise trait adds one point to Rail at level 2. It also subtracts one point from Mine.'),
  ('otto/otto-appointment-quote','With Otto at Red Abbey, Darkness falls from 17 chances in 64 to 9 in 64. Assigning him ends the shift.'),
  ['1|Allow $12 for Otto. For the bid, keep another $12 plus the price of four sacks. If short, buy coal yourself before hiring. Press *Select*. Go to *Staff*. Choose *Search the hiring hall*. Find *Otto Dorn* under *Mine*. Choose *Review retainer $12*. Choose *Sign*.',
   '2|Press *A* on *Choose an appointment*. Press *A* on *Choose a working post*. Check that Inez still has Nine Bells. Choose *Red Abbey*.',
   '3|Check the change in risk. Choose *Sign*. The appointment costs a quarter and $0. Our standing bid at Nine Bells paid *$4* for four sacks as the shift ended.',
   '4|Our House reached Shift 14 with $45 and two Cinder. Check the Nine Bells bunker on page {remote-coal}. If the bid worked, it has three sacks. Red Abbey has twelve. Refill if necessary. Save before travelling.'],
  ('After appointing Otto','Check fuel. For the last clue, travel to Saint Orra on page {verdict-trip}. If you gave a verdict, return to Nine Bells as shown on page {remote-coal}. Continue on page {election-list}.','verdict-trip'))
 pair('verdict-trip','Find the last clue in Saint Orra',
  'Continue at Red Abbey. For optional practice, load The widow’s claim on page {practice}. Check who gets paid when the stoker dies.',
  ('end/coin-saint-orra-quote','From Red Abbey the trip takes one shift. Both mines keep working. This example starts after the manual coal order.'),
  ('end/coin-comparison-quote','The baker has no entry for the widow. The bellman lists her as a claimant. The $3 comparison ends our shift.'),
  ['1|At *Red Abbey*, choose *Regional map*. On deed 51A7, press *Right* twice. Press *Down* once. Check for *Saint Orra*. Press *A*. Choose *Set out*.',
   '2|In town, press *Select*. Go to *Deed*. Choose *Casebook & relics*. Go to *Petitions*. Choose *Bread on the Tally*.',
   '3|Choose *Compare the debt books*. Check the price and the time. Choose *Sign*. The receipt should say *Verdict due*.',
   '4|Choose *Return to the file*. Two new options appear. You can read both before you decide.'],
   ('If you cannot compare the books','The case needs two earlier clues. Read the bakehouse slate in town. Take one Cinder to Nine Bells to open the tally box.','petition'))
 pair('verdict','Decide how the widow gets paid',
  'Workers receive paper vouchers called scrip. The baker sets the price of bread. The widow has to trade her boots for food.',
  ('end/coin-verdict-quote','Demand wages in coin costs $5. The widow can buy bread in her own name. Aster must sell shares to pay the workers.'),
  ('end/bakehouse-verdict-quote','Guarantee the bakehouse costs $3. The baker returns the boots. He can still raise the price next week.'),
  ['1|Choose *Demand wages in coin*. Read the two scores. The *Pit Union* represents workers. Here its standing rises from 58 to 65. The Eberl family at Glassworks drops from 50 to 46.',
   '2|Press *B* to close the offer. Choose *Guarantee the bakehouse*. Eberl rises to 56. The Union falls to 55. A higher standing means the group favours your House.',
   '3|To change your choice, press *B*. Open the offer you want. Choose *Sign* to make your verdict final. Both verdicts give you *Aster’s Blue Tally*.'],
   ('What changes later?','Check the Union score. Here 58 plus 7 gives 65 and an ally. If you came early, 50 plus 7 gives 57. You still need 8 points. See page {union-vote} for the vote.','union-vote'))
 pair('blue-tally','Use Aster’s Blue Tally',
  'This heirloom can reduce a city loan by up to $20 once. The original lift loan is separate. Keep the Tally until you have city debt.',
  ('end/coin-heirloom','There is no debt to strike means you have no city loan. You still own the Tally.'),
  ('end/privilege-invoke-quote','In a separate example, we owe the Exchange Bank $56 on a city loan. This offer reduces it by $20.'),
  ['1|On the verdict receipt, press *Down* once. Choose *Inspect this heirloom*. Check where you can use it. The Tally works at *Saint Orra*. If you have no city loan, save it for later.',
   '2|To check a loan, press *Select*. Go to *Trade*. Choose *Debts & advances*. Check *Owed*. Using the Tally on a loan below $20 wastes part of its value.',
   '3|Later in Saint Orra, open *Deed*. Choose *Casebook & relics*. Go to *Petitions*. Open *Bread on the Tally*. Choose *Inspect this heirloom*. Choose *Invoke this privilege*. Check the reduction. Choose *Sign*.',
   '4|Check *Debts & advances* again. Our debt fell to *$36*. The House kept the Tally. *Privilege recorded* means you used its benefit.'],
   ('Continue with your own House','To keep this verdict, save now. To check the lift loan, follow the next page. For other cases, see page 194 in the separate Playthrough Atlas PDF.'))
 pair('note-date','Check whether the lift loan is paid',
  'The Bank collects part of each sale. A mine can finish paying the loan before you receive its latest report.',
  ('end/bakehouse-city-note-last-filed','In Saint Orra, the bottom line shows Shift 15. The mine name at the top says Shift 13. The $10 balance is two shifts old.'),
  ('end/bakehouse-nine-bells-note-cleared','At Nine Bells, both dates show Shift 16. The Bank has received $76. The note says Paid in full.'),
  ['1|In Saint Orra, press *Select*. Go to *Trade*. Choose *Debts & advances*. Choose *Opening agreement*. Compare the date beside *Nine Bells* with the current shift at the bottom.',
   '2|Check the local agreement before paying. To return to Nine Bells, choose *Visit first pit*. Press *A*. Check the travel time. Choose *Set out*.',
   '3|At Nine Bells, choose *Mine works*. Choose *Opening agreement*. Read *Due*. Here the last two sales paid off the loan. If you came early, you can still owe money. Let the mine keep paying.',
   '4|Press *Start*. Choose *Save to cartridge*. Wait for the seal. Keep this House for the election. Optional computer lessons run in separate copies.'],
  ('Continue in your own game','If the boiler stopped, turn the page. If Nine Bells is your only mine, resume the second mine lesson on page {first-note}. Buy coal first. With two working mines, go to page {own-house}.','own-house'),next=('own-house','Continue your House'))
 pair('cold','Restart a cold boiler',
  'If a machine stops, check the fuel before you pay for repairs. Here both drills were in good condition. The bunker was empty.',
  ('cold/bunker-empty','Bunker empty. Boilers cold. There is ore at the drill, but the mine has no steam.'),
  ('cold/steam-back','After delivery, the first number on the bottom row shows eight units of steam. The boiler has used one sack.'),
  ['1|Press *B* until Nine Bells appears. Choose *Hands, rigs and coal*. Choose *Fuel locker*. If you see *Only the fire has coal left*, the last sack is burning.',
   '2|Choose *Buy coal x4*. Check the price. Here four sacks cost $12. If you can pay, choose *Sign*. If the House needs cash, choose *Find work* on the refusal.',
   '3|Press *B* until Nine Bells appears. Choose *Take command*. Watch the steam reading. The boiler uses one sack to restart. Three sacks remain.',
   '4|If a drill still stops, check its condition and its worker on *Stations*.'],
  ('Choose a new goal','The next page shows how to continue with your own House. The computer exercises use separate practice saves.','own-house'))
 leaf('own-house','Continue your House',
  'Resume your campaign on a cartridge or in Undertaking.html. If you have only Nine Bells, start on page {works}. With two mines, follow the first row for the election. The other jobs are optional.',kind='ownhouse',
  tip=('Optional computer lessons','Use LESSONS.html for a separate copy. To keep changes, save in the game. Then export the save before you reset or close the lesson.','practice'),next=('council','Continue to the Council'))

def inyourhouse(b,p):
 top=mast(b,p)+2
 tasks=[
  ('@crown','Prepare for the election','Press Select. Go to Deed. Choose Next objective. Check Tremors before spending a shift. Use the Council checklist on page '+str(b.num('election-list'))+'.','election-list'),
  ('@cave','Defend the shaft','At depth 8, start with $40 in the pit for the reserve and turret. Allow extra for digging. You need two spare steam and one hand.','watch-own'),
  ('@express','Sell Glass by rail','Make two panes at Glassworks. Budget two Cinder and two Salt. In the Consignment Office, check the buyer, deadline and rail link.','glass-rail'),
  ('@pit','Protect Red Abbey','At Red Abbey, choose Mine sheet. Press Right twice for Risk. Compare your largest danger with the next patrol offer.','abbey-first-check'),
  ('@desk','Promote a steward','Open Staff in the Cabinet. Choose Company register. Select an officer to see the rank, experience and promotion cost.','officer-own-save'),
 ]
 for i,(art,title,body,pid) in enumerate(tasks):
  y=top+i*106
  b.line(L,y,R,y,FAINT,.56)
  b.frame(art,L+4,y+(106-dims(art)[1]*130/dims(art)[0])*.5,130,3.25)
  b.text(title,L+156,y+23,'Ser',16.4,b.acc,maxw=325,fit=True)
  b.text(str(b.num(pid)),R-2,y+22,'Demi',12,PINE,'r')
  end=b.para(body,L+156,y+33,U-158,'Text',14.4,17.7)
  if end>y+104:b.fail('own house',i,end-y)
  b.link(L,y,U,105,pid)
 tipline(b,p);foot(b)
types['ownhouse']=inyourhouse
