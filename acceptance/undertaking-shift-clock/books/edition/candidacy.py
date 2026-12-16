"""Follow the original House from the bakehouse verdict to its first election."""
from first_shift import *
FOLDERS['city']='office'

def prepare():
 pair('election-list','Check the election rules',
  'The Lord Provost leads Saint Orra. Only the Lord Provost can start the trials at Mount Orra. Check the rules before you travel.',
  ('city/03-05-council-first-vote','At Shift 22, we hold one vote and two mine leases. Surety by post is the election bond.'),
  ('city/05-12-industry-tremors','At Shift 32, Tremors read 70. The number rises at shift bells and when you take new leases.'),
  ['1|Press *Select* in the books. Go to *Trade*. Choose *Balance sheet* under *The counting room*. Press *Right* until you reach *Industry*. Read *Tremors*.',
   '2|At a bell, all three together wake the Sleeper. You need *95 or more Tremors*, *four new leases* and *two live votes* or more. Count mines beyond Nine Bells, wards, Iron Depot and Dove Relay.',
   '3|In Saint Orra, press *Select*. Go to *Deed*. Choose *City Council*. To run, hold *two mine leases*, including Nine Bells, and *three live votes*. Hold *one crafted Seal* and enough cash for the bond.',
   '4|At Nine Bells after the widow’s case, start on the next page. For an existing city campaign, go to page {first-ward}.'],
  ('When the countdown starts','Taking office also wakes the Sleeper. Both triggers start a 28-shift countdown. If it is already awake, use the current Crisis count. See the bell wake it on page {tremors}.','tremors'))
 side('resume-works','Prepare both mines for your trip',
  'Use the House from page {note-date}. Keep your own verdict. This example continues after Guarantee the bakehouse. Optional lessons use different saves.',
  ('city/02-01-cold-resume-home','Nine Bells at Shift 16. We have $100, two mine leases and 28 Ichor. The workers at Red Abbey supply Cinder.'),
  ('city/02-red-abbey-bid-after','Up to $3 per sack applies to Red Abbey. Its bunker holds eight sacks. Check the name on your receipt.'),
  ['1|At *Nine Bells*, check your coal order on page {bid}. A standing bid helps the mine keep working while you are in town.',
   '2|Set a bid for *Red Abbey* too. Press *Select*. Go to *Works*. Under *Mines and wards*, choose *Titles & signed reports*. Choose *Red Abbey*.',
   '3|Press *Right* for *Steward*. Choose *Read work order*. Choose *Survey and instruct*. Choose *Coal bunker*.',
   '4|Check for *Red Abbey*. Press *Right* for *Standing bid*. Choose *Up to $3 per sack*. If the offer names Nine Bells, cancel with *B*. For Red Abbey, highlight *Sign* and press *A*.'],
  ('If both bids are already active','Leave them in place. At $3 per sack, budget $12 for each four-sack delivery. Keep $12 in reserve. That makes $36. Check that both mines can work.','bid'),reverse=True)
 pair('capital','Raise cash for the first ward',
  'Work two shifts at Nine Bells. Sell some Ichor in Saint Orra. This gives you enough cash to start leasing city wards.',
  ('city/02-02-gang-2','Our first job raised House cash from $100 to $131. The second added $19. Both amounts include money from the mines.'),
  ('city/02-05-ichor-unsigned','First $7 applies to the first unit. Last $1 applies to the last. Check House earns for the whole sale. Here 21 Ichor bring $53.'),
  ['1|Press *Select*. Go to *Works*. Choose *Run the works*. Choose *Work a gang* twice. We have *$150* and *32 Ichor* at Shift 18.',
   '2|Take the road to *Saint Orra* on page {road}. More money and Cinder arrive on the way. At *F7 Exchange*, check your cash. We have *$166*.',
   '3|Press *A* to enter. Choose *Ichor*. Choose *First to sell*. Keep two Ichor for the Tonic batches on page {batch-list}. For Ascendant, check page {paths} before selling.',
   '4|From quantity 1, press *Up* twice to offer 21. Use *Left* or *Right* to adjust by one. Check *House earns*. Press *A* to sell or *B* to cancel. Our House has *$219*.'],
  ('Budget for Glassworks','We spent $58 on the lease and two canvasses. Keep cash for fuel and patents too. If you need more, check Tremors and fuel before using Work the quay.','election-list'))
 pair('first-ward','Win your first ward vote',
  'A ward is a city district. A lease puts you in charge. Residents give you one vote if the ward is open and support reaches 3 out of 5.',
  ('city/03-03-glassworks-canvass-one-quote','Read the offer before you sign. It costs $12 and one shift to raise support from 1/5 to 2/5.'),
  ('city/03-06-first-vote','After two canvasses, the Support tab shows 3/5 and Vote held. You need two more wards with that line.'),
  ['1|In Saint Orra, press *Select*. Go to *Deed*. Choose *City Council*. If Quill appears, press *A*. Choose *Compare ward support*.',
   '2|Under *Glassworks*, choose *View lease terms*. If *A foothold* opens, press *A*. Choose *Take the lease*. Here the price is $32. Check the cost and time. Choose *Sign*.',
   '3|A canvass asks residents to support you. Press *A* on *Canvass +1* to read the price and support gain. Press *B* to cancel, or choose *Sign* to pay and use one shift.',
   '4|Check *Support*. We reached 2/5. Repeat step 3 for the second canvass. We paid $14. Open *Compare ward support* again and check for *Vote held* under Glassworks.'],
  ('Check the ward after each bell','A rival can take away support or close a ward. If a fault blocks the vote, repair it on page {lost-votes}.','lost-votes'))
 pair('two-leases','Choose two more wards',
  'We lease Physic Row and Engine Hall. Each can give us a vote. We can also use their workshops to make Tonic and Coil.',
  ('city/04-01-lease-physic-lease-quote','Physic Row costs $37 and one quarter. The House starts Shift 22 with $199.'),
  ('city/04-02-lease-engine-lease-quote','Engine Hall costs $39. Together the leases cost $76. That leaves $123 before we buy the patents.'),
  ['1|Red Abbey and three wards make four new leases. Check *Tremors* on page {election-list}. Before a second vote, check supplies on page {paths} and travel time on page {road-time}.',
   '2|Open *City Council*. Choose *Compare ward support*. Under *Physic Row*, choose *View lease terms*. Choose *Take the lease*. Check the fee. Choose *Sign*.',
   '3|Check *Tremors* again. Repeat step 2 for *Engine Hall*. Each new lease starts at one support point. Wait to canvass until your supplies are ready.',
   '4|Check *House cash*. We need $55 for patents, $54 for Salt and a $4 guest fee. You can pay in stages.'],
  ('Pick a workshop','Leased workshops waive batch fees. You can pay a guest fee at Seal Court and still make your Seal. Any open ward with three support points can supply a vote.','seal-tech'))

def supplies():
 pair('seal-tech','Unlock Coil and Seal',
  'Metallurgy I unlocks Coil. Binding I unlocks Seal. Together they cost $55 and take two quarters here. Skip any rank you hold.',
  ('city/04-03-metallurgy-quote','Metallurgy I costs $20. It unlocks Coil at Engine Hall.'),
  ('city/04-04-binding-quote','Binding I costs $35. It unlocks Seal at Seal Court. Signing here will end the shift.'),
  ['1|Press *Select*. Go to *Deed*. Choose *City Council*. Press *Right* for *Offices*. Choose *Go to College*.',
   '2|Choose *Coil* in the College list to open *Metallurgy*. Choose *Review purchase*. Check *Next I* and the $20 fee. Press *A* on *Sign*. Press *B* and check for *Held I*.',
   '3|Return to *City Council*. Open *Offices*. Choose *Go to College*. Choose *Seal*. On *Binding*, choose *Review purchase*. Check the $35 fee. Press *A* on *Sign* to end the shift.',
   '4|The fee leaves $68 from $103. At the bell you receive $15, so the record shows *$83*. Red Abbey has supplied eight Cinder in all.'],
  ('If you use the Patent Book instead','Open Patents & research on the Trade tab. Find Metallurgy and Binding under Ind for Industry. The ranks belong to your whole House.','study'))
 pair('seal','Buy the missing ingredients',
  'Hold a crafted Seal to qualify for election. You keep it for trial 3. Warden also needs one Glass and one Coil.',
  ('city/04-05-exchange-before-salt','Held shows eight Cinder, no Salt and fifteen Ichor. We need Salt. The price on the list buys the first unit only.'),
  ('city/04-06-salt-unsigned','Five Salt cost $54 in total. The Cash line shows $29 left at signing.'),
  ['1|In Saint Orra, press *Select*. Go to *Trade*. Choose *Trade at the Exchange*. To make the Warden supplies, allow *five Cinder*, *four Salt* and *one Ichor*. With the spare Tonic, allow *five Cinder*, *five Salt* and *two Ichor*.',
   '2|If you need Salt, choose *Salt*. Choose *First to buy*. For five units, start at 1. Press *Right* four times. Check the quantity and the total under *House pays*.',
   '3|Leave enough cash for coal and the workshop fees. Press *A* to buy or *B* to cancel. Repeat for any missing ingredient. Mine reports can also bring Cinder and Ichor.',
   '4|For Warden, use the table on the next page. For the election alone, use the smaller list below. For Usurper, get two Tonic beyond the one used to make the Seal.'],
  ('For just the Seal','Use two Cinder, two Salt and one Ichor. Make one batch each of Glass, Tonic, Coil and Seal. Allow two shifts for batches and two quarters for patents. Guests pay $4 per batch.','glass-recipes'))
 leaf('batch-list','Make the supplies in order',
  'The table starts from zero finished goods. Eight batches take four shifts. Without the spare, make just one Tonic. Finish the Coil and Seal rows. Allow three and a half shifts.',kind='campaign-table',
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
 left=figure(b,('training/office/04-07-glass-1-receipt','Made 1 Glass shows the result. Make another batch opens the next offer.'),L,t+3,216)
 bodyfit(b,[
  '1|Open *City Council*. Choose *Compare ward support*. Work through the wards in table order.',
  '2|Choose *Manage support* at a leased ward. For Seal Court, choose *View lease terms*. You can use the workshop as a guest.',
  '3|Choose *Refine* with the product name. Press *A* on *Make one*. Check ingredients, fee and time. Press *A* on *Sign*.'], L+239,t,U-239,left,15.6)
 end=tipline(b,p)
 bodyfit(b,['4|Check *Made 1* and *Held*. For each extra batch, press *A* on *Make another batch*, check the offer and press *A* on *Sign*. We pay a $4 guest fee at Seal Court. Our leased wards charge no fee.'],L,left+13,U,end,15.55)
 foot(b)
types['campaign-table']=batches

def majority():
 pair('own-election','Win votes in two more wards',
  'Each open ward with three support points gives one vote. We have Glassworks. Ask Physic Row and Engine Hall for support.',
  ('city/05-01-physic-canvass-one-quote','Physic Row has 1 support point. This offer costs $12 and one shift. B cancels. A on Sign pays.'),
  ('city/05-06-support','We expected three votes. Only Physic Row says Vote held. Glassworks has 2 points. Engine Hall has 3, but a raid closed it.'),
  ['1|Check *Tremors* on page {election-list}. Before the second vote, check your goods on page {paths} and the road on page {road-time}. Save before spending a shift if you want to retry.',
   '2|Open *City Council*. Choose *Compare ward support*. Under *Physic Row*, choose *Manage support*. Check for *Open*. Press *A* on *Canvass +1* to review.',
   '3|Read the price. Press *B* to cancel, or choose *Sign* to pay and use one shift. Check *Support*. If it is below 3, review and sign another canvass. Repeat for *Engine Hall*.',
   '4|Return to *Compare ward support*. Count the wards with *Vote held*. If you have three, go to page {own-provost}. Otherwise turn the page.'],
  ('If you have a favour','Spend 1 leverage normally adds two points in one quarter. Read the offer before you sign. A rival can remove support at a shift bell. Check all three wards after each bell.','ward-votes'))
 pair('lost-votes','Recover a missing vote',
  'Open with at least 3/5 means Vote held. A closed ward needs a repair. An open ward below 3/5 needs support.',
  ('city/05-08-engine-repair-quote','Our Engine Hall repair costs $9 and one quarter. It restores the vote because the ward already has 3 points.'),
  ('city/05-11-three-votes','The three lines that say Vote held confirm a majority. If you see all three, stop spending money on votes.'),
  ['1|In *City Council*, choose *Compare ward support*. Under a ward with *Raid* or another fault, choose *Manage support*. Choose *Service & patrols*.',
   '2|Choose *Review repair bill*. Read *Restore service*. Check the fee and time. Choose *Sign*. Return to *Compare ward support*. Look for *Vote held*.',
   '3|For an open ward at 2/5, choose *Manage support*. Review *Canvass +1*, or use *Spend 1 leverage* if you have a favour. Sign and check *Compare ward support*.',
   '4|Our repair reopened Engine Hall. A $14 canvass restored the Glassworks vote. The Council counted three votes at Shift 32.'],
  ('If your votes differ','Demand wages in coin took the Pit Union to Allied. That added one Guard point. Glassworks kept its vote, so we paid only for the Engine Hall repair.','verdict'))
 leaf('union-vote','Did the widow’s case change the vote?',
  'Guard helps wards keep support at the bell. Both runs started at Pit Union standing 58. We took the same jobs and leases. Compare Glassworks on Shift 31.',kind='union-vote',
  tip=('How to check your own alliance','Press Select. Go to Deed. Choose Reputation & patrons. Open Institutions. Choose Pit Union. Look for Vote guard bonus. In the Council, check Guard under Compare ward support.','verdict'))
 pair('own-provost','Stand for election',
  'Check your supplies on page {paths} and travel time on page {road-time}. Read the election offer before you sign.',
  ('city/05-10-council-confirmed','Check Mine leases 2, Live votes 3 and Seal held 1. Surety by post shows the bond. Here we have $133 to pay $18.'),
  ('city/06-01-election-quote','Allow $18 for each working pit you lack, up to two. Our reports show one working pit, so we pay $18.'),
  ['1|Press *Select*. Go to *Deed*, then *City Council*. Saving this House replaces your last save. To save here, press *Start*. Choose *Save to cartridge*. After *SIGNED AND SEALED*, press *B* twice.',
   '2|Choose *Stand for Lord Provost*. Read the bond. If time permits, a repair and a new report can reduce it. If you used three quarters, signing ends the shift.',
   '3|Taking office wakes the Sleeper if asleep. If awake, the current countdown continues. Press *A* on *Sign* when ready. Look for *Lord Provost* and the shifts left. We had 28 shifts, our Seal and $115.',
   '4|Press *A* on *Read the three paths*. Continue your campaign on page {paths}. The next few pages use a separate practice save.'],
  ('Choose where to save','For a different election, keep this save. Skip the summit save on page {summit-trip}. To keep an older browser save, export it before step 1. See page {portable}.','summit-trip'),next=('paths','Continue to Mount Orra'))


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
  b.para(('Allied adds one Guard to each ward.' if j==0 else 'Open gives no extra Guard points.'),x,y+10,268,'Sans',11.4,14.0,MUTED,'c')
  y=b.frame('training/verdicts/'+ward,x+33,y+46,202,3.5)
  z=b.para(copy,x,y+15,268,'Text',14.45,17.7,TYPE)
  if z>710:b.fail('vote',z)
 tip=tipline(b,p)
 if z>tip:b.fail('vote space',z,tip)
 foot(b)
types['union-vote']=widow_vote
