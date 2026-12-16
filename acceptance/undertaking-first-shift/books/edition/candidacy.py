"""Follow the original House from the bakehouse verdict to its first election."""
from first_shift import *
FOLDERS['city']='office'

def prepare():
 pair('election-list','Check the election rules',
  'The Lord Provost leads Saint Orra. Only the Lord Provost can start the trials at Mount Orra. Check the rules before you travel.',
  ('city/03-05-council-first-vote','Our first vote. We have two mine leases, including Nine Bells. Surety by post is the bond based on the latest mine reports.'),
  ('city/05-12-industry-tremors','Read Tremors on the Industry tab. Here the reading is 70. Check it before you spend a shift or sign another lease.'),
  ['1|Press *Select* in the books. Go to *Trade*. Choose *Balance sheet* under *The counting room*. Press *Right* until you reach *Industry*. Read *Tremors*.',
   '2|At each bell, check three limits. These are *95 Tremors*, *four new leases* after Nine Bells and *two live votes*. Count wards too. If all three reach their limits, the Old God under Mount Orra wakes.',
   '3|In Saint Orra, press *Select*. Go to *Deed*. Choose *City Council*. You need two mine leases, three ward votes, one crafted *Seal* and cash for the bond.',
   '4|At Nine Bells after the widow’s case, start on the next page. For an existing city campaign, go to page {first-ward}.'],
  ('When the countdown starts','Each lease normally adds five Tremors. If you are near the limits, check your supplies before you sign. Taking office wakes the Sleeper even below those limits. Once it wakes, you have 28 shifts to finish.','tremors'))
 side('resume-works','Prepare both mines for your trip',
  'Use the House from page {note-date}. Keep your own verdict. This example continues after Guarantee the bakehouse. Optional lessons use different saves.',
  ('city/02-01-cold-resume-home','Nine Bells at Shift 16. We have $100, two mine leases and 28 Ichor. The workers at Red Abbey supply Cinder.'),
  ('city/02-red-abbey-bid-after','Up to $3 per sack applies to Red Abbey. Its bunker holds eight sacks. Check the name on your receipt.'),
  ['1|At *Nine Bells*, check your coal order on page {bid}. A standing bid helps the mine keep working while you are in town.',
   '2|Set a bid for *Red Abbey* too. Press *Select*. Go to *Works*. Under *Mines and wards*, choose *Titles & signed reports*. Choose *Red Abbey*.',
   '3|Press *Right* for *Steward*. Choose *Read work order*. Choose *Survey and instruct*. Choose *Coal bunker*.',
   '4|Check for *Red Abbey*. Press *Right* for *Standing bid*. Choose *Up to $3 per sack*. If the offer names Nine Bells, cancel with *B*. For Red Abbey, choose *Sign*.'],
  ('If both bids are already active','Leave the orders in place. At $3 per sack the clerk needs $36 to buy four sacks for each mine and keep $12. Each pit must be able to work.','bid'),reverse=True)
 pair('capital','Raise cash for the first ward',
  'Work two shifts at Nine Bells. Sell some Ichor in Saint Orra. This gives you enough cash to start leasing city wards.',
  ('city/02-02-gang-2','Our first job raised House cash from $100 to $131. The second added $19. Both amounts include money from the mines.'),
  ('city/02-05-ichor-unsigned','First $7 applies to the first unit. Last $1 applies to the last. Check House earns for the whole sale. Here 21 Ichor bring $53.'),
  ['1|Press *Select*. Go to *Works*. Choose *Run the works*. Choose *Work a gang* twice. We have *$150* and *32 Ichor* at Shift 18.',
   '2|Take the road to *Saint Orra* on page {road}. More money and Cinder arrive on the way. At *F7 Exchange*, check your cash. We have *$166*.',
   '3|Press *A* to enter. Choose *Ichor*. Choose *First to sell*. Keep at least two Ichor for Tonic. Check *Held* before you sell.',
   '4|From quantity 1, press *Up* twice to offer 21. Use *Left* or *Right* to adjust by one. Check *House earns*. Press *A* to sell or *B* to cancel. Our House has *$219*.'],
  ('If your stock or price is lower','You can sell fewer units now. Allow for the lease and two canvasses on the next page. If you need cash, use Work the quay in town. Check Tremors and fuel first.','election-list'))
 pair('first-ward','Win your first ward vote',
  'A ward is a city district. A lease puts you in charge. Residents give you one vote if the ward is open and support reaches 3 out of 5.',
  ('city/03-03-glassworks-canvass-one-order','Glassworks is Open. The lease gave us 1 support. Canvass +1 costs $12 and one shift. A spends both immediately.'),
  ('city/03-06-first-vote','After two canvasses, the Support tab shows 3/5 and Vote held. You need two more wards with that line.'),
  ['1|In Saint Orra, press *Select*. Go to *Deed*. Choose *City Council*. If Quill appears, press *A*. Choose *Compare ward support*.',
   '2|Under *Glassworks*, choose *View lease terms*. If *A foothold* opens, press *A*. Choose *Take the lease*. Here the price is $32. Check the cost and time. Choose *Sign*.',
   '3|Highlight *Canvass +1*. Stop. A canvass asks residents to vote for you. Read the price. Press *A* only when ready to pay and spend a shift. There is no confirmation.',
   '4|Check *Support*. Our first canvass raised it to 2. Repeat step 3 if you need another point. We paid $14. Repeat step 1. Check for *Vote held* at Glassworks.'],
  ('If you already lease the ward','Choose Manage support. Check the current points before you pay. If a fault blocks the vote, repair it on page {lost-votes}.','lost-votes'))
 pair('two-leases','Choose two more wards',
  'We lease Physic Row and Engine Hall. Each can give us a vote. We can also use their workshops to make Tonic and Coil.',
  ('city/04-01-lease-physic-lease-quote','Physic Row costs $37. The House starts Shift 22 with $199. Signing uses one quarter.'),
  ('city/04-02-lease-engine-lease-quote','Engine Hall costs $39. Together the leases cost $76. That leaves $123 before we buy the patents.'),
  ['1|Check *Tremors* on page {election-list}. Red Abbey plus three wards make four new leases. If the countdown has started, check *Crisis time left* in the Council.',
   '2|Open *City Council*. Choose *Compare ward support*. Under *Physic Row*, choose *View lease terms*. Choose *Take the lease*. Check the fee. Choose *Sign*.',
   '3|Repeat step 2 for *Engine Hall*. Each new lease starts at one support point. Leave the canvasses until you have the goods for the mountain.',
   '4|Check *House cash*. We need $55 for patents and $54 for Salt at today’s prices. You can buy them in stages.'],
  ('Why make the goods first?','Each purchase and batch takes time. A rival can take away support when a shift ends. Get your supplies ready before you buy the last votes.','seal-tech'))

def supplies():
 pair('seal-tech','Unlock Coil and Seal',
  'To make a Seal, you need two patents. They cost $55 and take two quarters in this example. Skip any rank you already hold.',
  ('city/04-03-metallurgy-quote','Metallurgy I costs $20. It unlocks Coil at Engine Hall.'),
  ('city/04-04-binding-quote','Binding I costs $35. It unlocks Seal at Seal Court. Signing here will end the shift.'),
  ['1|Press *Select*. Go to *Deed*. Choose *City Council*. Press *Right* for *Offices*. Choose *Go to College*.',
   '2|Choose *Coil*. On the *Metallurgy* card, choose *Review purchase*. Check for *Next I*. Read the cost. Choose *Sign*. Press *B*. Check for *Held I*.',
   '3|Return to *City Council*. Open *Offices*. Choose *Go to College*. Choose *Seal*. On the *Binding* card, choose *Review purchase*. Check the fee. Choose *Sign*.',
   '4|Check *House cash*. Here a payment from the mines brought our balance to *$83*. Red Abbey has supplied eight Cinder in all.'],
  ('If you use the Patent Book instead','Open Patents & research on the Trade tab. Find Metallurgy and Binding under Ind for Industry. The ranks belong to your whole House.','study'))
 pair('seal','Buy the missing ingredients',
  'You need one Seal for the election. For Warden, keep one Glass and one Coil too. We also make an extra Tonic for Ash Chapel.',
  ('city/04-05-exchange-before-salt','Held shows eight Cinder, no Salt and fifteen Ichor. We need Salt. The price on the list buys the first unit only.'),
  ('city/04-06-salt-unsigned','Here five Salt cost $54 in total. Read Cash to see that the House will have $29 left.'),
  ['1|In Saint Orra, press *Select*. Go to *Trade*. Choose *Trade at the Exchange*. To make the Warden supplies, allow *five Cinder*, *four Salt* and *one Ichor*. With the spare Tonic, allow *five Cinder*, *five Salt* and *two Ichor*.',
   '2|If you need Salt, choose *Salt*. Choose *First to buy*. For five units, start at 1. Press *Right* four times. Check the quantity and the total under *House pays*.',
   '3|Leave enough cash for coal and the workshop fees. Press *A* to buy or *B* to cancel. Repeat for any missing ingredient. Mine reports can also bring Cinder and Ichor.',
   '4|For Warden, use the table on the next page. For the election alone, use the smaller list below.'],
  ('For just the Seal','Use two Cinder, two Salt and one Ichor. Make one each of Glass, Tonic, Coil and Seal. Allow two shifts for four batches plus two quarters for both patents. A family stamp on a freight order cannot replace a Seal.','glass-recipes'))
 leaf('batch-list','Make the supplies in order',
  'The table includes the spare Tonic. The eight batches take four shifts. Without the spare, make one Tonic and allow three and a half shifts.',kind='campaign-table',
  tip=('Check your stock','Press Select. Go to Deed. Choose The three paths. On Warden, compare Need and Held. Check Tonic in your Warehouse. Expect 1 with the spare or 0 without it. Our eight batches left $106 on Shift 27.','paths'))

def batches(b,p):
 from almanac import gridtable
 t=mast(b,p)
 t=gridtable(b,t,[
  ('Glassworks','3 Glass','3 Cinder and 3 Salt','1 Glass'),
  ('Physic Row','2 Tonic','2 Salt and 2 Ichor','1 Tonic'),
  ('Engine Hall','2 Coil','2 Glass and 2 Cinder','1 Coil'),
  ('Seal Court','1 Seal','1 Coil and 1 Tonic','1 Seal')],
  [129,105,186,140],['Ward','Make','Use in total','Stock at end'],39,14.1)
 t+=21
 left=figure(b,('training/office/04-07-glass-1-recipe','Make one opens the offer for one batch. We have a lease here.'),L,t+3,216)
 bodyfit(b,[
  '1|Open *City Council*. Choose *Compare ward support*. Find the ward in the first row of the table.',
  '2|Choose *Manage support* at a leased ward. For Seal Court, choose *View lease terms*. You can use the workshop as a guest.',
  '3|Choose *Refine* with the product name. Choose *Make one*. Check the ingredients, fee and time. Choose *Sign*.'], L+239,t,U-239,left,15.6)
 end=tipline(b,p)
 bodyfit(b,['4|Check *Made 1* and *Held*. Make the quantity in each row. If you skipped the spare, stop after one Tonic at Physic Row. Keep the goods for later recipes.',
   'Our first three workshops charge no fee. At Seal Court, we pay the $4 guest fee.'],L,left+13,U,end,15.55)
 foot(b)
types['campaign-table']=batches

def majority():
 pair('own-election','Win the two remaining votes',
  'Each open ward with three support points gives one vote. We have Glassworks. Ask Physic Row and Engine Hall for support.',
  ('city/05-01-physic-canvass-one-order','Physic Row has 1 support point. The first canvass costs $12. There is no second confirmation.'),
  ('city/05-06-support','We expected three votes. Only Physic Row says Vote held. Glassworks has 2 points. Engine Hall has 3, but a raid closed it.'),
  ['1|Check *Tremors* on page {election-list}. If the Sleeper is awake, check the road on page {road-time}. Save before spending a shift if you want to retry.',
   '2|Open *City Council*. Choose *Compare ward support*. Under *Physic Row*, choose *Manage support*. Check that the ward is *Open*. Highlight *Canvass +1*. Stop.',
   '3|Check the price. Press *A* to pay and advance one shift immediately. Check *Support*. If it is below 3, canvass again. Repeat for *Engine Hall*.',
   '4|Return to *Compare ward support*. Count the wards with *Vote held*. If you have three, go to page {own-provost}. Otherwise turn the page.'],
  ('If you have a favour','Spend 1 leverage normally adds two points in one quarter. Read the offer before you sign. A rival can remove support at a shift bell. Check all three wards after each bell.','ward-votes'))
 pair('lost-votes','Recover a missing vote',
  'Check the Support tab first. A closed ward needs a repair. An open ward with fewer than three points needs more support.',
  ('city/05-08-engine-repair-quote','Our Engine Hall repair costs $9 and one quarter. It restores the vote because the ward already has 3 points.'),
  ('city/05-11-three-votes','The three lines that say Vote held confirm a majority. If you see all three, stop spending money on votes.'),
  ['1|In *City Council*, choose *Compare ward support*. Under a ward with *Raid* or another fault, choose *Manage support*. Choose *Service & patrols*.',
   '2|Choose *Review repair bill*. Read *Restore service*. Check the fee and time. Choose *Sign*. Return to *Compare ward support*. Look for *Vote held*.',
   '3|For an open ward at 2/5, choose *Manage support*. Read the price of *Canvass +1*. Press *A* only if you want to pay for another shift. Recheck the votes.',
   '4|Our repair reopened Engine Hall. A $14 canvass restored the Glassworks vote. The Council counted three votes at Shift 32.'],
  ('If your votes differ','Our payment in coin took the Pit Union to Allied. That added one Guard point. In that game Glassworks kept its vote. We needed only the repair. Check before you spend.','verdict'))
 leaf('union-vote','Did the widow’s case change the vote?',
  'We started with Pit Union standing 58. We tried both verdicts, took the same jobs and leased the same wards. Check Glassworks on Shift 31.',kind='union-vote',
  tip=('How to check your own alliance','Press Select. Go to Deed. Choose Reputation & patrons. Open Institutions. Choose Pit Union. Look for Vote guard bonus. In the Council, check Guard under Compare ward support.','verdict'))
 pair('own-provost','Stand for election',
  'Check your supplies on page {paths} and travel time on page {road-time}. Signing wakes the Sleeper. Saving here replaces your previous save.',
  ('city/05-10-council-confirmed','Check Mine leases 2, Live votes 3 and Seal held 1. Surety by post shows the bond. Here we have $133 to pay $18.'),
  ('city/06-01-election-quote','The last report shows only one working mine. Our House must pay $18 for the other mine. The figure can change with a new report.'),
  ['1|Press *Select*. Go to *Deed*. Choose *City Council*. On *Election*, check *House cash*. At 3/4, signing ends the shift. To save before the election, export any older browser save first on page {portable}. Press *Start*. Choose *Save to cartridge*. Wait for the seal. Press *B* twice.',
   '2|Choose *Stand for Lord Provost*. Read the bond. If time permits, a repair and a new report can reduce the fee.',
   '3|To accept the offer, choose *Sign*. Look for *Lord Provost*. We kept our Seal. We have $115 and 28 shifts left.',
   '4|Choose *Read the three paths*. Stay in this save. Go to page {paths}. The next few pages are a separate practice game.'],
  ('Choose where to save','To try other endings on a cartridge, keep the save from before the election. Skip the summit save on page {summit-trip}. Compare the three paths on page {paths}.','paths'),next=('paths','Continue to Mount Orra'))


def widow_vote(b,p):
 t=mast(b,p)
 for j,(title,guard,ward,copy) in enumerate([
  ('Demand wages in coin','08-coin-union-guard','13-coin-shift-31-register',
   'Guard was 4 at Glassworks. The ward kept its vote. After the $9 repair at Engine Hall, we could stand for office at Shift 31.'),
  ('Guarantee the bakehouse','09-bakehouse-union-guard','14-bakehouse-shift-31-register',
   'Guard was 3. Glassworks lost a point. After the repair, we paid $14 to canvass again. We stood for office at Shift 32.')]):
  x=L+j*292
  b.line(x,t,x+268,t,FAINT,.5)
  b.text(title,x,t+23,'Ser',17.6,b.acc,maxw=268,fit=True)
  y=b.frame('training/verdicts/'+guard,x+33,t+40,202,3.5)
  b.para(('Allied gives every ward one extra Guard point.' if j==0 else 'Open gives no extra Guard points.'),x,y+10,268,'Sans',11.4,14.0,MUTED,'c')
  y=b.frame('training/verdicts/'+ward,x+33,y+46,202,3.5)
  z=b.para(copy,x,y+15,268,'Text',14.45,17.7,TYPE)
  if z>710:b.fail('vote',z)
 tip=tipline(b,p)
 if z>tip:b.fail('vote space',z,tip)
 foot(b)
types['union-vote']=widow_vote
