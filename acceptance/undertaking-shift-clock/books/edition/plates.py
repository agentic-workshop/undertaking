from lessons import *
from front import rose,stamp_edges,panel_art,corner,corner4,gears
from writing import special
def numrow(b,x,y,i,label,col=None,w=244,sz=15.7):
 col=col or b.acc
 b.dot(x+9,y-5,9,col)
 b.text(str(i),x+9,y-1.4,'Bold',10.0,CHALK,'c')
 b.text(label,x+26,y,'Ser',sz,col,maxw=w-26,fit=True)
def tagged(b,x,t,i,txt,w=244,h=None,z=13.2):
 name,s=txt;numrow(b,x,t+13,i,name,w=w)
 y=b.para(s,x,t+21,w,'Text',z,z*1.19)
 if h and y>t+h+.3:b.fail('tagged',txt[0],y-t-h)
 return y
def callout(b,x,t,w,h,col=None,lw=1.4):
 col=col or MINT
 size=max(4,min(w,h)*.3)
 for u in (-1,1):
  for v in (-1,1):
   xx=x+w*(u+1)/2;yy=t+h*(v+1)/2
   b.poly([(xx-u*size,yy),(xx,yy),(xx,yy-v*size)],None,DEEP,lw+1.7,False)
   b.poly([(xx-u*size,yy),(xx,yy),(xx,yy-v*size)],None,col,lw,False)
def end(b,tip=None,label='Field note',top=750):
 if tip:b.note(tip,top=top,label=label)
 b.footer()
def wheel(b,p):
 b.heading()
 rows=[
 ('@cave','01','Work a face','Cut the row above the ore. Light it, lay the rail and post a paid hand to a drill. Without steam the drill and its route stand still.','mine-cut-and-light'),
 ('@pit','02','Sell the load','The cage, crane and truck turn ore into pit cash. A creditor takes a share. Wages and repairs come out of the same till.','opening-sale'),
 ('@desk','03','Move the surplus','Leave enough to work the next shift. Draw the excess into the House, hire an officer and give the steward a job and a budget.','opening-draw'),
 ('@lab','04','Make a second income','Samples reach the Warehouse. Refine them in Saint Orra or meet a dated order. Keep the ingredients for your first Seal.','trade-recipes'),
 ('@exchange','05','Build a majority','Hold two mine titles. Gain votes in three wards, have a Seal in hand and check whether a bond is due. Stand for Lord Provost.','region-election'),
 ('@peak','06','Face the mountain','Prepare before the crisis. Read the three paths, keep the right tribute and leave enough shifts for the last journey.','strategy-commitments')]
 t=159
 for j,(img,no,title,body,pid) in enumerate(rows):
  y=t+j*97
  b.frame(img,L+3,y+21,171,3)
  x=L+205
  if j<5:b.line(x-13,y+45,x-13,y+135,FAINT,.8)
  b.diamond(x-13,y+39,3.6,b.acc)
  b.cap(no,x,y+20,10.3,b.acc,sp=.95)
  b.text(title,x+26,y+21,'Ser',17,INK)
  b.text(str(b.num(pid)).zfill(3),R,y+20,'Demi',10.6,b.acc,'r')
  z=b.para(body,x,y+29,R-x,'Text',13.2,15.45)
  if z>y+94:b.fail('flow',z-y)
  b.link(L,y,U,94,pid)
 end(b,'Every stage draws on the same calendar. Buying a lease or pursuing a case can bring your next wage bill forward.','The clock')
def controls(b,p):
 b.heading()
 def ctl(x,y):
  b.rect(x,y,200,103,'322133',BRASS,1.2)
  b.rect(x+4,y+4,192,95,None,'875e53',.55)
  for i in (9,191):
   for j in (9,94):b.dot(x+i,y+j,1.4,BRASS)
  for i in (1,2):b.rect(x+43-(27 if i==1 else 9),y+48-(9 if i==1 else 27),54 if i==1 else 18,18 if i==1 else 54,'15101d')
  for j in range(4):
   a=j*math.pi/2;dx=math.sin(a);dy=math.cos(a)
   b.poly([(x+43+23*dx,y+48+23*dy),(x+43+15*dx-4*dy,y+48+15*dy+4*dx),(x+43+15*dx+4*dy,y+48+15*dy-4*dx)],CREAM)
  for i,(name,cy)in enumerate((('B',56),('A',37))):
   cx=x+135+i*34;b.dot(cx,y+cy,15,'7a3943',GOLD,.75);b.text(name,cx,y+cy+4,'Bold',11,CHALK,'c')
  for i,name in enumerate(('Select','Start')):
   xx=x+78+i*37;b.rect(xx-11,y+73,22,5,'130e1c')
   b.cap(name,xx,y+89,7.5,FADE,'c',34,.45,'ConB')
 t=170;ctl(L,t)
 b.cap('Cartridge controls',L+100,286,9.4,b.acc,'c',200,1.05)
 b.text('Open the Cabinet',L+223,t+13,'Ser',17,b.acc)
 b.para('Press Select to open the Cabinet. On a keyboard, press Shift. Underground, the same button opens MINE COMMAND.',L+223,t+28,U-223,'Text',13.8,17.2)
 table=dict(head=['Button','Keyboard','In the books or on a map','In the mine'],widths=[.13,.18,.36,.33],rows=[
 ['D-pad','Arrows or WASD','Left and Right change tabs. Up and Down scroll. Move freely on a map.','Position the reticle. Hold to repeat, or tap to move by one cell.'],
 ['A','Z or J','Choose a line, follow [i], inspect a location or sign an order.','Inspect the site. Choose INFO or open an order for review.'],
 ['B','X or K','Back out or cancel an unsigned quote.','Close the panel. From a bare field, return to the pit books.'],
 ['A+B','Z + X','Fold or unfold a town or regional map.','Change between 1× overview and 3× detail.'],
 ['Select','Shift','Open the Cabinet. In the illustrated Codex, go home.','Open Mine Command. Find the crew, bunker or Patent Book.'],
 ['Start','Enter','Open Guide and Options. Exit the illustrated Codex.','Pause the shift. Start or B resumes it.']])
 grid(b,table,298,620,zmax=13.3)
 block(b,('Standard gamepad','Use the D-pad or left stick. The bottom face button sends A and the right one sends B. Use the two centre buttons for Select and Start.'),L,645,COL,13)
 block(b,('Pause the browser','Escape pauses and resumes the player. The book icon opens file controls. The number beside it changes the size of the whole screen.'),L+COL+24,645,COL,13)
 end(b,'On an unsigned construction ticket, B cancels. On a signed receipt it simply closes the record. Read the action line before pressing A.','Before A')
def sheet(b,p):
 b.heading()
 x=L+5;t=188;w=300;sc=w/160
 b.frame('supplemental/mine-register-risk',x,t,w,5)
 for i,(ax,ay,tw,th) in enumerate([(0,0,133,9),(5,37,117,11),(6,103,139,11),(155,0,5,70)]):
  if i>=3:continue
  X=x+ax*sc;Y=t+ay*sc;ww=tw*sc;hh=th*sc
  # Point only from margins. Never put a label across the cartridge text.
  yy=Y+hh/2;xx=L-13
  b.line(xx+7,yy,L+1,yy,b.acc,.8);b.dot(xx,yy,7.6,b.acc);b.text(str(i+1),xx,yy+3,'Bold',8.8,CHALK,'c')
 for i,txt in enumerate([('Subject','The brackets show which tab is open. Left and Right move between State, Work, Risk and Orders.'),('Selected value','A on the marked Darkness line opens its rule. Read it, then use B to return to this exact holding and row.'),('Next action','Continue down to Compare chances and cover. A opens a forecast where the actual odds and protection can be inspected.')]):
  tagged(b,L+328,t-1+i*94,i+1,txt,w=U-328,h=96,z=12.45)
 b.line(L,481,R,481,BRASS,.6)
 for j,(key,title,body)in enumerate([('state','State','Check condition, the date of the report and who holds the post.'),('working-plant','Work','Scroll past receipts to read grade, authority and goods held.'),('orders','Orders','Visit, fund protection, change the post or read the dated record.')]):
  xx=L+j*191
  b.frame('supplemental/mine-register-'+key,xx+3,506,170,3)
  b.text(title,xx,685,'Ser',15.0,b.acc)
  b.para(body,xx,693,177,'Text',12.4,14.7)
 end(b,'The gold bar at the far right shows that a list continues. Use Up and Down to read further inside the same subject.','Scroll bar')
Q=[
 ('I have a new deed. Where do I ride?','Sign with Quill and follow Inez Shaw.','opening-call'),
 ('I can see ore. Why is the rig idle?','Check the site, connections, crew and power.','mine-breakage'),
 ('Why has the large number fallen?','Separate remaining ore from Ichor on hand.','mine-stock-example'),
 ('Why is my coal order unaffordable?','Move cash to the correct purse or work a gang.','opening-cold'),
 ('Can I leave the pit to build itself?','Give the posted steward a plan and a spending limit.','mine-plan-choice'),
 ('A tower stands here. Who operates it?','Use Stations and check power under load.','mine-payroll'),
 ('What did the patrol actually buy?','Compare guard by hazard and count the remaining checks.','house-quiet-watches'),
 ('Why has my House article gone quiet?','Find the two sponsors and check for a vacancy.','house-sponsorship'),
 ('I want faster freight. What do I study?','Compare the Patent Book with the individual fittings.','craft-engineering'),
 ('Should I sell here or send an Express?','Compare time, fees, demand and the next buyer.','trade-white-stair'),
 ('How do I turn a ward into a vote?','Read the family ledger before canvassing.','region-guard'),
 ('Can I keep a different result from a visit?','Save it in the game, then export the visit file.','journal-transfer')]
def questions(b,p):
 b.heading()
 for i,(a,q,pid)in enumerate(Q):
  t=155+48.6*i
  b.line(L,t,R,t,FAINT,.49)
  b.text(a,L+1,t+19.5,'Ser',14.95,INK,maxw=485,fit=True)
  b.text(q,L+1,t+37,'Sans',11.2,MUTED,maxw=483,fit=True)
  b.text('%03d'%b.num(pid),R-16,t+30,'Ser',15.8,b.acc,'r')
  b.diamond(R-3,t+24,2.7,b.acc)
  b.link(L,t,U,48.4,pid)
 end(b,'Choose any question to go directly to the page. The screen finder is arranged by where you are in the game. The index is alphabetical.','Shortcuts')

def stock(b,p):
 top=b.heading()
 pics=[('ore-example/01-start-pit-summary','Shaw’s brief opens on two different stocks. The left number belongs to the seam.'),('ore-example/03-after-three-shifts','The summary after three shifts. Ore at drills has fallen to 58. Ichor has risen to five.')]
 t=pair(b,pics,top+17,234,10.65)
 grid(b,dict(head=['Nine Bells on 51A7','Start','Run one shift','Run three shifts'],widths=[.34,.16,.24,.26],rows=[
  ['Shift and quarter','2 + 1/4','3 + 1/4','5 + 1/4'],
  ['Ore at drills','64','62','58'],
  ['Ichor held','2','3','5'],
  ['Ore sold by this order','0','2','6'],
  ['Coal in bunker','11','9','5'],
  ['House cash / pit till','$39 / $28','$36 / $28','$41 / $28']]),t+14,595,zmax=12.9)
 block(b,('Why the first books show 69','Ore at drills counts saleable rock beneath connected drills with HP left. The west seam starts at 48. Two cut before the lift breaks leave 46. Reopening adds 23, so this single drill reports 69. Coal and cargo are counted elsewhere.'),L,614,COL,13.3)
 block(b,('Read the right side','The House received three Ichor samples in the same three shifts. Go to Trade, then Warehouse and Raw to check your stock. Samples arrive with reports, and a recipe, a sale or a case can spend them. No fixed exchange rate links the two numbers.'),L+COL+24,614,COL,13.3)
 end(b,'Start each column from the original Shaw’s brief visit. Running one shift and then another three would put the pit at shift 6.','Try it')
def stockledger(b,p):
 t=b.heading()
 t=pair(b,[('ore-example/04-three-shifts-receipt','Orders totals the entire run. Six ore sold, three samples arrived and the House gained $2 overall.'),('ore-example/05-pit-statement','Accounts shows shift 5 alone. The two ore and $5 net here refer to that single shift.')],t+17,232)
 t+=22
 b.rect(L,t,U,66,DEEP)
 for i,(top,v)in enumerate([('Ore sales','$10'),('Wages','$3'),('Bank','$2'),('To House','$5')]):
  x=L+U*(i+.5)/4
  b.cap(top,x,t+20,9.1,GOLD,'c',105,1.05)
  b.text(v,x,t+50,'Ser',22,CHALK,'c')
  if i:b.text(['','−','−','='][i],x-U/8,t+44,'Mono',18,GOLD,'c')
 y=t+87
 block(b,('A stable till','Two hands, one idle, cost $3 in away wages. The Growth Note takes $2 from the $10 gross. The pit remits the remaining $5 and keeps $28. Repeat for three shifts and $15 reaches the House.'),L,y,COL,13.25)
 block(b,('The instruction costs money','Shaw’s Fuel plan charges the House $8, $2 and $3 in turn. The purse falls from $39 to $36 after the first job. By the third shift the $15 received less $13 spent has lifted the purse to $41.'),L+COL+24,y,COL,13.25)
 b.line(L,670,R,670,BRASS,.5)
 b.text('To reproduce the account',L,693,'Ser',14.8,b.acc)
 b.para('In Shaw’s brief, choose Run one shift. Reopen the visit, then take Select, Works, Run the works and Run three shifts. Read the Orders total before comparing Pit statement with Warehouse.',L,702,U,'Text',12.9,15.6)
 end(b,'Orders shows the total for the three-shift run. The dated statement is the final shift. Read their headings before treating the difference as a loss.','The period')
def riskplate(b,p):
 top=b.heading()
 col=[PINE,'552b60','ad5029','9b382e','325e83']
 keys=['Quiet','Darkness','Wilds','Politics','Crime']
 sets=[('Miss Cato',[35,16,9,1,3],'The steward alone'),('Add a patrol',[50,14,0,0,0],'Two local checks'),('Add a lamp rail',[64,0,0,0,0],'Both forms of cover')]
 y=top+15
 for i,(name,vs,caption0)in enumerate(sets):
  left=L+191.5*i;m=left+88.5
  b.text(name,m,y+16,'Ser',15.7,INK,'c',176,fit=True)
  b.cap(caption0,m,y+36,8.45,b.acc,'c',174,.74)
  vals=sum(([j]*v for j,v in enumerate(vs)),[])
  b.rect(m-77.5,y+49,155,155,PARCH)
  for k,j in enumerate(vals):
   x=m-65+(k%8)*18.55;t=y+61.5+(k//8)*18.55
   if j==0:b.dot(x,t,5.95,None,col[0],.91);b.dot(x,t,1.18,col[0])
   elif j==1:b.diamond(x,t,7.65,col[j])
   elif j==2:b.poly([(x,t-7),(x-7,t+6),(x+7,t+6)],col[j])
   elif j==3:b.rect(x-6,t-6,12,12,col[j])
   else:b.dot(x,t,6.5,col[j])
  b.text(str(vs[0])+' quiet in 64',m,y+226,'TextB',14,PINE,'c')
 tab=dict(head=['Red Abbey','Steward','+ patrol','+ lamp rail'],widths=[.32,.22,.22,.24],rows=[[name,*[str(vs[i])for _,vs,_ in sets]]for i,name in enumerate(keys[1:],1)])
 t=y+243;bt=t+123
 grid(b,tab,t,bt,zmax=12.65,x=L+20,w=U-20)
 for i in range(4):
  x=L+7;yy=t+(i+1.5)*(bt-t)/5
  if i==0:b.diamond(x,yy,6.2,col[i+1])
  if i==1:b.poly([(x-5.5,yy+4),(x+5.5,yy+4),(x,yy-6)],col[i+1])
  if i==2:b.rect(x-4.5,yy-4.5,9,9,col[i+1])
  if i==3:b.dot(x,yy,5.4,col[i+1])
 bt+=19
 block(b,('One draw at a time','Each square above holds 64 possible outcomes of one check. The open circles are quiet. At shift 16 the patrol removes 15 of 29 threats. Miss Cato still faces 14 chances of Darkness. The $22 lamp rail removes those remaining chances at this point.'),L,bt,COL,13.25)
 block(b,('Check the new forecast','At shift 32 both patrol checks are spent. The lamp rail remains, but the forecast now reads 4 Darkness, 7 Wilds, 0 Politics and 1 Crime. Add 52 quiet outcomes. Another patrol at those odds would leave only 2 Darkness.'),L+COL+24,bt,COL,13.25)
 b.line(L,679,R,679,FAINT,.55)
 for j,(freq,num)in enumerate([('Unheard of','0'),('Rare','1 to 8'),('Occasional','9 to 23'),('Frequent','24 to 63'),('Constant','64')]):
  x=L+(j+.5)*U/5
  b.text(num,x,705,'Ser',14.1,b.acc,'c')
  b.cap(freq,x,724,8.5,MUTED,'c',97,.5)
 end(b,'These are local chances for the next check. A remote report can omit temporary cover. A quiet result also uses one of the patrol’s two checks.','Patrols')
def tree(b,p):
 top=b.heading()
 src=data('craft')[1:7]
 y=top+10
 b.cap('Branch',L,y+12,9.1,MUTED)
 b.cap('Foundations',L+165,y+12,9.1,MUTED,maxw=128)
 b.cap('Advanced',L+362,y+12,9.1,MUTED,maxw=126)
 b.cap('Page',R,y+12,9.1,MUTED,'r')
 y+=24
 for j,q in enumerate(src):
  rows=q['table']['rows'];t=y+j*61
  b.line(L,t,R,t,FAINT,.48)
  b.text(q['title'].replace(' patents',''),L,t+36,'Ser',15,b.acc,maxw=113,fit=True)
  b.text('%03d'%b.num(q['id']),R,t+35,'Ser',13.5,b.acc,'r')
  b.link(L,t,U,60,q['id'])
  for i in range(2):
   yy=t+18+i*24
   for off in (0,1):
    xx=L+138+off*196;index=off*2+i
    name,fee,eff=rows[index]
    b.text(name,xx,yy+4,'Demi',11.6,INK,maxw=97,fit=True)
    b.text('$'+fee.split(' ')[0],xx+133,yy+4,'TextB',12.1,MUTED,'r')
   x=L+281
   b.line(x,yy,x+40,yy,b.acc,.75)
   b.poly([(x+39,yy-3.6),(x+46,yy),(x+39,yy+3.6)],b.acc)
   b.diamond(x,yy,2.55,b.acc)
  b.line(L+123,t+18,L+123,t+42,BRASS,.65)
  for y0 in (t+18,t+42):b.line(L+123,y0,L+132,y0,BRASS,.65)
 t=y+6*61;b.line(L,t,R,t,BRASS,.8)
 b.cap('What rank do I need?',L,t+27,9.5)
 head=['Desired rank','I','II','III','IV','V']
 tab=dict(head=head,widths=[.47,.106,.106,.106,.106,.106],rows=[['For a foundation, its partner needs','0','0','I','II','III'],['For an advanced study, its parent needs','I','II','III','IV','V']])
 grid(b,tab,t+41,t+122,zmax=12.75)
 block(b,('A route to faster carts','Haulage I and II can stand alone. Buy Extraction I before Haulage III, Extraction II before IV and Extraction III before V. From scratch, all eight signatures take two shifts and $323 in total.'),L,t+139,U,13.5)
 end(b,'The arrows show prerequisites. Dollar figures are rank I prices. Choose any branch to open its full I to V costs and effects.','Patent key')
GOODS=['Cinder','Salt','Ichor','Glass','Tonic','Coil','Seal']
def goods(b,p):
 t=b.heading()+18
 hints=[('The fuel lookalike','Make Glass or add to Glass to make a Coil. For the boiler, order sacks of coal from the bunker.'),
 ('The shared input','Both Glass and Tonic need a measure. Buy two if you intend to make a Seal from raw stock.'),
 ('The drop','Combine it with Salt for Tonic. Compare Ichor held in the Warehouse with the mine’s buried reserve.'),
 ('The pane','The goblet is the Codex portrait. The House prints a pane. Selling one may leave Engine Hall short.'),
 ('The bottle','Keep one for Seal Court. Check the needs of your next journey to Ash Chapel before selling the rest.'),
 ('The winding','Use it at Seal Court. A fitting, a tram or a consignment can claim the very same piece.'),
 ('The wafer','The Council requires one in stock. Standing for election leaves the Seal available for a later use.')]
 for x,label in [(L+3,'Book'),(L+62,'Key'),(L+116,'Codex'),(L+203,'Warehouse')]:b.cap(label,x,t+9,8.9,MUTED,sp=.8)
 for i,(key,(tag,s))in enumerate(zip(GOODS,hints)):
  y=t+21+i*79;k=key.upper()
  b.line(L,y,R,y,FAINT,.45)
  b.mark(i,L+3,y+26,32,b.acc)
  b.pic('@badge-'+k,L+58,y+23,32)
  b.pic('@preview-'+k,L+107,y+9,60)
  b.text(key,L+203,y+22,'Ser',16.2,INK)
  b.text(tag,L+276,y+21,'TextI',13,MUTED)
  b.para(s,L+203,y+30,U-205,'Text',12.55,14.75,TYPE)
 end(b,'The marks in the ledger and the illustrated Codex are drawn separately. In the Warehouse, change between Raw and Products to see the quantity held.','The labels')
def recipe(b,p):
 t=b.heading()+18
 b.frame('%chart',L+4,t,360,4)
 x=L+389
 b.cap('Raw stock',x,t+10,9.2)
 for j,(k,ct)in enumerate(zip(GOODS,[2,2,1])):
  y=t+26+38*j
  b.mark(j,x,y,22,b.acc);b.text(str(ct)+'  '+k,x+34,y+16,'Ser',14.8,INK)
 b.para('Makes one Seal at ordinary yield.',x,t+145,U-389,'TextI',13.25,15.6,MUTED)
 y=t+199
 recipes=[('Cinder','Salt','Glass','Glassworks','Open'),('Salt','Ichor','Tonic','Physic Row','Open'),('Glass','Cinder','Coil','Engine Hall','Metallurgy I'),('Coil','Tonic','Seal','Seal Court','Binding I')]
 for j,(a,c,d,place,key)in enumerate(recipes):
  tt=y+64*j
  b.line(L,tt,R,tt,FAINT,.55)
  for i,q in enumerate([a,c,d]):
   xx=L+109*i;b.pic('@preview-'+q.upper(),xx+1,tt+14,36)
   b.text(q,xx+43,tt+36,'TextB',13.5,INK)
  b.text('+',L+97,tt+36,'TextB',15,b.acc,'c')
  b.line(L+196,tt+32,L+208,tt+32,b.acc,1.0);b.poly([(L+207,tt+28),(L+214,tt+32),(L+207,tt+36)],b.acc)
  b.text(place,L+340,tt+36,'Ser',13.6,b.acc)
  b.text(key,R,tt+36,'Demi',11.5,MUTED,'r')
 y+=256;b.line(L,y,R,y,BRASS,.68)
 block(b,('Allow four batches','Buy the five raw inputs, then make the four products in the order shown. A guest pays $4 for each batch, or $16 in all, plus the raw stock. Four manual batches use two whole shifts.'),L,y+17,COL,13.25)
 block(b,('Reserve the licences','If you start without the patents, Metallurgy I and Binding I cost another $55 and two quarters. In the recipe map follow a pipe with the D-pad. Press A on a product to find its workshop.'),L+COL+24,y+17,COL,13.25)
 end(b,'This example assumes four ordinary, single-output batches and sufficient shelf space. Check the effect of installed sockets before buying raw goods.','Yield')


def names(b,p):
 b.heading()
 for i,(a,k,cap,desc,target) in enumerate([
 ('@rider','Inez Shaw','The lease rider','She brings news of the broken drum. After the fitting, look for her in the hiring hall. Her $8 retainer is a separate expense from running a crew.','opening-draw'),
 ('@director','Lady Vale','Exchange Bank','The Repair Note and Growth Note take a quarter of each sale. Vale’s second question allows a bigger advance, with an inspection attached.','opening-loan'),
 ('@broker','Mr Bell','Cinder Club','His $88 buys the drum and leaves money for another order. He takes half the sum from each sale. Inspect the total due before accepting.','trade-founding-note'),
 ('@veil','The Beneficiary','Saint’s Well','The Well offers $80 in exchange for the whole of your next three shipments. Short loads retire the promise as surely as full ones. Expect no samples from those loads.','trade-founding-note'),
 ('@master','Herr Kessel','Pit Station','A ticket back to the pit is a chance to put the drum to work. On later trips, check the cost in shifts before changing trains or extending the route.','region-journey')]):
  t=154+i*128
  b.line(L,t,R,t,FAINT,.55)
  b.frame(a,L+3,t+13,203,3)
  x=L+232
  b.text(k,x,t+29,'Ser',18.5,INK);b.cap(cap,x,t+48,9.6,b.acc)
  b.para(desc,x,t+57,U-232,'Text',12.95,15.1)
  b.text('%03d'%b.num(target),R,t+29,'Ser',13,b.acc,'r');b.link(L,t,U,125,target)
 b.footer()
def bookbadges(b,p):
 b.heading()
 rows=[
 ('HOUSE','House','Open the Cabinet and follow a notice.','house-cabinet'),
 ('TRAVEL','Travel','Check the arrival shift before riding.','region-journey'),
 ('CITY','City','Look up a counter by its street address.','region-city-map'),
 ('MOUNTAIN','Mountain','Check time and tribute for your route.','strategy-commitments'),
 ('REGION','Region','Fold the map to read the whole Reach.','region-reach-map'),
 ('JOURNAL','Journal','Sign a save or restore the previous shift.','basics-save'),
 ('MONEY','Money','Separate the pit till from House cash.','trade-purses'),
 ('GOODS','Goods','Read the Warehouse and the recipes.','trade-warehouse'),
 ('RESEARCH','Research','Find the next prerequisite on a study.','craft-tree'),
 ('TITLES','Titles','Check the owner and filed statement.','house-sheets'),
 ('INDEX','Index','Search the book by letter group.','basics-books'),
 ('WARNING','Warning','Check for a stopped rig or an unpaid bill.','mine-breakage')]
 for i,(key,title,s,pid) in enumerate(rows):
  xx=L+(i%2)*(COL+24);t=162+(i//2)*92.5
  b.line(xx,t,xx+COL,t,FAINT,.55);b.rect(xx,t+14,65,65,NIGHT)
  b.pic('@preview-'+key,xx+1,t+15,50);b.pic('@badge-'+key,xx+39,t+53,24)
  b.text(title,xx+77,t+32,'Ser',14.35,b.acc,maxw=152)
  b.text('%03d'%b.num(pid),xx+COL,t+31,'Demi',10.4,MUTED,'r')
  b.para(s,xx+77,t+40,COL-77,'Text',12.8,15.3);b.link(xx,t,COL,91,pid)
 b.line(L,718,R,718,BRASS,.65)
 end(b,'Choose a specimen to open its lesson. The mark at lower right is the compact drawing. The large image is its illustrated counterpart.','In the book')
def skyline(b,p):
 b.heading()
 t=161
 for i,(im,title,note) in enumerate([
 ('@orra','The first journey','At Pit Station, leave the map open on Wait here for post until Shaw’s dispatch comes. Use Pit Station to orient yourself before asking for the loan.'),
 ('@foundry','Read the roofs and roads','The opening scene uses a small part of the town. Later the map opens onto the wards, services and political offices.'),
 ('supplemental/saint-orra-streets','Take the long view','Left and Right on the town map move the cursor. Press A at a door. Try A+B to see the plan from overhead.'),
 ('supplemental/saint-orra-plan','Find an entrance','Read the row letter first and count to the column. F7 is the Exchange. Look at the legend before assuming a door is open.')]):
  x=L+(i%2)*(COL+24)
  w=241
  y=t+(i//2)*302
  hh=b.frame(im,x+(COL-w)/2,y,w,4)
  b.text(title,x,hh+25,'Ser',15.35,b.acc)
  b.para(note,x,hh+33,COL,'Text',12.7,15.2)
 b.footer()
CUSTOM={
 'mine-readings':[special('mine-stock-example','Why does the number fall?','stock','At Nine Bells two different things are being counted. Run the same deed for one shift or three to see them move apart.','Saved visits > Mines > Shaw’s brief'),
 special('mine-stock-cash','Follow the missing dollars','stockledger','One shift leaves the House $3 down. Three shifts put it $2 ahead. Use the order and the dated account together to find out why.','Works > Run the works > Run three shifts')],
 'house-checks':[special('house-odds','Sixty-four chances at Red Abbey','riskplate','Keep the same steward in place and change one thing at a time. The local forecast at shift 16 is for a check three shifts away.','Mine sheet > Risk > Compare chances and cover')],
 'craft-book':[special('craft-tree','The House technology tree','tree','Two foundations and two advanced studies form each branch. A single House patent applies wherever its conditions are met.')],
 'trade-warehouse':[special('trade-marks','The seven marks of trade','goods','Read each ware in three forms. The House prints its own mark beside the name. The Codex carries a small key and a portrait.')],
 'trade-recipes':[special('trade-make-seal','Make a Seal from raw goods','recipe','Two Cinder, two Salt and one Ichor will do it. Reserve both shared ingredients before you sell a single piece.','Start > Recipe map')],
 'opening-call':[special('opening-people','Faces of the station quarter','names','Meet the rider, the keepers of three very different promises and the man who can put you on the train home.')],
 'basics-books':[special('basics-keys','The illustrated directory','bookbadges','Use these pictures to recognise a subject in the Field Codex. The workings and warehouse chapters identify the field and trade marks.')]}
