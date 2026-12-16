from first_shift import *

def jacket(b,p):
 # Kettle-black type shadows and a warm brass keyline over the painted plate.
 b.c.drawImage(ImageReader(str(picpath('@frontispiece'))),0,0,W,T)
 b.border(14,'ca9858',second=False)
 front.corner4(b,23,23,W-46,T-46,43,'e9b870')
 b.cap('House of Hours',M,57,11.4,GOLD,'c',390,5,'Demi')
 for s in (-1,1):
  b.diamond(M+115*s,52,3,BRASS)
  b.line(M+124*s,52,M+188*s,52,BRASS,.6)
 for off,col in ((2.1,'703043'),(0,'ffe2a0')):
  b.text('UNDERTAKING',M,129+off,'Mast',80,col,'c',W-76,.5,True,track=not off)
 b.cap('A player’s guide',M,165,12.9,CHALK,'c',390,3.1,'Demi')
 for off,col in ((1.9,'351325'),(0,'fff1ca')):
  b.text('Your First Shift',M,787+off,'FaceI',55,col,'c',W-115,.3,True,track=not off)
 front.stamp_edges(b,815,166,22,GOLD)
 b.eye(M,815,11.3,CREAM,DEEP)
 b.link(22,22,W-44,T-44,'letter')
def letter(b,p):
 b.header('From the desk of Mr Quill')
 b.text('Your first job at Nine Bells',L,90,'Black',31.6,INK,maxw=U,fit=True)
 front.panel_art(b,'@mail',L+3,117,U-6)
 b.text('Dear proprietor,',L,302,'It',20.1,b.acc)
 y=326
 for s in [
  'You own Nine Bells. We have enough ironstone for a first sale. The bad news is that we need money to repair the lift.',
  'Inez Shaw knows the machinery. I keep the accounts. Once the truck sells those six units of ore, I’ll show you how to hire her.',
  'The lift brings ore to the surface. The last seven owners called it the cage. They’re all dead. One still writes on Thursdays about his missing boots.',
  'One optional job for later. Ask about the ferry bill. We buried those six passengers last winter.']:
  y=b.para(s,L,y,U,'Rom',15.65,20.6,TYPE)+12.0
 b.text('Quill',R-11,y+13,'FaceI',30.5,WINE,'r')
 b.cap('Clerk to the House',R-11,y+32,9.05,MUTED,'r',242,.91)
 if y+32>624:b.fail('letter',y)
 b.line(L,641,R,641,BRASS,.6)
 b.text('On a handheld',L,669,'Ser',16.6,PINE)
 b.text('On a computer',L+227,669,'Ser',16.6,PINE)
 b.line(L+208,653,L+208,801,FAINT,.57)
 en=b.para('The cartridge holds one saved House. Start the game. Turn to page 4. Use the D-pad to move. Press A to choose. Press B to go back.',L,681,193,'Text',14.35,17.6,TYPE)
 b.link(L,650,199,154,'deed')
 ep=b.para('Unpack Undertaking-First-Shift-185fe5a6.zip. Open Undertaking.html. Click the game. Move with the arrows. If the arrows scroll the page, click inside the game again. Z is A. X is B. Shift is Select. Enter is Start. Turn to page 4.',L+227,681,U-227,'Text',14.35,17.6,TYPE)
 b.link(L+223,650,U-223,125,'deed')
 b.text(ref(b,'Controls   ›   {buttons}'),L+227,794,'TextB',13.7,PINE)
 b.link(L+223,776,112,32,'buttons')
 b.text(ref(b,'Practice   ›   LESSONS.html   ›   {practice}'),R,794,'TextB',13.7,PINE,'r',208,fit=True)
 b.link(R-216,776,216,32,'practice')
 if en>806 or ep>775:b.fail('start handoff',en,ep)
 foot(b)
def openingcontents(b,p):
 b.header('A first look at the country')
 b.text('How to use this manual',L,89,'Black',33.8,INK)
 lead='Start with one drill. Become Lord Provost. Decide the fate of Mount Orra. Click the title at the foot of a page to follow the lesson. The arrows turn one page.'
 y=b.para(lead,L,104,U,'It',16.6,21.5,MUTED)
 for i,(pic,name,words) in enumerate([
  ('@cave','Below ground','Use the D-pad or arrow keys to move the white corners. Press A on rock to dig or on a machine to give orders. The crew moves the ore.'),
  ('@desk','Above ground','Your House is your business. It pays for supplies, staff and new mines. Each mine has its own account for equipment, repairs and wages.'),
  ('@peak','Beyond Saint Orra','To become Lord Provost, the city’s leader, win votes from three districts called wards. Your decisions help determine what happens when the Old God under Mount Orra wakes.')]):
  top=166+i*98
  b.frame(pic,L+3,top+21,159,3)
  b.text(name,L+186,top+14,'Ser',16.2,b.acc)
  z=b.para(words,L+186,top+23,U-186,'Text',14.3,17.2,TYPE)
  if z>top+97:b.fail('overview',name,z)
 b.line(L,463,R,463,BRASS,.65)
 b.cap('On a cartridge, follow the title at the foot of each page',L,488,9.9,PINE,sp=1.33)
 y=503
 labels=[(q['chap'],q['section'],q['rn']) for q in SECTIONS]
 labels.extend([('buttons','Buttons & saving',''),('practice','Practice on a computer',''),('index','If you’re stuck','')])
 rows=(len(labels)+1)//2
 h=min(40,229/rows)
 for j,(target,title,num) in enumerate(labels):
  xx=L+(j//rows)*293;ty=y+(j%rows)*h
  b.line(xx,ty,xx+267,ty,FAINT,.52)
  if num:b.text(num,xx,ty+22,'Ser',12.6,b.acc)
  else:b.diamond(xx+6,ty+17,3,BRASS)
  b.text(title,xx+30,ty+22,'Ser',14.4,INK,maxw=205,fit=True)
  b.text(str(b.num(target)),xx+267,ty+22,'Demi',12.1,PINE,'r')
  b.link(xx,ty,267,h,target)
 for i,(s,k) in enumerate([('Start your campaign on a handheld or computer','deed'),('After Chapter IV, choose the next job for your House','own-house'),('Try a separate practice game on a computer','practice')]):
  dy=736+25*i
  b.text(s,L,dy+15,'Text',14.15,TYPE)
  b.text('Page '+str(b.num(k)),R,dy+15,'Demi',11.5,PINE,'r')
  b.link(L,dy,U,24.6,k)
 foot(b)
def sale(b,p):
 t=mast(b,p)
 w=283;g=U-w-26;xx=L+w+26
 y=figure(b,('training/first/captures/first-sale','The green box marks the cash display. It shows $61 after the sale. For the other numbers, see page 19.'),L,t+5,w)
 scale=(w-8)/160
 xx0=L+4
 b.rect(xx0-1,t+5+127.2*scale,40*scale+2,9.4*scale,None,DEEP,3.6)
 b.rect(xx0-1,t+5+127.2*scale,40*scale+2,9.4*scale,None,MINT,1.7)
 bodyfit(b,['1|Press *A (Z)* to close *Follow the freight*. Let the mine run. A cart takes ore to the lift. A crane loads the truck.',
  '2|Find the two rows at the bottom. Cash is on the left in the upper row. Wages reduce it to *$38*. After about 21 seconds the truck sells its load. Cash rises to *$61*.',
  '3|When the cash rises, press *B (X)* once. The mine stops while you read the House records.'],xx,t+1,g,y,15.55,14.1)
 q=y+21
 b.line(L,q,R,q,BRASS,.66)
 b.text('The truck sold six units at $5 each',L,q+32,'Ser',18.7,b.acc)
 b.para('The sale brings in $30. The Bank takes its $7 payment immediately. That leaves $23 for the mine.',L,q+42,U,'Text',15.1,19.1)
 for i,(name,cell) in enumerate([('Left in the pit after fitting','$42'),('Six ore sold','+ $30'),('Wages already paid','− $4'),('Lady Vale’s share of the sale','− $7'),('Cash left in the pit','$61')]):
  top=q+89+26*i
  if i==4:b.rect(L,top,U,28,PINE)
  else:b.line(L,top,R,top,FAINT,.48)
  col=CHALK if i==4 else INK
  b.text(name,L+10,top+18,'TextB' if i==4 else 'Text',14.7,col)
  b.text(cell.replace('−','-'),R-10,top+18,'Demi',13.1,col,'r')
 if top+25>725:b.fail('receipt',top)
 b.para('The Bank rounds $7.50 down to $7. Another payday or delivery can change the amount in your till. If the cash does not rise, check the lift on page 16.',L,741,U,'Text',14.55,18.3,TYPE)
 foot(b)
def clockface(b,p):
 t=mast(b,p)
 xs=[L+66+143*i for i in range(4)]
 items=[('Draw surplus','1/4'),('Hire Inez','2/4'),('Appoint her','3/4'),('Hire a hand','New shift')]
 for k,((label,num),x) in enumerate(zip(items,xs)):
  y=t+54
  b.dot(x,y,41.5,DEEP,BRASS,1)
  b.dot(x,y,37,None,BRASS,.4)
  q=(k+1)*math.pi*.5
  pts=[(x,y)]+[(x+32*math.sin(q*m/36),y-32*math.cos(q*m/36)) for m in range(37)]
  b.poly(pts,GOLD)
  for j in range(4):
   a=j*math.pi*.5
   b.line(x+math.sin(a)*9,y-math.cos(a)*9,x+math.sin(a)*36,y-math.cos(a)*36,DEEP,.75)
  b.dot(x,y,3.2,CREAM,DEEP,.8)
  b.text(label,x,t+124,'Ser',14.3,INK,'c')
  b.text(num,x,t+144,'Demi',11.9,b.acc,'c')
  if k<3:b.diamond(x+71,t+54,3.7,BRASS)
 b.rule(L,t+164,R)
 y=t+189
 fig=figure(b,('training/first/captures/hand-signed','You pay both workers. Assigned 1 means one has a post. Shift 2 has started.'),L,y,229)
 bodyfit(b,['*Four quarters make one shift.* Each order above took one quarter. The last order started Shift 2 at *0/4*.','At the end of Shift 1, the crew sold two units of ore for $10. Wages cost $3. The Bank took $2. The mine earned *$5* after costs.'],L+250,y-4,U-250,fig,16)
 yy=fig+17
 end=bodyfit(b,['!Why did the House receive only $1?|When you chose *Draw surplus*, the pit kept *$24*. The $5 profit raised the balance to $29. For an automatic transfer, the pit keeps *$28*. It sent the extra *$1* to your House. The House had $29. It paid $3 for the worker and received $1. The new balance is *$27*.'],L,yy,U,798,16.3)
 foot(b)
types.update(jacket=jacket,letter=letter,contents=openingcontents,sale=sale,quarters=clockface)

def frontmatter():
 leaf('cover','Undertaking • Your First Shift',kind='jacket')
 leaf('letter','A letter from Quill',kind='letter')
 leaf('contents','How to use this manual',kind='contents')
