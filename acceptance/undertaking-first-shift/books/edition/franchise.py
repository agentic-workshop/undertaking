from first_shift import *
import candidacy

def gods(b,p):
 t=mast(b,p)
 for i,(art,title,case,hint,interest) in enumerate([
  ('@bell','The Bell Below','The Last Name','At the ferry, coat buttons ring in pairs. The Bell is linked to Cinder.',
   'The Bell wants a record of who died and who profited. In The Last Name, look for the person who bought a dead worker’s time.'),
  ('@stag','The Hollow Stag','The Hungry Mile','Look for velvet on the cuffs or antlers on the viaduct. The Stag is linked to Salt.',
   'The Stag claims the old roads. In The Hungry Mile, find out who fenced the route that farmers used to move cattle.'),
  ('@moth','The Moth Queen','Ada’s Winter Face','Look for wings in the coat hems or scales on a plate. The Queen is linked to Ichor.',
   'The Queen lends people other bodies to do their work. In Ada’s Winter Face, check who earns the wages and who loses sleep.')]):
  y=t+181*i
  b.line(L,y,R,y,FAINT,.55)
  b.frame(art,L+4,y+23,183,3.6)
  b.cap(case,L+95,y+139,9.05,b.acc,'c',186,1.04)
  x=L+213
  b.text(title,x,y+26,'Ser',18,b.acc)
  n=b.para(hint,x,y+36,U-213,'TextB',14.4,17.6)
  n=b.para(interest,x,n+8,U-213,'Text',14.4,17.6)
  if n>y+174:b.fail('god',i,n-y)
 tipline(b,p);foot(b)
types['three-gods']=gods

def franchise():
 ch('council','The City Council','Win three votes and stand for Lord Provost.','From the mines to office')
 story('council','Run for Lord Provost',
  'This chapter shows what starts the final countdown. You can check the election rules without starting it.',
  '@crown',
  ['“If you want the Glassworks vote,” says Inez, “you might start by asking the glassworkers.”',
   'Continue the House from Chapter IV. We use the income from two mines to win three wards and make supplies for Mount Orra.',
   'The optional computer lesson starts with two votes. You can try it without changing your campaign.'],
  [('election-list','Continue your campaign from Nine Bells'),('standing','Practise with One more vote on a computer'),('paths','Check what you need for Mount Orra')])
 candidacy.prepare()
 candidacy.supplies()
 candidacy.majority()
 side('standing','Read a family’s standing',
  'Optional computer lesson. In your campaign, use page {own-election}. If you already won office, skip to page {paths}. Here Glassworks needs one point.',
  ('poll/restored','One more vote starts at the Exchange in Saint Orra. Check for Shift 49 and $125.'),
  ('poll/eberl-standing','Standing 55 Open is Eberl’s opinion of your House. Support 2/5 is your backing in Glassworks.'),
  ['1|Open *One more vote* in *LESSONS.html*. Choose *Play lesson*. Click the game. Press *A* at the title. Choose *Resume the House*.',
   '2|Press *Select*. Go to *Deed*. Choose *Reputation & patrons*. Choose *Eberl*. Check *Standing*, *Support* and *Canvass fee*.',
   '3|Choose *Review audience* to see what Eberl wants. Giving Glass can improve your standing with Eberl. Check the effect on the rival family. Press *B* to leave the offer unsigned.',
   '4|Press *B* until the *Deed* tab appears.'],
  ('An alliance can save you money','An allied family has at least 65 standing. It reduces the price of a canvass by $3. A hostile family has less than 35 standing and adds $3.'))
 pair('ward-votes','Find a ward that needs support',
  'An open ward with at least three support points counts as one vote. A closed ward loses its vote until you restore service.',
  ('poll/ward-count-before','Physic Row and Engine Hall each say Vote held. Glassworks has 2/5. Seal Court is still available to lease.'),
  ('poll/ward-guard','Guard 4 measures protection against a rival taking support. Steward Vacant means nobody manages that ward.'),
  ['1|On *Deed*, choose *City Council*. Choose *Compare ward support*. Read the *Support* tab. Look for *Needs 3* under Glassworks.',
   '2|Press *Right* for *Guard*. A higher number helps you keep support. A steward, a patrol or an alliance can improve it. A rival can take support when a shift ends.',
   '3|Press *Left* to return to *Support*. A canvass asks residents to back you. It normally adds one point. Glassworks needs exactly one.',
   '4|Before you spend a shift, check the mountain clock on the next page.'],
  ('Another way to gain support','Leverage is a favour you can spend. An Exchange commission can earn one. Spend 1 leverage normally adds two support points in one quarter. This House has none.','glass-stamp'))
 pair('tremors','Check the deadline before you act',
  'The Old God under Mount Orra is called the Sleeper. When it wakes, you have 28 shifts to finish the campaign.',
  ('poll/tremors-at-the-bell','The canvass takes Tremors from 94 to 95 at the next bell. This House already has four new leases and two votes.'),
  ('poll/glassworks-canvass','Leave Canvass highlighted. The price is $14 and one shift. There is no confirmation screen.'),
  ['1|Press *Select*. Go to *Trade*. In *The counting room*, choose *Balance sheet*. Press *Right* until you reach *Industry*. Read *Tremors*.',
   '2|All three conditions must apply at a bell. *Tremors* must reach at least *95*. Count at least *four new leases* after Nine Bells. Mines, wards, Iron Depot and Dove Relay all count. You need at least *two live votes*.',
   '3|Press *Select*. Go to *Deed*. Choose *City Council*. Choose *Compare ward support*. In the *One more vote* lesson, choose *Manage support* under *Glassworks*. Highlight *Canvass +1*. Stop.',
   '4|Keep *Canvass +1* highlighted. Do not press *A (Z)* yet. In this lesson the next bell wakes the Sleeper. Turn the page when you are ready.'],
  ('Before committing on your own save','If the Sleeper is still asleep when you take office, signing wakes it. Check your supplies and travel time first under Deed, The three paths.','paths'))
 pair('canvass','Win the Glassworks vote',
  'The canvass takes one full shift. On this save the Sleeper wakes before you stand for election.',
  ('poll/ward-count-after','Glassworks now has 3/5 support. Each of the first three wards says Vote held.'),
  ('poll/council-three-votes','Live votes 3 Need 3 confirms your majority. Crisis time left shows 28 shifts.'),
  ['1|On *Canvass +1 $14 1 shift*, press *A (Z)* once. This spends the money now. Look for *Awake. 28 shifts left*. Choose *Return*.',
   '2|Press *Select*. Go to *Deed*. Choose *City Council*. Choose *Compare ward support*. Check that Glassworks says *Vote held*.',
   '3|Press *B* to return to the Council. Check *Live votes* and *House cash*. The House started with $125. It spent $14 and received $9 during the shift. You have *$120*.',
   '4|Leave the Council open. The countdown has started. Reading this menu does not use a shift.'],
  ('If a vote disappears','If the ward closed, open Service & patrols. Choose Review repair bill on page {lost-votes}. If a rival took a point, check Guard on page {ward-votes} before you canvass again.','lost-votes'))
 side('provost','Take office as Lord Provost',
  'In the One more vote lesson, return to the Election tab in City Council. For your campaign, use the example on page {own-provost}.',
  ('poll/election-quote','The Council uses the last filed condition of each pit. This House has two leases. Neither report shows a working pit.'),
  ('poll/council-after-election','After signing, the Council offers Ascend Mount Orra. The crisis clock still shows 28 shifts.'),
  ['1|Check *Time to sign* on the Election tab. Signing uses one quarter. If you already used three quarters, it ends the shift. The deadline keeps running.',
   '2|Choose *Stand for Lord Provost*. This opens a quote. You need two leases. Each pit reported out of action adds *$18* to this offer. Both reports show trouble. The bond is *$36*.',
   '3|Repairing a mine before you sign can lower the bond after the next report. To accept the current offer, choose *Sign*. Look for *Lord Provost*. The lesson leaves *$84*, *28 shifts* and the Seal.',
   '4|Choose *Read the three paths*. Leave it open. Continue on page {paths}.'],
  ('Check your title later','Choose Return on the election receipt. Press Select. Go to Deed. Choose City Council. Look for You are Lord Provost. For a different election, try page {audience}.','audience'),next=('paths','Compare the three paths'))
 pair('audience','Try an alliance instead',
  'Optional computer replay. First compare the paths on page {paths}. Before Reset lesson, save and export your play. The alliance costs your only Glass.',
  ('poll/review-audience','Eberl asks for one Glass. Signing raises Eberl’s standing from 55 to 67. Falk’s falls from 62 to 58.'),
  ('poll/eberl-after-audience','Eberl is now Allied. Guard rose from 4 to 6. A canvass would cost $11. Support is still only 2/5.'),
  ['1|To try the other route, reset *One more vote*. Resume the House. Follow page {standing} to *Review audience*. This time choose *Sign*. Choose *Read their new terms*. Check for *Allied*.',
   '2|Press *B* twice. Choose *City Council*. Choose *Compare ward support*. Under Glassworks, choose *Manage support*. Choose *Spend 1 leverage*. The audience earned you this favour.',
   '3|Check for *Support 2 to 4*. Choose *Sign*. Press *B* twice to reach the Council. Choose *Stand for Lord Provost*. Check the $36 bond. Choose *Sign*.',
   '4|Choose *Read the three paths*. This time you have $89 and a vote from Glassworks. On the Warden tab, check *Glass Need 1 Held 0*.'],
  ('What did the alliance cost?','We won earlier and kept $5 more cash. We gave away the Glass we need for Warden. Stay in One more vote. Replace the pane on the next page.','replace-glass'))
 pair('replace-glass','Replace the Glass you gave Eberl',
  'Stay in the same lesson. Do not reset. If Warden shows Glass Need 1 Held 0, replace the pane before leaving Saint Orra.',
  ('training/options/buy-one-glass-quote','Buying one Glass costs $21. The House has $89. Signing leaves $68 and ends Shift 49.'),
  ('training/options/glass-coil-seal-held','Check the three Held counts on Warden. A 1 on each line means you have all three goods.'),
  ['1|From the *Warden* supplies, press *B*. On the election receipt, press *Down*. Choose *Return*. Check for *F7 Exchange*. Press *A* to enter.',
   '2|Choose *Glass*. Choose *First to buy*. Check *Quantity 1* and the price. Press *A* to buy. Look for *BOUGHT Glass*.',
   '3|Press *B*. Press *Select*. Go to *Deed*. Choose *The three paths*. Check *Glass Need 1 Held 1*. Our House received $9 at the bell. It now has *$77* and *27 shifts left*.',
   '4|Continue to Mount Orra on page {summit-trip}. After the trip you have 26 shifts left. This is one fewer than in the example after the canvass.'],
  ('To make the pane instead','On Deed, choose City Council. Choose Compare ward support. Under Glassworks, choose Manage support. Choose Refine. Choose Make one. Check for one Cinder and one Salt. Sign. Follow step 3.','paths'),next=('summit-trip','Continue to Mount Orra'))
 ch('mountain','Mount Orra','Compare the three paths.','Before the last trip')
 story('mountain','Plan the climb',
  'You can inspect all three paths without choosing an ending. Stop here if you want to discover the mountain on your own.',
  '@peak',
  ['One of three Old Gods sleeps under Mount Orra. Witnesses can help you identify it before it wakes.',
   'Pack the goods your workshops made. Each vote in the latest ward reports adds one point of resolve for the trials.',
   'For the controls at the summit, see page {summit-trip}. The worked example shows one solution.'],
  [('paths','Compare the three paths'),('gods','Recognise the three Old Gods'),('buttons','Return to the controls')])
 pair('paths','Choose what to take',
  'On the election receipt, choose Read the three paths. To check before the election, press Select. Go to Deed. Choose The three paths.',
  ('poll/paths-provisions','Warden needs Glass, Coil and a Seal. Compare Need with Held. The order of the first two goods depends on the Sleeper.'),
  ('poll/usurper-provisions','Usurper needs an oath at Ash Chapel. Pack one Tonic for the oath and one for the first trial.'),
  ['1|Use *Left* and *Right* to compare paths. On *Warden*, your aim is to *Seal the mountain*. Keep one of each listed good. The Seal you used to stand for election still counts.',
   '2|On *Usurper*, you aim to *Crown a rival*. Take two Tonic. Use one for the oath at Ash Chapel and one for trial 1. Bring your ally’s ore for trial 2 and a Seal for trial 3.',
   '3|On *Ascendant*, you *Open the gate* to take power yourself. Check *Need* and *Held* after the Sleeper wakes. If both trials need Ichor, take two.',
   '4|Return to *Warden*. Press *Down* to reach *Road to Mount Orra*.'],
  ('Before you swear an oath','An oath commits you to a rival god. Choosing a different path later breaks it. For the two other preparations, see page {other-paths}. To stay on Warden, go to page {road-time}.'))
 pair('other-paths','Prepare for a different ending',
  'Both examples start after our election. Choose one plan. If you want to try both, keep a save from before the oath.',
  ('training/options/usurper-with-oath','Usurper after the oath. Tonic Need 1 Held 1 means we can pay for the first trial. The Bell Below wants Cinder.'),
  ('training/options/ascendant-stock','Ascendant after the Moth Queen wakes. Two trials need Ichor. Need 2 Held 32 means we have enough for both.'),
  ['!Usurper|1|Open *The three paths*. Choose *Usurper*. Check for two Tonic. We bought a second at the Exchange for $25. If the shelf is empty, make one at Physic Row.',
   '2|Check travel time on the next page. On *Road to Mount Orra*, choose *Ash Chapel*. Check the trip. Choose *Set out*. At the Chapel, choose *Oath 1 Tonic*. We chose *The Bell Below*. Read the offer. To agree, choose *Sign*.',
   '3|On *Usurper*, check for *Oath sworn*. The Bell takes Cinder, the Stag takes Salt and the Queen takes Ichor. Keep one Tonic and a Seal. Open *Road to Mount Orra* on this tab.',
   '!Ascendant|Stay free of the oath. On *Ascendant*, read *Need* for both opening trials after the Sleeper wakes. Keep the Seal for the third. Check the road on this tab.'],
  ('At the summit','For Usurper, choose Crown a rival. For Ascendant, choose Open the gate. For the full steps and outcomes, see pages 260 and 261 in the separate Playthrough Atlas PDF.'))
 pair('road-time','Count the shifts you need',
  'The clock must show at least one shift when you answer the third trial. T28 means 28 shifts left. Count travel time and signatures.',
  ('poll/read-the-road','After the election, the Warden route needs one shift on the road and two for the first two trials.'),
  ('poll/usurper-road','The Usurper travels to Ash Chapel first. One shift to the Chapel plus two to the mountain makes three for travel alone.'),
  ['1|Read *Crisis shifts left*. We have 28 here. At *3/4 Used*, a quarter-shift signature ends the shift. That bell subtracts one from the countdown.',
   '2|Read *Bells before last trial*. You need at least one more shift than this number. For three bells, keep four shifts. Allow more for extra stops.',
   '3|Press *Right* for *Usurper*. Changing tabs returns to supplies. Scroll down to *Road to Mount Orra* again. The oath takes one quarter. The planner shows five bells. This trip needs at least six shifts left.',
   '4|Press *Left* for Warden. Press *Down* until *Resolve and relics* appears. Pressing *A* on a destination opens a travel offer.'],
  ('If time is short','At Ash Chapel, read the Tonic offer. Here it adds five shifts for one Tonic and a quarter. If signing ends a shift, you gain four. Subtract the travel time too.'))
 side('resolve','Keep at least one resolve',
  'Resolve measures how much harm you can take in the trials. If it reaches zero, you lose. You can check the risk before you travel.',
  ('poll/read-resolve','This example starts with 4 points. Three filed votes add 3. Binding I adds 1. That gives 8 resolve.'),
  ('poll/next-objective','Once you have the supplies, open Deed. Choose Next objective. Find Mount Orra opens the route.'),
  ['1|Read *Starting resolve now*. Start at 4. Add one per filed vote and one per Binding rank. A living City Regent adds one.',
   '2|Read *Warding rank*. Rank I reduces danger in trial 1. Rank II covers trials 1 and 2. Rank III covers all three. Find Warding on the *State* tab in the Patent Book.',
   '3|A rite is a set of three trials. Read *Rite relic adds to resolve*. A plus sign means starting this rite uses that heirloom’s bonus. Choose when to save on the next page.',
   '4|At a trial, read the loss beside each answer before you press *A*. If you have 4 resolve, a loss of 3 leaves 1. A loss of 4 ends the attempt.'],
  ('If the requested good is missing','Use 1 leverage spends a favour. Defy costs no item and increases the loss. Compare the numbers first. Withdraw takes a shift. You lose what you already spent.'),reverse=True)
 pair('summit-trip','Travel to Mount Orra',
  'Check that you have the goods for all three trials. Our example uses Warden. The next pages show a trial and one solution.',
  ('finish/03-travel-quote','The trip from Saint Orra costs one shift in this lesson. Arrive 51 is the date. T28 is the time left before travel.'),
  ('finish/05-save-before-rite','Shift 51 is the summit. Saved 49 is before the election. On a cartridge you can keep only one.'),
  ['1|In *The three paths*, choose your tab. Check *Need* and *Held*. For *Warden*, take Glass, Coil and Seal. Replace any Glass you used for an audience.',
   '2|Scroll to *Road to Mount Orra*. If you are on *Resolve and relics*, press *Up*. Choose *Mount Orra*. Check the journey and remaining time. Choose *Set out*. If *At the summit* appears, press *A*. Here T28 drops to *T27*.',
   '3|To keep the earlier save, stay on the summit menu. Do not save here. Skip step 4. Go to page {read-a-trial}. You can return to the earlier date to try another ending.',
   '4|For a quick retry at the summit, replace the earlier save. For browser backups, see page {portable}. Press *Start*. Choose *Save to cartridge*. After *SIGNED AND SEALED*, press *B* twice. Stay on the summit menu.'],
  ('To avoid the solution','Continue on the device. Keep at least one resolve and one shift left. To skip the worked answers in this book, turn to page {gods}.','gods'))
 leaf('read-a-trial','Read a trial before you answer',
  'On the summit menu, wait before choosing a path. Seal the mountain starts the Warden trials. You cannot save during a trial.',kind='read-trial',
  tip=('If your supplies differ','Check Held before choosing an answer. Withdraw takes one shift and returns you to the summit. You get no refund for goods or favours you spent.','resolve'))
 leaf('finish-warden','Complete the Warden trials',
  'Optional solution for our campaign and One more vote after the canvass. Both still have Glass. Other games can ask for different goods. Read each line before pressing A.',kind='finish-warden',
  tip=('To keep this lesson save','In the browser, export the summit save before closing the lesson. Reset lesson returns to Shift 49. The full campaign has its own save.','portable'))
 leaf('gods','Recognise the three Old Gods',
  'Only one sleeps under the mountain in each game. These clues help you interpret the evidence in the Casebook.',kind='three-gods',
  tip=('Where to look','Press Select. Go to Deed. Open Casebook & relics. Use Left and Right for Bell, Stag or Moth. Each tab contains investigations about that power.','coats'))
 pair('signs','Find Vesna Baths',
  'Optional trip after your first save on page {save}. Dr Vesna treats miners. Her report can identify the Sleeper. If you reached the summit, keep your save.',
  ('training/vesna/public-map-selected','G08 is at the top left. Open ground describes the terrain. Read the destination on the line below it. Look for Vesna Baths.'),
  ('training/vesna/public-site','File pays you $9, two Ichor and one note. Buy her eye wash costs you $5 for one Tonic. Read both offers before pressing A.'),
  ['1|Start at Nine Bells on Shift 2 or load *A spare hand* on page {practice}. If you already visited the Baths, turn the page.',
   '2|At Nine Bells, choose *Regional map*. If Quill appears, press *A*. On deed 51A7, move *Up* once from H08. Check for *Vesna Baths*. Press *A*. Close Quill’s travel note with *A*.',
   '3|Check that the trip takes one shift. Choose *Set out*. We arrive on Shift 3 with *$27* and *two Ichor*.',
   '4|Each choice takes one shift. Pressing *A* commits the highlighted choice immediately. Compare the results on the next page first.'],
  ('If your deed is different','Search the regional map for Vesna Baths. Use the name under the pointer. Locations can change between deeds.','road'))
 pair('vesna','Read the clue and the payment',
  'The line “Each eyelid bears a wing” appears on both receipts here. It points to the Moth Queen. The words change with the Sleeper.',
  ('training/vesna/public-receipt','File. Look below Filed for public inquiry for Ichor x5, Notes 1 and +$9. Your House now has $41.'),
  ('training/vesna/private-receipt','Buy her eye wash. Tonic held 1 confirms the purchase. The $5 cost offsets the $5 delivery from home.'),
  ['!Public filing|Press *A* on *File*. The House receives $9, two Ichor and a survey note. The mine also sends $5 and one Ichor. Your $27 becomes *$41*. Your two Ichor become *five*.',
   '!Private deal|From the same starting point, choose *Buy her eye wash*. You pay $5 for one Tonic. The mine sends $5 and one Ichor. Your balance stays at *$27*. You have three Ichor.',
   '!Follow the investigation|Choose *Follow Bellows* or *Follow Orchard* to locate the next witness. Check fuel before travelling. Three public reports earn one leverage. Buying eye wash rules out that reward.'],
  ('Where to find more clues','The separate Playthrough Atlas PDF shows the witnesses on page 154 and the case files from page 194. Pages 248 to 264 show the trials and endings.','gods'))

def warden_table(b,p):
 from almanac import gridtable
 t=mast(b,p)
 top=bodyfit(b,['1|Choose *Seal the mountain*. If *Keep your resolve* opens, close it with *A*. At each trial, highlight the requested good. Press *A* once to spend it. There is no confirmation.'],L,t,U,t+90,16,14.6,method='top')
 after=gridtable(b,top+18,[
 ('1','Give 1 Glass','8 to 8','27 to 26'),
 ('2','Give 1 Coil','8 to 7','26 to 25'),
 ('3','Give 1 Seal','7 to 5','25 to 25')],
 [83,196,133,148],['Trial','Answer','Resolve','Shifts left'],39,15.5)
 limit=tipline(b,p)
 bodyfit(b,['2|The first two answers each use a shift. The third ends the rite immediately. If the clock or resolve reaches zero, you lose. The loss screen says *THE EMPTY CHAIR*.',
  '3|Look for *THE WARDEN*. Read the ending. Choose *Read the last ledger*. Check *Resolve 5*. We finished at Shift 35 after the bakehouse verdict and Shift 34 after wages in coin. The practice game reached Shift 53. Press *B* to return.',
  '!To try again|The ending leaves your last save intact. To leave the ending, choose *Another undertaking*. Choose *Return to saved shift*. Check the date. Choosing *Restore the House* discards unsaved play. The summit save restores all three goods and T27.'],L,after+21,U,limit,16.2)
 foot(b)
types['finish-warden']=warden_table


def read_trial(b,p):
 from almanac import gridtable
 t=mast(b,p)+5
 left=L+4; w=280; scale=w/160
 end=b.frame('training/finale/07-trial-1',left,t,w)
 # Handheld coordinates. Keep all three readouts visible, including the minus sign.
 for x1,x2,yt,c in [(45.3,92.3,87.2,MINT),(99.5,119.9,87.2,GOLD),(120.2,135.4,103.2,'ffafb0')]:
  b.rect(left+x1*scale,t+yt*scale,(x2-x1)*scale,9.35*scale,None,c,1.05)
 xx=left+w+24
 for j,(col,title,label) in enumerate([
  (MINT,'Resolve 8','You have 8 points. If you lose all 8, your House fails the trial.'),
  (GOLD,'T27','You have 27 shifts left. The first two answers each use a shift.'),
  ('ffafb0','Loss of 0','The last number on the selected line is the loss. Here the Glass costs no resolve.')]):
  y=t+3+j*85
  b.rect(xx,y+2,12,12,DEEP)
  b.rect(xx+2,y+4,8,8,col)
  b.text(title,xx+21,y+14,'Ser',16.4,b.acc)
  bot=b.para(label,xx,y+22,R-xx,'Text',14.15,17.35)
  if bot>y+85:b.fail('read trial',j,bot-y)
 y=end+29
 b.text('Compare the answers',L,y,'Ser',19.2,b.acc)
 y=gridtable(b,y+14,[
  ('Give 1 Glass','1 Glass','You have one. Resolve stays at 8.'),
  ('Use 1 leverage','1 favour','Held 0 means this answer is unavailable.'),
  ('Defy','No goods','You lose 4 resolve. You have 4 left.')],
  [137,124,299],['Choice','You spend','Result here'],36.7,14.25)
 limit=tipline(b,p)
 bodyfit(b,['Use *Up* or *Down* to highlight your answer. Check the loss on that line. Press *A (Z)* only when you are ready. The game takes payment immediately.'],L,y+14,U,limit,15.6)
 foot(b)
types['read-trial']=read_trial
