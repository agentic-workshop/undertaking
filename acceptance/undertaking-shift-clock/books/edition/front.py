from press import *
def stamp_edges(b,y,span=242,inner=47,col=BRASS,extra=False):
 for s in (-1,1):
  for off,l in [(0,.8),(-3,.27),(3,.27)]:
   b.line(M+(inner+(10 if off else 0))*s,y+off,M+(span-(14 if off else 0))*s,y+off,col,l)
  for k in (span,span+8,inner+2):b.diamond(M+k*s,y,2.3 if k==span else 1.55,col)
  if extra:
   for u in (1,-1):
    b.poly([(M+s*inner,y+5*u),(M+s*(inner+23),y+10*u),(M+s*(inner+62),y+5*u)],None,col,.52,False)
def rose(b,x,t,r,ink=CREAM,dark=DEEP):
 for i in range(48):
  ang=math.pi*i/24;vx,vy=math.sin(ang),-math.cos(ang)
  q=.98 if i%6==0 else .83 if i%2==0 else .69
  if q>.9:
   b.poly([(x+vx*r*.58+vy*1.9,t+vy*r*.58-vx*1.9),(x+vx*r*q,t+vy*r*q),(x+vx*r*.58-vy*1.9,t+vy*r*.58+vx*1.9)],ink)
  else:b.line(x+vx*r*.62,t+vy*r*.62,x+vx*r*q,t+vy*r*q,BRASS,.54 if i%2 else .73)
 b.dot(x,t,r*.58,dark,GOLD,1.2);b.dot(x,t,r*.51,dark,BRASS,.52)
 b.dot(x,t+.035*r,r*.45,GOLD);b.dot(x,t-.035*r,r*.422,dark)
 b.eye(x,t-.046*r,r*.33,ink,dark)
def gears(b,x,t,r,col,base,tilt=0):
 pts=[]
 for j in range(64):
  a=tilt+j*math.pi/32;rr=r*(1 if j%4<2 else .905)
  pts.append((x+math.cos(a)*rr,t+math.sin(a)*rr))
 b.poly(pts,base,col,.8)
 b.dot(x,t,.785*r,None,col,.55);b.dot(x,t,.70*r,None,col,.45)
 for j in range(8):
  a=tilt+j*math.pi/4
  b.line(x+math.cos(a)*r*.2,t+math.sin(a)*r*.2,x+math.cos(a)*r*.70,t+math.sin(a)*r*.70,col,1)
 b.dot(x,t,.2*r,base,col,.75);b.dot(x,t,.07*r,col)
def corner(b,x,t,xs,ys,size=48,c=GOLD):
 def s(u):return u/48*size
 def at(i,j):return (x+xs*s(i),t+ys*s(j))
 for u in [0,1]:
  def v(i,j):return at(j,i)if u else at(i,j)
  b.poly([v(0,13),v(13,0),v(48,0),v(30,4),v(15,4),v(8,11),v(8,19)],None,c,.85,False)
  b.poly([v(18,8),v(28,8),v(32,6)],None,c,.52,False)
  b.diamond(*v(23,8),s(1.9),c);b.diamond(*v(36,6),s(1.2),c)
 b.diamond(*at(12,12),s(4),None,c,.7)
 b.diamond(*at(12,12),s(1.15),c)
def corner4(b,x,t,w,h,size=48,c=GOLD):
 for xs,xx in [(1,x),(-1,x+w)]:
  for ys,yy in [(1,t),(-1,t+h)]:corner(b,xx,yy,xs,ys,size,c)
def stars(b,x,t,w,h,count=40,seed=777,col=BRASS):
 rng=random.Random(seed)
 for j in range(count):
  xx=x+rng.random()*w;yy=t+rng.random()*h
  if j%10==9:
   b.diamond(xx,yy,1.3,col,ratio=.45)
   b.diamond(xx,yy,.48,col,ratio=2.4)
  else:b.dot(xx,yy,rng.uniform(.14,.49),col)
def panel_art(b,k,x,t,w,bend=12):
 iw,ih=dims(k);h=ih*w/iw
 b.rect(x-3,t-3,w+6,h+6,DEEP,BRASS,.7)
 b.pic(k,x,t,w)
 for xs,xx in [(1,x),(-1,x+w)]:
  for ys,yy in [(1,t),(-1,t+h)]:
   b.poly([(xx-xs*4,yy-ys*4),(xx+xs*bend,yy-ys*4),(xx+xs*bend,yy),(xx,yy+ys*bend),(xx-xs*4,yy+ys*bend)],DEEP)
   b.line(xx,yy+ys*bend,xx+xs*bend,yy,GOLD,.86)
   b.diamond(xx+xs*2,yy+ys*2,2,GOLD)
 return t+h
def cover(b,p):
 b.rect(0,0,W,T,DEEP)
 for x in (10,W-10):b.line(x,70,x,T-70,'63424a',.5)
 b.border(18,BRASS);corner4(b,29,29,W-58,T-58,77,GOLD)
 stars(b,65,42,W-130,75,110,314,'ab7650')
 rose(b,M,88,49)
 stamp_edges(b,88,201,56,GOLD,True)
 # The copper underprint is intentionally offset.
 for offset,col in [(2.45,'732e3d'),(0,'ffe3a0')]:
  b.text('UNDERTAKING',M,189+offset,p.get('face','Mast'),78,col,'c',W-99,1.15,True,track=not offset)
 b.cap('House of Hours',M,228,15.6,GOLD,'c',475,6.5,'Demi')
 for s in (-1,1):
  b.diamond(M+s*157,222,3.6,BRASS)
  b.line(M+s*165,222,M+s*222,222,BRASS,.54)
 panel_art(b,'@skyline',38,264,W-76,18)
 for s in (-1,1):
  b.line(39,256,609,256,'73504c',.65)
  b.line(39,615,609,615,'73504c',.65)
  b.diamond(M+244*s,640,3,BRASS)
  b.line(M+122*s,640,M+244*s,640,BRASS,.6)
 b.cap('Saint Orra   •   Field edition',M,644,10,GOLD,'c',228,1.62,'Demi')
 b.text('The Player’s Guide',M,716,'FaceI',59,CHALK,'c',500,.35,True)
 b.cap('Walkthrough     •     Atlas     •     Almanac',M,754,10.15,CREAM,'c',478,2.1,'Demi')
 stamp_edges(b,792,160,20,BRASS)
 b.seal(M,792,18,DEEP,GOLD)
 b.link(24,25,W-48,T-50,'contents')
def chapter(b,p):
 a=p['art'];iw,ih=dims(a)
 c=mix(p['colour'],DEEP,.775);b.rect(0,0,W,T,c)
 b.border(19,BRASS);corner4(b,30,30,W-60,T-60,50)
 stars(b,70,44,W-140,63,54,seed=b.n)
 stamp_edges(b,81,180,46,BRASS);b.seal(M,81,30,c,GOLD)
 b.cap('Book  '+p['rn'],M,147,11.8,GOLD,'c',420,3.25)
 b.text(p['section'],M,207,'Mast',49,CHALK,'c',W-105,.02,True)
 y=b.para(p['deck'],79,231,W-158,'It',15.2,19.4,'f4d8b5','c')
 aw=W-116
 ah=ih*aw/iw
 if ih>80:aw=269*iw/ih
 ay=295 if ih>40 else 309
 end=panel_art(b,a,M-aw/2,ay,aw)
 if p.get('warn'):
  b.cap('Plot details ahead',M,end+30,9.4,GOLD,'c',348,2.15)
  end+=32
 start=end+40;items=p['lead'];count=len(items);height=min(49,(765-start)/count);start+=(759-start-height*count)*.5
 if start<end+25:b.fail('contents fits',end,start)
 for i,(target,title) in enumerate(items):
  y=start+height*i
  xx=85;right=W-xx
  b.line(xx,y,right,y,'88605d',.52)
  b.diamond(xx+2,y+height*.5,2.7,GOLD)
  b.text(title,xx+16,y+height*.5+4.8,'Text',16.4,CHALK,'l',right-xx-84,fit=True)
  b.text('%03d'%b.num(target),right,y+height*.5+4.5,'Ser',14.4,GOLD,'r')
  b.link(xx-4,y,right-xx+8,height,target)
 b.line(85,start+len(items)*height,W-85,start+len(items)*height,'88605d',.5)
 b.cap('Contents',63,802,9.2,FADE,'l',130,1.35)
 b.link(53,778,115,39,'contents')
 b.cap('Index',W-63,802,9.2,FADE,'r',130,1.35)
 b.link(W-148,778,100,39,'index')
 b.text('%03d'%b.n,M,803,'Ser',14.5,GOLD,'c')
 b.link(M-43,780,86,42,items[0][0])

def foreword(b,p):
 b.header('Letter to the new proprietor')
 b.text('Before the first bell',L,98,'Black',35,INK,maxw=U,fit=True)
 panel_art(b,'@mail',L+4,126,U-8)
 b.text('Dear proprietor,',L,316,'It',19.6,WINE)
 t=343
 for para in (
  'I have kept the books for seven owners of this mine. All seven are dead. One still writes on Thursdays to ask whether his boots have come up in the cage.',
  'You will hear a great deal about what the earth owes you. Attend first to what you owe the men. A drill without a hand will stand politely in the dark until the end of the world. At the present rate that need not be a long wait.',
  'Inez Shaw knows the measure of a cable. Lady Vale knows the measure of a promise. When they disagree, read the column headed “Due”.',
  'Keep this book by the winding wheel. If a page of figures alarms you, begin with the little mark beside the number. There is usually a name for what has gone wrong.'):
  t=b.para(para,L,t,U,'Rom',15.25,21,TYPE)+15
 b.text('Quill',R-12,t+18,'FaceI',31.4,WINE,'r')
 b.cap('Clerk to the House',R-12,t+38,9.4,MUTED,'r',250,1.1)
 b.divider(M,696,111)
 b.text('How to use this edition',L,735,'Ser',15.9,b.acc)
 b.para('Start with the controls or turn directly to the broken lift. The contents, chapter lists, index and numbered references are live links. The top left of each lesson returns to its chapter. The closing books disclose case solutions and endings.',L,748,U,'Text',13.65,16.15)
 b.footer(own=('contents','Open the contents'))
def contents(b,p):
 b.header('Player’s guide')
 b.text('Contents',L,94,'Black',36,INK)
 b.text('Choose a book, then choose a subject.',L,121,'It',15,MUTED)
 chaps=[q for q in b.pages if q.get('kind')=='chapter']
 y=143
 for j,q in enumerate(chaps):
  cc=q['colour'];step=40.4
  b.line(L,y,R,y,FAINT,.49)
  b.text(q['rn'],L,y+26.7,'Ser',13.3,cc,maxw=38,fit=True)
  b.text(q['section'],L+46,y+25.5,'Ser',15.85,INK,maxw=178,fit=True)
  b.text(q['blurb'],L+241,y+26,'Text',12.95,MUTED,maxw=267,fit=True)
  b.text('%03d'%b.num(q['id']),R,y+27,'Ser',14.45,cc,'r')
  b.link(L,y,U,step,q['id'])
  y+=step
 b.line(L,y,R,y,FAINT,.62)
 b.jump('Index of subjects, people and places','index',L+46,y+13,U-46,size=13.1)
 b.note('Books XI to XIII give verdicts and endings. Saved visits and the last pages of the screen finder also reveal late choices.',759,803,'Spoilers')
 b.footer(own=('basics-aim','Find an answer'))
def starter(b,p):
 b.header('Cartridge and companion')
 b.text('Choose your first evening',L,93,'Black',33,INK,maxw=U,fit=True)
 b.para('Follow the same cartridge in a new House or begin inside a saved moment. Choose a page number to go straight to the lesson.',L,109,U,'It',14.6,18.6,MUTED)
 for j,(im,title,tag,body,uid) in enumerate([
 ('@rider','Start at the broken lift','A fresh House','At the title press A. On the deed, Select restores seed 51A7. Switch on Quill’s notes with B, sign with A and choose the Repair Note for the guided first day.','opening-call'),
 ('@mill','Take command at depth 24','A short visit','Unpack the journal kit. Open PLAY.html, choose Mines, then The cavern watch. Use the steps on the visit card to reach the working tower and watch the fourth wave.','journal-mines'),
 ('@desk','Try the other decision','A replay','From JOURNAL.html open Decisions and compare two buyers for Glass. Take over the local offer, change the order and see who pays for the extra trip.','journal-glass'),
 ('@crown','Run for Lord Provost','A complete campaign','Start with the Growth Note or the First steam visit. Follow a single House through the leases, petitions and ballot, with enough provisions for the summit. This route reveals a verdict.','route-first-steam')]):
  x=L+201;t=164+j*144
  b.line(L,t,R,t,FAINT,.58)
  h=dims(im)[1]/dims(im)[0]*171
  b.frame(im,L+4,t+69-h/2,171,3.5)
  b.cap(tag,x,t+23,9.25,b.acc)
  b.text(title,x,t+49,'Ser',18.4,INK,maxw=R-x-39,fit=True)
  b.text('%03d'%b.num(uid),R,t+49,'Ser',14.8,b.acc,'r')
  y=b.para(body,x,t+60,R-x,'Text',13.25,15.5)
  if y>t+139:b.fail('starter overflow',uid)
  b.link(L,t,U,143,uid)
 b.note('The campaign runs on a colour cartridge or in the included offline player. The separate Playthrough Atlas follows all 100 recorded journeys.',750,802,'Edition')
 b.footer(own=('basics-controls','Controller reference'))
def colophon(b,p):
 b.header(f'Clock Edition  •  {ROM[:8]}')
 b.text('About this edition',L,94,'Black',35,INK)
 b.para('A field guide to Undertaking, House of Hours. The main example uses the founder’s deed 51A7.',L,110,U,'It',15,18.6,MUTED)
 panel_art(b,'@shore',L+4,164,U-8)
 t=342
 for name,s in [
 ('Which game this covers','The illustrated campaign is the 2 MiB colour cartridge with the version 7 House journal. The player in the offline kit runs the same game. Its Playtest journal adds a library of recorded decisions outside the cartridge.'),
 ('How to read the evidence','The small pictures reproduce native 160 × 144 displays. The specimen pages enlarge the game’s own artwork. Some comparisons use prepared saves to show a rare pose, a crowded gallery or two otherwise identical orders. The priced routes use the named deed and state shown.'),
 ('How the routes relate','The first day follows a Repair Note. The election campaign starts separately under Growth. The Playthrough Atlas follows branches of that second story. Compare starting saves before comparing cash. Events, shortages and a few moments spent in live command can all change a result.'),
 ('The scope of the pictures','The screen finder groups 106 views by use. The companion atlas includes every recorded view in the hundred journeys. A new deed can produce other layouts, messages, markets and endings. The handheld can render colours differently from the emulator.')]:
  b.text(name,L,t,'Ser',15.5,b.acc)
  t=b.para(s,L,t+10,U,'Text',13.5,16.2)+28
 b.line(L,742,R,742,BRASS,.55)
 b.cap('Cartridge SHA-256',L,766,9.2,MUTED)
 b.text(ROM,L,790,'Mono',11.9,INK,maxw=U,fit=True)
 b.footer(own=('contents','Back to contents'))
def back(b,p):
 b.rect(0,0,W,T,DEEP)
 b.border(19,BRASS);corner4(b,29,29,W-58,T-58,64,GOLD)
 rose(b,M,99,49);stamp_edges(b,99,200,63)
 b.text('Before you leave the pit',M,194,'Mast',35,CHALK,'c',W-121,fit=True)
 b.cap('A last inspection',M,225,10.45,GOLD,'c',375,2.2)
 panel_art(b,'@pit',61,266,W-122)
 for i,(k,xuid) in enumerate([('A working rig, a return track and an intact lift','mine-breakage'),('A hand on every drill and tower you need','mine-payroll'),('Enough steam, enough coal and money for wages','mine-steam'),('An officer with a useful post and a funded plan','mine-plan-operation'),('A forecast that lasts until your return','house-quiet-watches'),('A dated statement and a newly signed save','basics-save')]):
  t=450+i*43.5
  b.diamond(84,t-4,3.25,GOLD)
  b.text(k,103,t,'Text',16.8,CHALK,maxw=410,fit=True)
  b.text('%03d'%b.num(xuid),W-80,t,'Ser',14.7,GOLD,'r')
  b.link(74,t-22,W-148,37,xuid)
  if i<5:b.line(103,t+16,W-80,t+16,'61424a',.53)
 b.divider(M,723,226,BRASS)
 b.text('UNDERTAKING',M,777,'Mast',25.4,CREAM,'c',W-93,.85)
 b.cap('House of Hours',M,804,9.6,GOLD,'c',400,2.45)
 b.link(45,738,W-90,80,'cover')
