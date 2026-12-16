from first_shift import *

def gauges(b,p):
 t=mast(b,p)
 key='training/second/ore-recovery/mine-start'
 # Show the original 16px instrument strip, with no replacement labels.
 x=L+5;sc=(U-10)/160;h=sc*16;y=t+27
 b.cap('The two rows as they appear at the foot of the mine',L,t+7,9.65,b.acc)
 b.rect(L,y-5,U,h+10,DEEP)
 b.c.saveState()
 path=b.c.beginPath();path.rect(x,T-y-h,160*sc,h)
 b.c.clipPath(path,stroke=0,fill=0)
 b.c.drawImage(pixelreader(key,5),x,T-y-h,160*sc,144*sc)
 b.c.restoreState()
 y+=h+39
 for i,(title,txt) in enumerate((
  ('Cash  52','The pit has $52. It normally keeps $24 for wages and repairs.'),
  ('Ore  16','The drills have cut 16 units so far. Some may still be in transit.'),
  ('Crew  1','A 1 means the crew is active. To count workers at machines, open Stations.'),
  ('Threats  0','The skull counts active enemies. A zero means there are none.'),
  ('Steam  8/4','The boiler supplies 8 units. The machines need 4. If supply is lower, check the boiler.'),
  ('Flame  21','The boiler can burn for 21 more ticks. Fuel locker counts unused sacks.'),
  ('Depth  4','The white corners are on row 4. Depth increases as you move Down.'),
  ('Truck  0/8','The truck is empty. It can carry eight units of ore.'))):
  a=i//4;k=i%4
  ox=L+a*293;oy=y+k*87
  if k==0:b.cap(['Top row   •   Left to right','Bottom row   •   Left to right'][a],ox,oy-4,9.5,PINE)
  b.line(ox,oy+8,ox+267,oy+8,FAINT,.55)
  b.text(title,ox,oy+30,'Ser',16.45,b.acc)
  end=b.para(txt,ox,oy+37,267,'Text',14.0,16.5)
  if end>oy+93:b.fail('gauge',title,end-oy)
 b.line(M,y+8,M,y+349,FAINT,.5)
 limit=tipline(b,p)
 bodyfit(b,['!When does the pit pay wages?|In a live mine, *64 ticks* advance the House by one shift. The pit pays wages every *96 ticks*. Opening an order pauses both counts.'],L,y+369,U,limit,15.5)
 foot(b)
def workshop(b,p):
 top=mast(b,p)
 dark=mix(b.acc,NIGHT,.80)
 # Diagram of a vertical shaft and its first drill row. Mark only the paid positions.
 t=top+12
 b.rect(L,t,U,203,dark,BRASS,.6)
 b.cap('West   •   existing',L+18,t+22,9.6,FADE,sp=1.02)
 b.cap('East   •   new',R-18,t+22,9.6,MINT,'r',205,1.02)
 pitch=84
 xs=[M+(j-2.5)*pitch for j in range(6)]
 b.rect(xs[3]-13,t+5,26,49,'3c2a36')
 b.cap('Lift',xs[3],t+23,9,CREAM,'c',45,1.0)
 for j,(what,tex) in enumerate([('Drill','@site-0'),('Rail','@field-RAIL_LIT'),('Rail','@field-RAIL_LIT'),('Shaft','@field-SHAFT_HEAD'),('Rail','@field-RAIL_LIT'),('Drill','@site-0')]):
  x=xs[j];c=MINT if j>3 else FADE
  if j:b.line(x-pitch*.65,t+79,x-pitch*.36,t+79,c,2)
  b.rect(x-34,t+45,68,68,DEEP,c,1.05 if j>3 else .45)
  b.pic(tex,x-30,t+49,60)
  b.text(what,x,t+134,'Demi',11.7,CHALK,'c')
  b.text('X '+str(j+7),x,t+152,'Mono',11.4,c,'c')
 b.line(L+19,t+165,R-19,t+165,'825e5e',.6)
 b.cap('Depth 8    •    plan of the finished row',M,t+188,9.5,CREAM,'c',U-45,1.48)
 t+=231
 b.text('Step',L+4,t+12,'Ser',14.8,b.acc)
 b.cap('Move',L+115,t+11,9.2,MUTED)
 b.cap('Order',L+195,t+11,9.2,MUTED)
 b.cap('Cost',R-118,t+11,9.2,MUTED,'r',74)
 b.cap('Till after',R-6,t+11,9.2,MUTED,'r',92)
 t+=32
 for j,(a,x,action,cash,at) in enumerate([
   ('1','11','TUNNEL','$2','$50'),('2','12','TUNNEL','$2','$48'),
   ('3','12','LAMP','$3','$45'),('4','11','BUILD   ›   RAIL','$4','$41'),
   ('5','12','BUILD   ›   DRILL','$12','$29')]):
  y=t+28*j
  b.line(L,y,R,y,FAINT,.48)
  b.text(a,L+6,y+18.6,'Bold',11.3,b.acc)
  b.text('X '+x,L+43,y+19,'Mono',12.2,MUTED)
  b.text(('Here','Right','Stay','Left','Right')[j],L+115,y+19,'Text',14.4,MUTED)
  b.text(action,L+195,y+19,'Demi',12.4,TYPE)
  b.text(cash,R-118,y+19,'Ser',14.5,b.acc,'r')
  b.text(at,R-6,y+19,'Ser',14.5,INK,'r')
 b.line(L,t+140,R,t+140,BRASS,.8)
 y=t+159
 end=bodyfit(b,['The first menu is open. At *DIG FACE*, choose *TUNNEL*. At *PLACE ORDER?*, press *A* to pay or *B* to cancel. Each payment restarts the mine. Press *Start* to pause and *B* to resume.',
   'For each new order, follow the Move column. *Stay* means leave the pointer where it is. Press *A* to open orders. For the rail and drill, choose *BUILD* first. When the drill appears, press *B* for Nine Bells.'],L,y,U,797,15.7)
 foot(b)
def grounds(b,p):
 t=mast(b,p)
 for k,(tex,head,s) in enumerate([
  ('@field-IRONSTONE_A','Ironstone','Use a regular drill. It cuts up to two units at a time. The truck sells each unit for $5.'),
  ('@HOURS_HARD','Hard rock','You cannot dig through hard rock. Return to the shaft. Try a different depth.'),
  ('@HOURS_WATER_1','Aquifer','Look for moving ripples. Check AQUIFER in INFO. Go around or study Drainage I at the College before digging here.'),
  ('@HOURS_CAVERN','Cavern','The tunnel is open. If the floor is dark, install a lamp. Use rails to connect the drill to the lift.'),
  ('@HOURS_COPPER_1','Cleavable Copper','Look for a jagged crack. A heavy drill cuts up to four units at a time. Each sells for $8.'),
  ('@HOURS_FOXFIRE_2','Foxfire','Look for a pointed green crystal. Use a heavy drill. Each cut takes two extra ticks. Each unit sells for $12.')]):
  x=L+292*(k%2);y=t+182*(k//2)
  b.line(x,y,x+268,y,FAINT,.5)
  b.frame(tex,x+4,y+17,62,2)
  b.text(head,x+81,y+52,'Ser',17.4,b.acc,maxw=187,fit=True)
  bottom=b.para(s,x,y+96,268,'Text',14.4,17.65,TYPE)
  if bottom>y+176:b.fail('ground',head,bottom-y)
 tipline(b,p);foot(b)
types.update(gauges=gauges,workshop=workshop,grounds=grounds)

def galleries():
 ch('new-shift','The second drill','Use the second worker for ore or coal.','Your second sitting')
 story('new-shift','Build a second drill',
   '“The first drill keeps us busy,” says Inez. “The second one might pay for a day off.”',
   '@mill',
   ['Start at Nine Bells with one working drill and a spare hand. We start on Shift 2. If you took a detour, use your current shift.',
    'For more cash, build the ore drill on page {budget}. Then visit town on page {loaf}. To buy less fuel, ask Inez to find coal. Allow six extra shifts.',
    'To continue your game, choose Enter. Choose Resume the House. To practise on a computer, load A spare hand on page {practice}.'],
   [('budget','Build an ore drill'),('fuel-order','Ask Inez to find coal'),('stock','Read the ore and Ichor counts')])
 pair('budget','Pay for the new tunnel',
   'The tunnel and equipment cost $23. The pit keeps $24 in reserve. Check for at least $47 in the pit till before you build.',
   ('d/works-before-deposit','The House has $27. The pit has $28. After its $24 reserve, the pit can spend $4.'),
   ('d/deposit-quote','Send to pit moves $24 from the House. In this example the House has $3 left. The pit now has $52.'),
   ['1|At *Nine Bells*, choose *Pit statement*. This report shows the last shift. Our drill sold two units of ore for $10. Press *B* to return.',
    '2|Choose *Mine works*. If the pit has less than $47, choose *Send to pit $24*. Choose *Sign*. This costs one quarter.',
    '3|Read *Pit* now. If you saw *Check the till after the bell*, the sale can send cash above $28 back to you. If the pit still has less than $47, choose *Send to pit* again. Check *Used 0/4*. Choose *Sign*.',
    '4|At $47 or more, choose *Take command*. Press *Start (Enter)* as soon as the mine appears. Check for *SHIFT PAUSED*. Read pages {gauges} to {plan}.'],
   ('If the House has less than $24','In Mine works, choose Run the works. Choose Work a gang. Check both balances after each shift. If the pit reaches $47, skip the transfer. Otherwise, send $24 when you can.','rescue'))
 leaf('gauges','Read the mine display','Find Cash and Depth first. These are the two numbers you need to build the new drill. The picture shows the display before we paused.',kind='gauges',
  tip=('Before you resume','Keep the mine paused while you read pages {aim} and {plan}. In a live mine you earn cash when a truck sells. The shift bell adds no extra sale.'))
 pair('aim','Find the drill site',
   'A gallery is a horizontal tunnel. Start at column 11, depth 8. That puts you one square right of the shaft and four rows below the lift.',
   ('extra/drill-site','The arrow points to the white corners at column 11, depth 8. Cut this square first.'),
   ('extra/first-cut','DIG FACE shows the column and depth. Check both numbers before you cut. TUNNEL costs $2.'),
   ['1|Read the five orders on page {plan} while paused. Start at the lift at *X 10, depth 4*. Press *B* to resume. Press *Right* once. Press *Down* four times. The down arrow should show *8*.',
    '2|Press *A (Z)*. Check for *DIG FACE, X 11 DEPTH 8*. Leave this menu open. If the numbers differ, press *B*. Move the white corners. Try again.',
    '!Optional zoom after building|With the menus closed, press *A and B together* to zoom to 3×. On a keyboard, use *Z + X*. Release both buttons. Press both again to return to 1×.'],
   ('If you lose your place','An open order pauses the mine. In the live mine, Start pauses and B resumes. To find the lift again, press Select. Choose Return to lift.'),pointer=92)
 leaf('plan','Build the tunnel and drill',
   'Keep the depth at 8. The rail at column 11 connects the shaft to the drill. The lamp at column 12 lights both new squares. The five orders cost $23.',kind='workshop')
 side('new-rig','Assign the spare worker',
   'Needs a hand means the new drill has no worker. Leave the first worker at column 7. Give the spare hand the job at column 12.',
   ('training/extra/branch-zoom','The new drill is at the end of the track on the right. Check Stations for its worker.'),
   ('d/stations-unposted','Drill 12,8 Vacant means the drill at column 12, depth 8 needs a worker. Check the numbers before you sign.'),
   ['1|At *Nine Bells*, choose *Hands, rigs and coal*. Press *Right* for *Stations*. If the mine is still running, press *B* to reach Nine Bells first.',
    '2|Look for *Drill 12,8 Vacant*. Scroll with *Up* or *Down* if needed. Under that drill, choose *Post an idle hand*.',
    '3|Check the cost. Assigning this worker costs *$0* and *one quarter*. The pit already pays this worker’s wages.',
    '4|Choose *Sign*. Press *B* to close the receipt. Check that each drill says *Posted*.'],
   ('If you have no spare worker','Press Left for Crew. Choose Hire a hand $3. Check the wages before you sign. If there is no second drill on the list, check the site at 12,8.','hands'),width=218,reverse=True)
 pair('proof','Check that the drill cuts ore',
  'The truck collects ore from both drills. To test one drill, check how much ore remains under it.',
  ('d/stations-posted','Both drills now say Posted. The worker at 12,8 can run the new drill.'),
  ('d/east-drill-info','STAFFED confirms the worker is there. HP 12/12 means the drill is undamaged. The seam has 65 units left.'),
  ['1|Press *Left* for Crew. Open *Fuel locker*. Count the sacks. Press *B* until Nine Bells appears. If you have two sacks or fewer, buy coal on page {refill}. Then return here for step 2.',
   '2|Choose *Take command*. If needed, press *Select* and choose *Return to lift*. Press *Right* twice. Press *Down* four times. Press *A*. Choose *INFO*. Check *X 12 D8*. On the *GRADE 1* line, record the ore count beside *LEFT*.',
   '3|Press *B* twice. Let the mine run for a few seconds. Open *INFO* again. In our mine, *LEFT* fell from 67 to *65*. The drill cut two units.',
   '4|Press *B* twice to return to the mine. For our example, wait for the cash display to rise. Press *B* for Nine Bells. If you already bought coal, go to page {statement}.'],
  ('If LEFT does not fall','Close both panels. Press Select and choose Mine Status. Check STEAM. MISSING counts jobs without workers. To fill one, return to the mine. Press B. Open Hands, rigs and coal. Press Right for Stations.','cold'))
 pair('refill','Buy four sacks of coal',
  'After the live sale our pit has $52. The House pays for coal. Its $3 cannot cover the $8 bill.',
  ('d/fuel-shortage-quote','House cash is too low. The quote shows $8 for four sacks. The House has $3.'),
  ('d/second-draw-quote','Draw surplus transfers $28 to the House in this example. The pit keeps $24.'),
  ['1|At Nine Bells, choose *Hands, rigs and coal*. Choose *Fuel locker*. Choose *Buy coal x4*. If you can pay, go to step 4.',
   '2|If you see *House cash is too low*, press *B* until Nine Bells appears. Choose *Mine works*. Choose *Draw surplus*. Choose *Sign*.',
   '3|In Mine works, choose *Crew and fuel*. Choose *Fuel locker*. Choose *Buy coal x4* again.',
   '4|Check the total and the time. Each sack costs $2 here. Look for *Closes this shift*. Choose *Sign*. Read *Bunker now*. If you came from step 1 on page {proof}, press *B* until Nine Bells appears. Return to that page for step 2.'],
   ('If the transfer is too small','On the refused quote, choose Find work. Choose Work a gang to earn $6. Check the price again after each shift.','rescue'))
 pair('statement','Compare the two sales',
   'Net gain is your profit after costs. Here the new drill adds $7 for each shift in the books. At that rate you recover $23 in four shifts.',
   ('d/one-drill-statement','One drill sold two units for $10. The pit paid $5 in costs and earned $5.'),
   ('d/two-drill-statement','Two drills sold four units for $20. After $8 in costs, the pit earned $12. That is $7 more per shift.'),
   ['1|Check the coal receipt or *Fuel locker*. We had nine sacks and bought four. The order closed the shift. The boiler used two sacks. We had *eleven* left.',
    '2|Press *B* until Nine Bells appears. Open *Pit statement*. Compare *Filed ore sold* and *Net gain*. *Report age 0* means you have the latest statement.',
    '3|If the order did not close the shift, press *B*. Check fuel. Choose *Run one shift* at Nine Bells. Reopen *Pit statement*.',
    '4|Press *Start*. Choose *Save to cartridge*. Wait for *SIGNED AND SEALED*. Our save shows *Shift 4*, House *$31* and pit *$28*. For the trip to town, go to *page {loaf}*.'],
   ('Your two ore drills are ready','Continue to Saint Orra on page {loaf}. Pages {stock} to {survey} explain ore and Ichor. Pages {fuel-order} to {coal-join} show a different start with a coal drill.','loaf'), next=('loaf','Continue to Saint Orra'))
 pair('stock','Which number is Ichor?',
   'Ichor is a mineral. Sell it or make Tonic. The drop marks your stock. Read the pictures or try the optional computer lesson.',
   ('ore/three-before','Ore at drills counts ore still in the ground under connected drills. You have 55 units to mine and 2 Ichor in store.'),
   ('ore/three-receipt','After three shifts, 49 units of ore remain. The House has 5 Ichor. The crew sold six units of ore.'),
   ['1|In *LESSONS.html*, start *A spare hand* on page {practice}. At Nine Bells, choose *Mine works*. Choose *Run the works*. Close Quill’s note with *A*.',
    '2|Choose *Run one shift*. The drill cuts two units. *Ore at drills* falls from 55 to 53. The House receives one Ichor. *Ichor held* rises from 2 to 3.',
    '3|To keep changes, save and export first on page {portable}. Click *Reset lesson*. Press *A (Z)* on *Enter*. Choose *Resume the House*. Repeat step 1 from Nine Bells. Choose *Run three shifts*. Look for *Sold 6 ore* and *Ichor +3*. We gained $15.'],
   ('Why does the statement say 2 sold?','The receipt totals three shifts. Press B twice. Choose Pit statement. Filed shift 5 shows only the last shift. Press Down to find Warehouse now 5 Ichor.'),icon=2)
 leaf('rock','Identify rock, water and ore',
  'Water and some ores flash. Move the white corners onto the flashing square. Press A. Choose INFO. Check the name before you dig.',kind='grounds',
  tip=('If ORE SURVEY opens','LEFT shows how much ore remains. $/ORE gives the price of one unit. DRILL ROW shows where the drill goes, one square above the ore.'))
 pair('survey','Read an ore survey',
  'For this example, load The cavern watch on page {practice}. In your campaign, try these checks when you find a flashing seam. Your numbers can differ.',
  ('ore/copper-bare-flash','The white corners mark the copper at X 13, depth 33. The number beside the down arrow shows the depth.'),
  ('ore/copper-bare-info','DRILL ROW 32 is one square above the copper. Extraction I unlocks the heavy drill for grade 2 ore.'),
  ['1|Choose *Take command*. Press *Select*. Choose *Return to lift*. Move *Right* three squares, then *Down* to depth 33. Press *A* on the ore. Check for *CLEAVABLE COPPER X 13 DEPTH 33*.',
   '2|Choose *INFO*. Read *DRILL ROW*. The *heavy drill* goes at column *13*, depth *32*. It needs light, a worker and a route to the lift.',
   '3|Check *19 LEFT* and *$8/ORE*. Selling all 19 units earns *$152* before costs. The drill cuts up to four units at a time. That takes at least five cuts.',
   '4|Leave *INFO* open to pause the mine. When ready, press *B* twice to resume. In practice, *Close lesson* discards this copy. Export it first if you want to keep it.'],
  ('If you see AQUIFER','You found water. Look for a different square. The copper in this lesson has a jagged crack. A regular drill cannot cut it.','rock'))
 side('fuel-order','Ask Inez to find coal',
  'Start at Nine Bells with one drill and a spare hand. If you have two ore drills, keep that save. Continue on page {loaf}.',
  ('c/fuel-quote','The first job costs $8. Inez estimates $31 for all the work. The spending limit is $80.'),
  ('c/work-on-file','Survey due next shift means you have authorised the work. The House has paid $0 so far.'),
  ['1|Use the save from page {save} or practise with *A spare hand* on page {practice}. Open *Hands, rigs and coal*. Check *Crew* for *Idle 1*. Press *B* to return.',
   '2|At Nine Bells, choose *Mine works*. Choose *Survey and work orders*. Choose *Fuel / find coal*.',
   '3|Check the first job, *Sink shaft*. Work can start at the next bell. Inez must leave $12 in the House and $28 in the pit.',
   '4|Choose *Sign*. Choose *Read the work order*. Signing takes one quarter. The House pays for each job when the crew does it.'],
  ('Already have two ore drills?','Keep your save. Go to Saint Orra on page {loaf}. You can add coal later. Hire another worker first if your two drills already have workers.','loaf'))
 pair('fuel-work','Check the work after each shift',
   'The plan takes six shifts. In this lesson, the bunker empties during Shift 7. The coal drill starts on the next shift.',
   ('c/fuel-progress-1','Last Sink shaft means Inez extended the shaft. Her plan leads to column 8, depth 12. The first job cost $8.'),
   ('c/work-finished','Instruction completed confirms that Inez installed the coal drill. Six jobs cost $31.'),
   ['1|Press *Select*. Go to *Works*. Choose *Run the works*. If *The shift bell* opens, press *A*. Choose *Work a gang +$6*.',
    '2|Check House cash. You earned $6. The pit sent $5. Inez spent $8. Your balance rose from $27 to *$30*.',
    '3|Press *Select*. Go to *Works*. Choose *Works orders*. Check the last job and the amount spent. Press *B* to return to Works.',
    '4|Choose *Run the works*. Choose *Work a gang* once per shift. Repeat step 3 after each job. In the lesson, five more shifts finish the drill. Look for *Instruction completed* at Shift 8.'],
   ('If work stops','If the last job has not changed, check both reserves. On Works, check Crew & stations for a free hand. In Coal bunker, check fuel before advancing a shift.','cold'))
 side('hew','Collect four sacks for $0',
   'A working coal drill fills the bunker. If the boiler stops, you can still ask the crew to bring up coal by hand.',
   ('c/coal-face-at-3x','The drill is at column 8, depth 12. The coal is in the dark band below it.'),
   ('c/hew-receipt','The crew brought up four sacks. The bunker now holds five.'),
   ['1|Press *Select*. Go to *Works*. Choose *Crew & stations*. Press *Right* for *Stations*. Check for *Drill 8,12 Posted*.',
    '2|Press *Left* for *Crew*. Choose *Fuel locker*. Choose *Hew coal by hand*. Leave room for four sacks. The drill needs a worker, a route to the lift and coal beneath it. Check that its condition exceeds zero.',
    '3|Check the price and time. Four sacks cost *$0* and *two quarters*. Choose *Sign*. In the example, the bunker goes from 1 to 5. Coal underground falls from 20 to 16.',
    '4|If you are continuing the coal route, leave the receipt open. Follow the next page to build a third drill.'],
   ('If you only wanted to try coal','In your campaign, you can save now and visit town on page {loaf}. One ore drill earns less. In practice, save and export before Close lesson. To try two ore drills, open Four ore sold.','loaf'),reverse=True)
 pair('three-rigs','Add an ore drill after coal',
  'Use this page only if you mined coal first. The coal drill needs its worker. Hire a third hand to run the new ore drill.',
  ('fuel/hire-quote','Hiring costs $3. Three workers cost $12 every 96 live ticks or $4 per away shift.'),
  ('fuel/all-three-posted','The west drill is at 7,8. The coal drill is at 8,12. The new east drill is at 12,8. All three say Posted.'),
  ['1|After hewing coal, press *B* to close the receipt. Choose *Hew coal by hand* again. Choose *Sign*. Check the fuel count. Two loads add eight sacks. If you started with one, expect nine. We used one during a mine visit.',
   '2|Press *B* twice to reach Crew. Choose *Hire a hand $3*. Choose *Sign*. Press *B* twice for Nine Bells. If the pit has at least $47, skip the transfer. Otherwise, choose *Mine works*. Choose *Send to pit $24*. Choose *Sign*. Return to Nine Bells.',
   '3|Read page {plan} first. Choose *Take command*. From the lift at *10,4*, press *Right* once. Press *Down* four times. Press *A*. Build the gallery at depth 8 for $23.',
   '4|Follow page {new-rig} to assign the third worker. Check for three *Posted* entries. Press *B* to return to Nine Bells.'],
  ('Before travelling','Check Fuel locker. If you have fewer than seven sacks, buy four. Our slower run used this refill. Keep the coal worker at 8,12 while that seam has fuel.','refill'))
 pair('coal-join','Take the coal route to town',
  'You now have two ore drills and a coal drill. Start Chapter III at Nine Bells. Follow pages {petition} to {box}. Use this page to compare your budget with ours.',
  ('fuel/saint-orra-arrival','The coal route reached Saint Orra at Shift 11 with $45 in the House. The coal drill helped keep the bunker full.'),
  ('fuel/cinder-quote','In this example, one Cinder costs $17. The House has $25 left after the clue and patent. Buying leaves $8.'),
  ['1|Follow *Bread on the Tally* from page {petition}. Buy the first clue for $2. Our House now has $43. We can afford *Haulage I*, one Cinder and the $2 case fee without selling Ichor.',
   '2|If you have enough cash, skip the sale on page {market}. Visit the College for Haulage. Return to the Exchange. Buy one Cinder. Keep $2 for Nine Bells.',
   '3|Return to Nine Bells on page {box}. Choose *Warm the tally box*. Choose *Sign*. Check for *Evidence taken*. The practice run reached Shift 13 with *$30* in the House and *eight sacks*.',
   '4|Before Chapter IV, choose *Mine works*. Choose *Run the works*. Choose *Work a gang*. Our House reached $44. Check your bunker again.'],
  ('When the coal seam runs out','The station can still say Posted. Check COAL LEFT in INFO. Buy coal to keep both ore drills working. Use the standing bid on page {bid} before another long trip.','bid'))
