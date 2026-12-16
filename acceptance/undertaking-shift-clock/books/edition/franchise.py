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
   'In Ada’s Winter Face, start at Ash Chapel. Choose Open Vesna’s locket. Find out why Ada wants her hands back.')]):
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
   '3|Press *A* on *Review audience*. Read the cost, the changes in standing and *Last Glass for Warden*. Press *B* to cancel. The pane is needed for a Warden trial.',
   '4|Press *B* until the *Deed* tab appears.'],
  ('An alliance can save you money','An allied family has at least 65 standing. It reduces the price of a canvass by $3. A hostile family has less than 35 standing and adds $3.'))
 pair('ward-votes','Find a ward that needs support',
  'An open ward with at least three support points counts as one vote. A closed ward loses its vote until you restore service.',
  ('poll/ward-count-before','Physic Row and Engine Hall each say Vote held. Glassworks has 2/5. Seal Court is still available to lease.'),
  ('poll/ward-guard','Glassworks has Guard 4, including 1 from the Pit Union. Steward Vacant means the ward has no steward.'),
  ['1|On *Deed*, choose *City Council*. Choose *Compare ward support*. Read the *Support* tab. Look for *Needs 3* under Glassworks.',
   '2|Press *Right* for *Guard*. Guard helps you keep support at a shift bell. A steward, a patrol or an alliance can raise it. The Guard tab shows where the bonus comes from.',
   '3|Press *Left* to return to *Support*. A canvass asks residents to back you. It normally adds one point. Glassworks needs exactly one.',
   '4|Before you spend a shift, check the mountain clock on the next page.'],
  ('Another way to gain support','Leverage is a favour you can spend. Deliver goods on a commission at the Exchange to earn one. Spend 1 leverage adds up to two support points in one quarter. This House has none.','glass-stamp'))
 pair('tremors','Check the deadline before you act',
  'Tremors measure how close the Old God is to waking. When the Sleeper wakes, you have 28 shifts to finish.',
  ('poll/tremors-at-the-bell','The canvass takes Tremors from 94 to 95 at the next bell. This House already has four new leases and two votes.'),
  ('poll/canvass-quote','The unsigned offer shows $14, support rising from 2/5 to 3/5 and the risk of waking the Sleeper.'),
  ['1|Press *Select*. Go to *Trade*. In *The counting room*, choose *Balance sheet*. Press *Right* until you reach *Industry*. Read *Tremors*.',
   '2|At a shift bell, the Sleeper wakes if you meet all three thresholds. Check for *95 or more Tremors*, *at least four new leases* beyond Nine Bells and *at least two live votes*. Mines, wards, Iron Depot and Dove Relay can count.',
   '3|Press *Select*. Go to *Deed*. Choose *City Council*. Choose *Compare ward support*. In the *One more vote* lesson, choose *Manage support* under *Glassworks*. Press *A* on *Canvass +1* to review the offer.',
   '4|Read *Sleeper may wake at the bell*. Press *B* to cancel and keep your money and time. To continue this lesson, leave the offer open and turn the page.'],
  ('Check your route before you sign','Taking office also wakes the Sleeper. If the countdown has started, read the current Crisis count. Check your supplies and travel time under Deed, The three paths.','paths'))
 pair('canvass','Win the Glassworks vote',
  'The canvass takes one full shift. On this save the Sleeper wakes before you stand for election.',
  ('poll/ward-count-after','Glassworks now has 3/5 support. Each of the first three wards says Vote held.'),
  ('poll/council-three-votes','Live votes 3 Need 3 confirms your majority. Crisis shows 28 shifts left.'),
  ['1|If you cancelled, press *A* on *Canvass +1* to reopen the offer. On the offer, press *A* on *Sign*. Look for *Awake. 28 shifts left*. Press *Down* to highlight *Return*, then press *A*.',
   '2|Press *Select*. Go to *Deed*. Choose *City Council*. Choose *Compare ward support*. Check that Glassworks says *Vote held*.',
   '3|Press *B* to return to the Council. Check *Live votes* and *House cash*. The House started with $125. It spent $14 and received $9 during the shift. You have *$120*.',
   '4|Leave the Council open. The countdown has started. Reading this menu does not use a shift.'],
  ('If a vote disappears','If the ward closed, use Review repair bill on page {lost-votes}. Check Guard on page {ward-votes} before another canvass. On your own save, plan your route on page {paths} before spending time.','lost-votes'))
 side('provost','Take office as Lord Provost',
  'In the One more vote lesson, return to the Election tab in City Council. For your campaign, use the example on page {own-provost}.',
  ('poll/election-quote','The Council uses the last filed condition of each pit. This House has two leases. Neither report shows a working pit.'),
  ('poll/council-after-election','After signing, the Council offers Ascend Mount Orra. The crisis clock still shows 28 shifts.'),
  ['1|Check *Time to sign* on the Election tab. Signing uses one quarter. If you already used three quarters, it ends the shift. The deadline keeps running.',
   '2|Press *A* on *Stand for Lord Provost*. The last reports show no working pits. Here the bond charges *$18* for each pit short of two. We owe *$36*.',
   '3|Read the current crisis count before you sign. Taking office keeps that countdown running. Press *A* on *Sign*. Here the receipt shows *Lord Provost* and *28 shifts left*. We keep the Seal and have *$84*.',
   '4|Choose *Read the three paths*. Leave it open. Continue on page {paths}.'],
  ('Check your title later','Choose Return on the election receipt. Press Select. Go to Deed. Choose City Council. Look for You are Lord Provost. For a different election, try page {audience}.','audience'),next=('paths','Compare the three paths'))
 pair('audience','Try an alliance instead',
  'Optional computer replay. First compare the paths on page {paths}. Reset and Close discard this copy. Save in the game and export it first if you want to keep it.',
  ('poll/review-audience','Eberl asks for one Glass. The offer shows Last Glass for Warden. Eberl will go from 55 to 67 and Falk from 62 to 58.'),
  ('poll/eberl-after-audience','Eberl is now Allied. Family adds 2 Guard, taking it from 4 to 6. The canvass fee drops to $11. Support stays at 2/5.'),
  ['1|To try the other route, reset *One more vote*. Resume the House. Follow page {standing} to *Review audience*. Press *A* on *Sign*. On the receipt, press *A* on *Read their new terms*. Check for *Allied*.',
   '2|Press *B* twice. Choose *City Council*. Choose *Compare ward support*. Under Glassworks, choose *Manage support*. Press *A* on *Spend 1 leverage* to review the favour you earned at the audience.',
   '3|Check that support will rise from 2 to 4. Press *A* on *Sign*. Press *B* twice to reach the Council. Choose *Stand for Lord Provost*. Check the $36 bond. Press *A* on *Sign*.',
   '4|Choose *Read the three paths*. This time you have $89 and a vote from Glassworks. On the Warden tab, check *Glass Need 1 Held 0*.'],
  ('Compare the routes at departure','The audience gets you into office earlier with $5 more cash. Once you buy Glass for Warden, you leave with $7 less and one fewer crisis shift than after canvassing.','replace-glass'))
 pair('replace-glass','Replace the Glass you gave Eberl',
  'Continue in the same lesson. If Warden shows Glass Need 1 Held 0, replace the pane. Check page {paths} for what each path needs.',
  ('training/options/buy-one-glass-quote','The pane costs $21. Cash falls from $89 to $68 at signing. The purchase ends Shift 49.'),
  ('training/options/glass-coil-seal-held','Check the three Held counts on Warden. A 1 on each line means you have all three goods.'),
  ['1|From the *Warden* supplies, press *B*. On the election receipt, press *Down*. Choose *Return*. Check for *F7 Exchange*. Press *A* to enter.',
   '2|Choose *Glass*, then *First to buy*. Check *Quantity 1* and $21 under *House pays*. Press *A* to buy. Check *BOUGHT Glass* on the receipt.',
   '3|Press *B*. Press *Select*. Go to *Deed*. Choose *The three paths*. Check *Glass Need 1 Held 1*. Our House received $9 at the bell. It now has *$77* and *27 shifts left*.',
   '4|Check your supplies on page {paths} and the deadline on page {road-time}. On page {summit-trip}, the trip takes one shift. Here you arrive with 26 shifts.'],
  ('To make the pane instead','On Deed, choose City Council. Choose Compare ward support. Under Glassworks, choose Manage support. Choose Refine. Choose Make one. Check for one Cinder and one Salt. Press A on Sign. Follow step 3.','paths'),next=('summit-trip','Continue to Mount Orra'))
 ch('mountain','Mount Orra','Compare the three paths.','Before the last trip')
 story('mountain','Plan the climb',
  'You can inspect all three paths without choosing an ending. Stop here if you want to discover the mountain on your own.',
  '@peak',
  ['One of three Old Gods sleeps under Mount Orra. Witnesses can help you identify it before it wakes.',
   'Pack the goods your workshops made. Each reported ward vote gives you one extra point of resolve to survive the trials.',
   'For the controls at the summit, see page {summit-trip}. The worked example shows one solution.'],
  [('paths','Compare the three paths'),('gods','Recognise the three Old Gods'),('buttons','Return to the controls')])
 pair('paths','Choose what to take',
  'On the election receipt, choose Read the three paths. To check before the election, press Select. Go to Deed. Choose The three paths.',
  ('poll/paths-provisions','Warden needs Glass, Coil and a Seal. Compare Need with Held. The order of the first two goods depends on the Sleeper.'),
  ('poll/usurper-provisions','Usurper needs an oath at Ash Chapel. Pack one Tonic for the oath and one for the first trial.'),
  ['1|Use *Left* and *Right* to compare paths. On *Warden*, keep one of each good for *Seal the mountain*. You still hold the Seal you showed at the election.',
   '2|For *Usurper*, pack two Tonic for the oath and trial 1. Pack one Cinder for the Bell, Salt for the Stag or Ichor for the Queen. Keep a Seal for trial 3.',
   '3|On *Ascendant*, you *Open the gate* to take power yourself. Check *Need* and *Held* after the Sleeper wakes. If both trials need Ichor, take two.',
   '4|Look for *! Orders may use stock en route*. Check any good marked *!* before travel. On *Warden*, press *Down* to reach *Road to Mount Orra*.'],
  ('Check orders before you leave','At a workshop, open Refine. Switch tabs for Stop standing order. For Tonic or Coil, press Select. Open Works, Rail and roads, Charter register. Check Baths for Tonic or Glass for Coil. Open the station. Choose Suspend this order.'))
 pair('other-paths','Prepare for a different ending',
  'Save after the election and before any oath. To keep an older save, skip this or export it first on page {portable}. If you swear an oath, choosing Warden or Ascendant breaks it.',
  ('training/options/usurper-with-oath','Usurper after the oath. Tonic Need 1 Held 1 means we can pay for the first trial. The Bell Below wants Cinder.'),
  ('training/options/ascendant-stock','Ascendant after the Moth Queen wakes. Two trials need Ichor. Need 2 Held 32 means we have enough for both.'),
  ['!Usurper|1|Open *The three paths*. Choose *Usurper*. Check for two Tonic. We bought a second at the Exchange for $25. If the shelf is empty, make one at Physic Row.',
   '2|Check travel time on the next page. On *Road to Mount Orra*, choose *Ash Chapel*. Check the trip. Choose *Set out*. At the Chapel, choose *Oath 1 Tonic*. We chose *The Bell Below*. Read the offer. To agree, choose *Sign*.',
   '3|On *Usurper*, check for *Oath sworn*. Match *Held* to *Need* for your ally’s good on page {paths}. Keep one Tonic and a Seal. Open *Road to Mount Orra* on this tab.',
   '!Ascendant|On *Ascendant*, read *Need* for both opening trials after the Sleeper wakes. Skip the oath to avoid betraying an ally. Keep the Seal for the third. Check the road on this tab.'],
  ('At the summit','For Usurper, choose Crown a rival. For Ascendant, choose Open the gate. For the full steps and outcomes, see pages 260 and 261 in the separate Playthrough Atlas PDF.'))
 pair('road-time','Count the shifts you need',
  'The third trial uses no time, but you must reach it with at least one shift left. Allow time for travel and signatures.',
  ('poll/read-the-road','After the election, the Warden route needs one shift on the road and two for the first two trials.'),
  ('poll/usurper-road','The Usurper travels to Ash Chapel first. One shift to the Chapel plus two to the mountain makes three for travel alone.'),
  ['1|Read *Crisis shifts left*. We have 28 here. When *Used* is 3/4, a signature that takes one quarter ends the shift. That bell uses one shift of crisis time.',
   '2|Read *Bells before last trial*. You need at least one more shift than this number. For three bells, keep four shifts. Allow more for extra stops.',
   '3|Press *Right* for *Usurper*. Scroll to *Road to Mount Orra* again. Here *Used 1/4* and the oath give *Signing bells 0*. Five bells means you need six shifts left.',
   '4|Press *Left* for Warden. Press *Down* until *Resolve and relics* appears. Pressing *A* on a destination opens a travel offer.'],
  ('If time is short','Ash Chapel offers more time when 28 shifts or fewer remain. Here one extra Tonic buys five shifts. Keep your oath and trial Tonic. Subtract travel and any bell when you sign.'))
 side('resolve','Keep at least one resolve',
  'Resolve measures how much harm you can take in the trials. If it reaches zero, you lose. You can check the risk before you travel.',
  ('poll/read-resolve','Your House starts with 4. Three filed votes add 3. Binding I adds 1. The total is 8 resolve.'),
  ('poll/next-objective','Once you have the supplies, open Deed. Choose Next objective. Find Mount Orra opens the route.'),
  ['1|Read *Starting resolve now*. Start at 4. Add one per filed vote and one per Binding rank. A living City Regent adds one.',
   '2|Read *Warding rank*. Rank I cuts resolve loss in trial 1. Rank II covers trials 1 and 2. Rank III covers all three. Find Warding on the *State* tab in the Patent Book.',
   '3|A rite is a set of three trials. Read *Rite relic adds to resolve*. If you see a plus, the rite uses that bonus when you start. The planner then marks it *spent*.',
   '4|At a trial, read *Lose* on the selected answer. With 4 resolve, *Lose 3* leaves 1. *Lose 4* leaves zero and you lose. The bottom line shows what pressing *A* will do.'],
  ('If the requested good is missing','Use 1 leverage spends a favour. Defy costs no item and increases the loss. Compare the numbers first. Withdraw takes a shift. You lose what you already spent.'),reverse=True)
 pair('summit-trip','Travel to Mount Orra',
  'Check your goods for all three trials. At the summit, decide which save to keep. Then choose the path you want to try.',
  ('finish/03-travel-quote','One more vote, after the canvass. Our trip leaves Saint Orra at Shift 50 with 28 shifts left. Arrive 51 gives the date at the summit.'),
  ('finish/05-save-before-rite','In One more vote, Saved 49 is the checkpoint before the election. Shift 51 is the current date at the summit.'),
  ['1|In *The three paths*, choose your tab. Check *Need* and *Held*. For *Warden*, take Glass, Coil and Seal. Replace any Glass you used for an audience.',
   '2|Scroll to *Road to Mount Orra*. If you are on *Resolve and relics*, press *Up*. Choose *Mount Orra*. Check the journey and remaining time. Press *A* on *Set out*. If *At the summit* opens, press *A* to close it. Here you arrive with *27 shifts left*.',
   '3|To try another election or oath later, keep your earlier save. Do not save here. Skip step 4. Choose a path below.',
   '4|To replay only the trials, replace your earlier save. To keep a browser backup, export first on page {portable}. Press *Start*. Choose *Save to cartridge*. Confirm *Replace saved House* if asked. After *SIGNED AND SEALED*, press *B* twice to return to the summit menu.'],
  ('Choose your path at the summit','Warden chooses Seal the mountain. Usurper chooses Crown a rival. Ascendant chooses Open the gate. Page {read-a-trial} shows the Warden solution. To skip it, turn to page {gods}.','gods'))
 leaf('read-a-trial','Read the first Warden trial',
  'Warden only. If trial 1 is open, stay there. Otherwise, choose Seal the mountain. Press A to close Keep your resolve if it opens.',kind='read-trial',
  tip=('If your supplies differ','Check Held. Withdraw uses one shift. Spent goods and favours stay spent. The Playthrough Atlas covers trials and endings on pages 248 to 264.','resolve'))
 leaf('finish-warden','Complete the Warden trials',
  'This solution fits our campaign and One more vote after the canvass. Your game can ask for different goods.',kind='finish-warden',
  tip=('Keep a lesson checkpoint','Reset and Close discard this copy. Use the book button to export your saved summit for another trial. Export the pre-election save before replacing it to replay the vote.','portable'))
 leaf('gods','Recognise the three Old Gods',
  'Only one sleeps under the mountain. Read these Casebook stories for clues. Knowing the Sleeper helps you pack for the trials.',kind='three-gods',
  tip=('Where to look','Press Select. Go to Deed. Open Casebook & relics. Use Left and Right for Bell, Stag or Moth. Each tab contains investigations about that power.','coats'))
 pair('signs','Find Vesna Baths',
  'Optional trip after your first save on page {save}. Dr Vesna treats miners. Her report can identify the Sleeper. Check coal for the trip out and back.',
  ('training/vesna/public-map-selected','G08 is at the top left. Open ground describes the terrain. Read the destination on the line below it. Look for Vesna Baths.'),
  ('training/vesna/public-site','Press A on File to read the public offer. Buy her eye wash opens the private offer. You can examine both for free.'),
  ['1|Start at Nine Bells on Shift 2 or load *A spare hand* on page {practice}. If you already visited the Baths, turn the page.',
   '2|At Nine Bells, choose *Regional map*. If Quill appears, press *A*. On deed 51A7, move *Up* once from H08. Check for *Vesna Baths*. Press *A*. Close Quill’s travel note with *A*.',
   '3|Check that the trip takes one shift. Choose *Set out*. We arrive on Shift 3 with *$27* and *two Ichor*.',
   '4|Press *A* to review one offer. Press *B* to cancel. Read the other offer with *A*. Compare the results on the next page. A fresh press of *A* on *Sign* commits the choice.'],
  ('If your deed is different','Search the regional map for Vesna Baths. Read the name under the pointer. For witnesses, see page 154 in the Playthrough Atlas. The cases start on page 194.','road'))
 pair('vesna','Read the clue and the payment',
  'The line “Each eyelid bears a wing” appears on both receipts here. It points to the Moth Queen. The words change with the Sleeper.',
  ('training/vesna/public-receipt','File pays $9 and gives two Ichor and one note. With one more Ichor from your mine, your stock reaches five.'),
  ('training/vesna/private-receipt','Buy her eye wash. Tonic held 1 confirms the purchase. The $5 cost offsets the $5 delivery from home.'),
  ['!Public filing|Press *A* on *File* to review. Press *A* again on *Sign*. One shift passes. You get $9, two Ichor and one note. The mine sends $5 and one Ichor. You now have *$41* and *five Ichor*.',
   '!Private deal|To try this in the lesson, save and export first if you want to keep the filing. Reset and return to the Baths. Press *A* on *Buy her eye wash*, then *A* on *Sign*. In one shift you pay $5 for a Tonic. The mine sends $5 and one Ichor. You have *$27* and *three Ichor*.',
   '!Choose where to go|Choose *Follow Bellows* or *Follow Orchard* for the next witness. Three public reports earn one leverage. The private deal rules out that reward.'],
  ('Back to Nine Bells','Choose Continue, then Regional map. On 51A7, tap Down once. Check for Nine Bells at H08. Press A and choose Set out. You arrive on Shift 5 with four sacks. Choose your drill on page {new-shift}.','new-shift'))

def warden_table(b,p):
 from almanac import gridtable
 t=mast(b,p)
 top=bodyfit(b,['1|If trial 1 is open, continue there. From the summit menu, choose *Seal the mountain*. If *Keep your resolve* opens, press *A* to close it. At each trial, check *Held*, *Lose* and the bottom line. Press *A* on the offering to commit.'],L,t,U,t+112,16,14.6,method='top')
 after=gridtable(b,top+18,[
 ('1','Give 1 Glass','8 to 8','27 to 26'),
 ('2','Give 1 Coil','8 to 7','26 to 25'),
 ('3','Give 1 Seal','7 to 5','25 to 25')],
 [83,196,133,148],['Trial','Answer','Resolve','Shifts left'],39,15.5)
 limit=tipline(b,p)
 bodyfit(b,['2|The first two answers each use one shift. The third uses no time. If time or resolve reaches zero, the loss screen says *THE EMPTY CHAIR*.',
  '3|Look for *THE WARDEN*. Choose *Read the last ledger*. Check *Resolve 5*. We finished at Shift 35 after the bakehouse verdict and Shift 34 after wages in coin. *One more vote* finished at Shift 53. Press *B* to return.',
  '!To try again|Choose *Another undertaking*. Choose *Return to saved shift*. Check the date. *Restore the House* discards unsaved play. Shift 49 is the start of *One more vote*. Its Shift 51 summit save restores all three goods and 27 shifts left.'],L,after+21,U,limit,16.2)
 foot(b)
types['finish-warden']=warden_table


def read_trial(b,p):
 from almanac import gridtable
 t=mast(b,p)+5
 left=L+4; w=280; scale=w/160
 end=b.frame('training/finale/07-trial-1',left,t,w)
 # Mark the three LCD fields in native pixel coordinates.
 for x1,x2,yt,c in [(46,94,87,MINT),(98,134,87,GOLD),(113,148,103,'ffafb0')]:
  b.rect(left+x1*scale,t+yt*scale,(x2-x1)*scale,9.35*scale,None,c,1.05)
 xx=left+w+24
 for j,(col,title,label) in enumerate([
  (MINT,'Resolve 8','You have 8 points. If you lose all 8, your House fails the trial.'),
  (GOLD,'27 left','You have 27 shifts left. The first two answers each use one shift.'),
  ('ffafb0','Lose 0','Giving Glass here costs no resolve. Read the loss on each answer before you commit.')]):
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
 bodyfit(b,['Use *Up* or *Down* to highlight an answer. Read the bottom line. If it says *Deadline expires* or *Resolve 0, you fall*, pressing *A* ends the campaign. Leave trial 1 open and turn the page to work through the answers.'],L,y+14,U,limit,15.6)
 foot(b)
types['read-trial']=read_trial
