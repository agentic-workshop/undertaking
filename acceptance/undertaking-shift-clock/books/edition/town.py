from first_shift import *
from cartography import CITY, WARD_PAPER, stroke_ways, ROAD_EDGE,ROAD_FILL,WATER_EDGE,WATER_FILL

def orientation(b,p):
 t=mast(b,p)+17
 pitch=29.5;ox=L+21;oy=t+9;bounds=13*pitch
 def centre(x,y):return (ox+(x+.5)*pitch,oy+(y+.5)*pitch)
 for i in range(13):
  b.text(str(i+1),centre(i,0)[0],oy-8,'Demi',10.6,PINE,'c')
 for j in range(11):
  b.text(chr(65+j),ox-15,centre(0,j)[1]+4,'Demi',10.7,PINE,'c')
 for row,values in enumerate(CITY['wardRows']):
  for col,tone in enumerate(values):
   b.rect(ox+col*pitch,oy+row*pitch,pitch,pitch,WARD_PAPER[tone],'bb9278',.39)
 stroke_ways(b,centre,pitch,'waterMask',((WATER_EDGE,13.7),(WATER_FILL,11.7)))
 stroke_ways(b,centre,pitch,'roadMask',((ROAD_EDGE,6.7),(ROAD_FILL,4.6)))
 b.rect(ox,oy,bounds,11*pitch,None,BRASS,.85)
 routes=[((6,5),(3,5)),((3,5),(3,2)),((6,5),(11,5))]
 for i,(start,end) in enumerate(routes):
  x,y=centre(*start);u,v=centre(*end);dx,dy=u-x,v-y
  length=math.hypot(dx,dy);dx/=length;dy/=length
  c=[WINE,WINE,PINE][i]
  b.line(x,y,u,v,PAPER,5)
  b.line(x,y,u,v,c,2.1)
  for m in ([.46] if length<150 else [.29,.7]):
   ax=x+(u-x)*m;ay=y+(v-y)*m
   b.poly([(ax+5*dx,ay+5*dy),(ax-5*dx+5*dy,ay-5*dy-5*dx),(ax-5*dx-5*dy,ay-5*dy+5*dx)],c)
 stops=['Exchange','Glassworks','College']
 for v in CITY['doors']:
  x,y=centre(v['x'],v['y'])
  if v['name'] not in stops:b.diamond(x,y,3.25,MUTED,PAPER,.5)
 for i,name in enumerate(stops):
  q=next(g for g in CITY['doors'] if g['name']==name);x,y=centre(q['x'],q['y'])
  c=[DEEP,WINE,PINE][i];b.dot(x,y,12.2,c,CHALK,1)
  b.text(q['address'],x,y+3.45,'Demi',9.7,CHALK,'c')
  yy=oy+6+i*111;xx=ox+bounds+20
  b.cap(['Start','Optional visit','Research'][i],xx,yy+9,8.9,c)
  b.text(q['name'],xx,yy+34,'Ser',16.3,c,maxw=R-xx,fit=True)
  b.para(['Start here when you arrive. Use the market or open the Casebook.','Tap Left 3, then Up 3 for Glassworks.','Tap Right 5 for the House Patent Book.'][i],xx,yy+43,R-xx,'Text',13.3,15.7)
 y=oy+11*pitch+19
 b.cap('Both routes start at F7 Exchange',L,y,8.45,MUTED,maxw=U-112,sp=1.0)
 b.diamond(R-95,y-3,3.3,MUTED);b.cap('Other doors',R,y,8.4,MUTED,'r',84,.7)
 b.rule(L,y+18,R)
 limit=tipline(b,p)
 bodyfit(b,['1|On the city street screen at *F7 Exchange*, press *A+B* together to show the grid. On a keyboard, press *Z* and *X* together. Release both buttons. The pointer can cross water. Check its address below the map.',
  '2|Tap *Left* three times. Tap *Up* three times. Check for *C4 Glassworks*. Press *A* to enter. If *A foothold* opens, press *A* to close it.'],L,y+36,U,limit,15.55)
 foot(b)
def ladder(b,p):
 t=mast(b,p)
 y=t+8;b.rect(L,y,U,238,DEEP)
 b.cap('Haulage ranks and cart speeds',M,y+26,10.3,GOLD,'c',420,2.3)
 x=L+127
 for j,tag in enumerate(('Rank','Ordinary rail','FAST CART','Requires')):
  yy=y+[66,107,139,180][j]
  b.text(tag,L+17,yy,'Ser',13.4,CHALK)
  b.line(x,yy+11,R-13,yy+11,'684854',.5)
 for k in range(5):
  xx=x+40+k*83
  b.text(roman(k+1),xx,y+66,'Ser',18.3,GOLD,'c')
  b.text(str(110+10*k)+'%',xx,y+107,'Demi',13.6,CHALK,'c')
  b.text(str(220+20*k)+'%',xx,y+139,'Demi',13.6,MINT,'c')
  b.text(['None','I','II + E I','III + E II','IV + E III'][k],xx,y+180,'Demi',11.9,CHALK,'c')
 b.text('E means Extraction. At 110%, carts run 10% faster than before Haulage.',M,y+219,'Text',13.65,CHALK,'c',U-24,fit=True)
 low=tipline(b,p)
 bodyfit(b,['Read down a column to compare speeds and requirements. For example, *Haulage III* needs *Haulage II* and *Extraction I*. At rank V, an ordinary cart runs at 150% speed. On rail with *FAST CART*, a cart runs at 300%.',
  '!If carts wait at the drill|Check whether the drill produces enough ore. *Extraction* makes a drill finish each cycle sooner. *Extraction I* also unlocks the heavy drill.',
  'Fit *FAST CART* on each rail square where you need the extra speed. See page {cart} for fitting.'],L,y+261,U,low,16.2)
 foot(b)
def tilts(b,p):
 t=mast(b,p)
 low=tipline(b,p)
 for j,(label,tag,cost,what) in enumerate([
   ('Read the slate','1/4','−$2','First testimony filed'),
   ('Sell one Ichor','2/4','+$7','House cash rises to $36'),
   ('Buy Haulage I','3/4','−$18','House cash falls to $18'),
   ('Buy one Cinder','0/4','−$13','Shift 6 starts')]):
  yy=t+7+j*46
  for k in range(4):
   b.rect(L+3+12*k,yy+9,9,15,b.acc if k<=j<3 else PARCH,BRASS,.45)
  b.text(tag,L+61,yy+21,'Demi',12.5,b.acc)
  b.text(label,L+111,yy+22,'Ser',15,INK)
  b.text(cost.replace('−','-'),L+307,yy+22,'Demi',13,b.acc,'r')
  b.text(what,L+332,yy+22,'Text',14,TYPE,maxw=U-332,fit=True)
  b.line(L,yy+35,R,yy+35,FAINT,.56)
 y=t+218
 bot=figure(b,('training/town-r3/cinder-receipt','Cash shows the trade. Bell change shows what arrived at the end of the shift. House now is what you can spend.'),L,y,224)
 bodyfit(b,['We started with $31. The slate cost $2. We sold Ichor for $7. We spent $18 on Haulage I. That left $18 to buy Cinder.','1|Read *Cash $18 > $5*. *Purse at signature* means we had $5 just after paying the merchant.'],L+250,y-2,U-250,bot,16.3)
 bodyfit(b,['2|Read *Bell change +$12*. Nine Bells sent $12 when Shift 5 ended. Add it to the $5. *House now $17* is what you can spend at the start of Shift 6. Press *B* to close the receipt.'],L,bot+18,U,low,15.7)
 foot(b)
types.update(orientation=orientation,ladder=ladder,tilts=tilts)

def town():
 ch('loaf','The price of a loaf','Investigate a payday mystery in Saint Orra.','Your third sitting')
 story('loaf','The price of a loaf',
  'Find out why bread costs more on payday. Buy one Cinder and consider Haulage I for faster carts.',
  '@paper',
  ['On cartridge or computer, resume your Nine Bells save. The example uses two working ore drills. If you also built a coal drill, see page {coal-join}.',
   'For an optional computer lesson, open Four ore sold in LESSONS.html. See page {practice}. The example starts on Shift 4 with $31 and 11 sacks of coal. Aster pays her workers in vouchers called scrip. When the baker raises his prices, the same wages buy less bread.'],
  [('petition','Open Bread on the Tally in the Casebook'),('streets','Optional city map practice at Glassworks'),('coats','Optional computer lesson at Dove Relay')])
 side('petition','Open a case in the Casebook',
  'Find out where to go and what to bring for the first clue in Bread on the Tally.',
  ('b/bread-rumour','Rumour marks a new case. Heirloom names a keepsake you can earn later.'),
  ('b/bread-before-travel','Look beside At for the place. Look beside Due for the fee. Travel here to sign tells you where to go. Reading the quote is free.'),
  ['1|Press *Select* to open the Cabinet. Go to *Deed*. Choose *Casebook & relics*. If *A lead in the Casebook* opens, press *A* to close it.',
   '2|Press *Right* until you reach *Petitions*. Choose *Bread on the Tally*. Under *Interested party*, look for *Morel paymaster*. The heirloom is *Aster’s Blue Tally*.',
   '3|Choose *Read the bakehouse slate*. The quote asks for $2 in Saint Orra. Press *B* to close the quote.'],
  ('Before you leave','Press Select. Go to Works. Choose Coal bunker. Allow two sacks per shift for this setup. Budget two sacks each way and two for one shift in town. That is six sacks in all. Buy coal if you have less. Check that your drills have workers and the lift works.','refill'),reverse=True)
 pair('road','Travel to Saint Orra',
  'The trip to Saint Orra takes one shift on deed 51A7. See the full regional map on page 148 of the separate Playthrough Atlas PDF.',
  ('b/saint-orra-map-destination','From Nine Bells, tap Right once. Tap Up once. Check that the map says Saint Orra.'),
  ('b/saint-orra-road-quote','Arrive 5 means you reach town at Shift 5. Cash from the mine can arrive at a later bell.'),
  ['1|Press *Select* to open the Cabinet. Go to *Works*. Scroll down to *Rail and roads*. Choose *Regional map*. You can also choose *Regional map* directly from the Nine Bells page.',
   'On the regional map, press *A+B* together to see the full map. On a keyboard, press *Z* and *X* together. Release both keys or buttons. Repeat to return to the close view.',
   '2|From Nine Bells, tap *Right* once and *Up* once. From elsewhere, move the pointer to *Saint Orra*. Press *A* to review the trip. Check *Trip 1 shift*. Choose *Set out*.',
   '3|If *Streets of Saint Orra* opens, press *A* to close it. You arrive at *F7 Exchange* on the city grid. Our mine sells four ore during the trip. We still have $31. The sale payment arrives when Shift 5 ends.'],
  ('Where to go in town','Stay at F7 to read the bakehouse slate. For an optional map visit to Glassworks, turn to page {streets}.','streets'),next=('glass-door','File the first clue'))
 leaf('streets','Optional visit to Glassworks',
  'Practise using the city grid. F7 means row F, column 7. To skip Glassworks, file the clue from F7 on page {glass-door}.',kind='orientation',
  tip=('If you lose your place','Press Select. Go to Desk. Choose Here Saint Orra. Read the pointer address below the map. In the separate Playthrough Atlas PDF, page 158 shows the full city map.'))
 pair('glass-door','File the first clue in Saint Orra',
  'Pay $2 to check what the baker charged. You can open the Casebook from anywhere in Saint Orra.',
  ('b/bakehouse-testimony-quote','Ready to sign confirms you are in Saint Orra and have enough cash.'),
  ('b/ward-door','Optional Glassworks visit. Guest fee $4 buys one batch. You can finish the case without visiting or buying a lease.'),
  ['1|Press *Select*. Go to *Deed*. Choose *Casebook & relics*. Go to *Petitions*. Choose *Bread on the Tally*.',
   '2|Choose *Read the bakehouse slate*. Check for *Ready to sign*. The fee is $2 and one quarter. Choose *Sign*. Check for *First testimony* on the receipt.',
   '!Optional check at Glassworks|A ward is a city district. The *Eberl* family rivals your House here. A guest batch costs $4. Our lease quote is $32. Keep your cash for the case.'],
  ('Try Glassworks later','On a practice copy, you can use Cinder and Salt to make Glass.','glass-batch'))
 side('tally','Budget for the tally box',
  'Keep enough for one Cinder and the $2 case fee before you spend cash at the College.',
  ('training/town-r3/check-f7','If you skipped Glassworks, the pointer is still at F7 Exchange.'),
  ('b/bread-next-clue','Warm the tally box requires $2 and one Cinder at Nine Bells.'),
  ['1|Choose *Return to the file*. Check for *First testimony* under the case title. Choose *Warm the tally box*. Check *At* for the place and *Due* for the cost.',
   '2|Press *B*. Press *Select*. Go to *Desk*. Choose *Here Saint Orra*. If you are at *C4 Glassworks*, tap *Right* three times. Tap *Down* three times. At *F7 Exchange*, press *A*. If *Price a lot* opens, press *A*.',
   '3|Choose *Cinder*. *Held* shows your stock. *For sale* shows the merchant’s stock. *First to buy* is the price of one unit. Add $2 for the box. If you already hold Cinder, budget $2.',
   '4|To skip *Haulage*, stay at the Cinder counter. Go to page {cinder}, step 2. For the patent, go to page {study} if you have enough cash. Sell Ichor on page {market} or work the quay below.'],
  ('Keep your Ichor','Check your fuel on page {departure}. Allow one shift plus the trip home. At the counter, choose Work the quay for $9. Check the Cinder price again after the bell.','departure'),icon=0,next=('cinder','Skip Haulage and buy Cinder'))
 side('market','Review or sell one Ichor',
  'Sell Ichor to pay for Cinder and the $2 fee or to afford Haulage I. Your mine sends this mineral with its reports.',
  ('training/town-r3/quotes-closed','Held shows your stock. First to buy is what you pay. First to sell is what you earn for one unit.'),
  ('training/town-r3/ichor-preview','House earns $7 is what you receive. Held 5 > 4 means you own five now and will have four after the sale.'),
  ['1|If you are at the Cinder counter, press *B* to reach the Exchange list. Returning from page {study}? Press *B* twice from the *Haulage* card. At Orra College, choose *Visit Exchange*.',
   '2|Choose *Ichor*. Check for at least 1 under *Held*. If you have none, try Work the quay on page {tally}. Choose the price beside *First to sell*. Check *Quantity 1* and read *House earns*. Opening a quote uses no time.',
   '3|To sell, press *A* when the quote says *A Sign*. A sale uses one quarter. Check for *SOLD Ichor*. Press *B* twice to return to the Exchange.',
   '!After the sale|For Haulage, go to the next page and check your budget again. To buy Cinder first, turn to page {cinder}.'],
  ('Review without selling','Press B twice to cancel and return to the Exchange. Review Haulage on the next page, or buy Cinder first on page {cinder}.'),icon=2,reverse=True)
 pair('study','Review Haulage I at Orra College',
  'Haulage I speeds up ordinary carts at every House mine. Consider it if ore piles up while carts are busy.',
  ('training/town-r3/haulage-before','Held 0 means you have no ranks. The House now has $36 from selling Ichor first.'),
  ('training/town-r3/haulage-after','Held I confirms the patent for your whole House. Ordinary carts run 10% faster. You can now fit Fast Cart.'),
  ['1|At the Exchange, choose *Cinder* if you are on the list. Check *Held*. If it is 0, recheck *For sale* and *First to buy*. If you need Cinder and the shelf is empty, turn to page {cinder}.',
   '2|Keep $2 for the box. If you still need Cinder, keep its full price too. If you cannot spare $18, turn to page {cinder}. Otherwise, press *Select*. Go to *Desk*. Choose *Here Saint Orra*. Tap *Right* five times from *F7*. At *F12 College*, press *A*. If *The Patent Book* opens, press *A*.',
   '3|Choose *House Patent Book*. Go to *Eng* (Engineering). Choose *Haulage*. Choose *Review purchase*. Check *Next I* and *House pays $18*. Check *House after fee* against your budget. Choose *Sign*. Press *B*. Check *Held I*.'],
  ('Example budget','We sold Ichor for $7 first. The House now has $36. Haulage leaves $18. We need $13 for one Cinder and $2 for the box.'))
 leaf('ladder','Compare the Haulage ranks',
  'Compare cart speeds before you pay for another rank. I to V means rank 1 to rank 5.',kind='ladder',
  tip=('Check the next rank','On a patent card, choose Study notes. Check the effects and requirements of the next rank.'))
 pair('cinder','Buy one Cinder',
  'Buy one Cinder at the Exchange. Keep $2 for the tally box. You can go straight there from F7.',
  ('training/town-r3/cinder-buy','In this example, House pays $13. Quantity is 1 and the deal ends the shift.'),
  ('training/town-r3/cinder-receipt','Units traded 1 confirms the purchase. House now includes any money that arrived at the bell.'),
  ['1|If the Cinder counter is open, go to step 2. On the map at *F7 Exchange*, press *A*. From the *Haulage* card, press *B* twice. At *Orra College*, choose *Visit Exchange*. If *Price a lot* opens, press *A*. On the Exchange list, choose *Cinder*.',
   '2|Check *Held*. If you have Cinder, keep it. Earn $2 if needed, then go to page {box}. If *Held* is 0, check stock. If available, choose *First to buy*.',
   '3|Check *Quantity 1* and *House pays*. Read *Cash*. If the second amount is below $2, press *B*. Keep $2 to open the box.',
   '4|Check whether *1/4 closes this shift* appears. Press *A* to sign. Check for *BOUGHT Cinder*. If the bell rang, check your cash on page {mail}. Otherwise, press *B*. Return home on page {box}.'],
  ('If cash or stock is short','Short of cash? Sell Ichor or work the quay on pages {market} and {tally}. Out of stock? Check again after a shift or earn Cinder on page {cinder-report}. To postpone, go home using page {box}, steps 1 and 2.','market'))
 leaf('mail','Check your cash after the bell',
  'Four orders ended our shift. If you skipped Haulage, the shift may still be open. Use the House balance after the trade.',kind='tilts',
  tip=('If your balance differs','Check the price on each receipt. The balance after the bell also depends on what the mine sent. To return home, turn to page {box}.','box'))
 pair('box','Return to Nine Bells and open the box',
  'Bring one Cinder to Nine Bells to open the tally box. Pay $2 to record what you find.',
  ('b/warm-tally-quote','At Nine Bells, check Due and Ready to sign. Bring one Cinder and at least $2.'),
  ('b/bread-return-to-city','Compare the debt books costs $3 in Saint Orra. You can return after you save.'),
  ['1|If the market receipt is open, press *B*. Press *Select*. Go to *Works*. Scroll down to *Rail and roads*. Choose *Regional map*.',
   '2|At Saint Orra, tap *Left* once. Tap *Down* once. Check for *Nine Bells*. Press *A* to review the trip. Choose *Set out*. Our $17 in town rises to $41 at Nine Bells. The mine sent $24 in all. Five sacks remain.',
   '3|Press *Select*. Go to *Deed*. Choose *Casebook & relics*. Go to *Petitions*. Choose *Bread on the Tally*. Choose *Warm the tally box*. Check *Ready to sign*. Choose *Sign*. The order uses one Cinder and $2, leaving our House $39. Check for *Evidence taken*. Inez finds a dead stoker’s scrip in this week’s wages.',
   '4|Choose *Return to the file*. Choose *Compare the debt books* to read the next lead. Press *B* to leave the quote. Press *Start*. Choose *Save to cartridge*. Look for *SIGNED AND SEALED*. Our save shows Shift 7, 1/4. If you bought only Cinder, it can show Shift 6.'],
  ('Early verdict with one mine','Allow $8 for both signatures. At two sacks per shift, budget four sacks for the round trip. Add two if the signatures end a shift. Leave extra for any quay job. Follow page {road} to Saint Orra. Start at step 2 on page {verdict-trip}.','verdict-trip'),next=('works','Keep two mines running'))
 pair('coats','Try The Six Coats at Dove Relay',
  'Optional lesson. Ask Corda about Quill’s ferry passengers at Dove Relay. The next clue needs Salt at Iron Depot.',
  ('s/corda-quote','Pay $2 to record Corda’s story. Ready to sign means you can record it at Dove Relay.'),
  ('s/coats-next-clue','Salt the ticket stubs requires $3 and one Salt at Iron Depot.'),
  ['1|Open *LESSONS.html*. Under *Four ore sold*, click *Play lesson*. Click the game. Choose *Enter*. Choose *Resume the House*. Check for *Nine Bells* on Shift 4.',
   '2|At Nine Bells, choose *Regional map*. Tap *Left* once. Tap *Up* once. Check for *Dove Relay*. Press *A*. Check *Trip 1 shift*. Choose *Set out*.',
   '3|At Dove Relay, press *Select*. Go to *Deed*. Choose *Casebook & relics*. If *A lead in the Casebook* opens, press *A*. Go to *Bell*. Choose *The Six Coats*.',
   '4|Choose *Take Corda’s crossing*. Check for *Ready to sign*. The fee is $2 and one quarter. Choose *Sign*. Check for *First testimony*. Choose *Return to the file*. Choose *Salt the ticket stubs*. To file it later, bring $3 and one Salt to Iron Depot.'],
  ('Return to your House','To keep this copy, save and export the .sav before you close it. Resume your campaign on page {works}. For another practice copy, open Back from town on page {practice}.','works'))
