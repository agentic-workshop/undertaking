"""Undertaking • Your First Shift. Typesetting for the teaching edition."""
from press import *
import front
from references import inline_references

# Teaching captures are whole screens at their actual aspect ratio. Each
# rehearsal is scoped to one starting save so a fork cannot silently overwrite it.
FOLDERS={
 'f':'first/captures','d':'second/ore-recovery','dr':'second/ore','c':'second/fuel',
 'b':'third/bread','s':'third/ferry','h':'third/cart','w':'fourth/works',
 'cold':'fourth/recovery','r':'fourth/title-preview','hall':'casts','extra':'extra',
 'wave':'watch/saved-visit/plain','arc':'watch/saved-visit/arc',
 'make':'glass/craft','cash':'glass/local','train':'glass/express',
 'ra':'house/red-abbey','mail':'house/red-abbey-remote','lamp':'house/lamp-round',
 'poll':'council/lcd','red':'fifth/red-abbey','otto':'fifth/steward','ore':'survey','end':'bread-end','fuel':'coal-first','finish':'finale'}
def img(k):
 if '/' in k and k.split('/')[0] in FOLDERS:
  folder,file=k.split('/',1)
  return 'training/'+FOLDERS[folder]+'/'+file
 return k

PAL=['8b372b','14575a','77405a','86461a','774129','28516a','6d344e','3a4866','6d3054','115052']
SECTIONS=[]
PAGES=[]
def ch(key,title,brief,eyebrow,art=None):
 SECTIONS.append(dict(chap=key,section=title,blurb=brief,sub=eyebrow,rn=roman(len(SECTIONS)+1),
                      colour=PAL[len(SECTIONS)%len(PAL)],art=art))
def leaf(pid,title,deck='',body=(),pics=(),tip=None,kind='pair',**kw):
 c=SECTIONS[-1].copy() if SECTIONS else dict(chap='contents',section='Your First Shift',sub='Saint Orra',rn='',colour=WINE)
 c.update(id=pid,title=title,deck=deck,body=list(body),pictures=[(img(k),title) for k,title in pics],
          tip=tip,kind=kind,sec=c['section'])
 c.update(kw)
 PAGES.append(c)
 return c
def story(pid,title,deck,art,words,links,**kw):
 return leaf(pid,title,deck,words,kind='story',art=art,links=links,**kw)
def pair(pid,title,deck,left,right,body,tip=None,**kw):
 return leaf(pid,title,deck,body,[left,right],tip,'pair',**kw)
def side(pid,title,deck,top,lower,body,tip=None,**kw):
 return leaf(pid,title,deck,body,[top,lower],tip,'side',**kw)
def pic(pid,title,deck,top,body,tip=None,**kw):
 return leaf(pid,title,deck,body,[top],tip,'single',**kw)

# Marked words are the spellings on the screen. Keep these in the prose,
# where a first-time player can recognise them without learning a notation.
def ref(b,s):
 return re.sub(r'\{([\w-]+)\}',lambda m:str(b.num(m[1])),s)
def compose(s,w,z):
 tokens=[]
 for j,part in enumerate(clean(s).split('*')):
  f='TextB' if j%2 else 'Text'
  for word in re.findall(r'\s+|[^\s]+',part):
   if word.isspace():tokens.append(None)
   elif tokens and tokens[-1] is not None:tokens[-1].append((word,f))
   else:tokens.append([(word,f)])
 words=[t for t in tokens if t is not None]
 wid=[sum(sw(a,f,z) for a,f in t) for t in words]
 space=sw(' ','Text',z)
 n=len(words);nexts=[n]*n;loss=[float('inf')]*n+[0]
 for i in range(n-1,-1,-1):
  span=-space
  for j in range(i,n):
   span+=wid[j]+space
   if span>w+.001:break
   diff=(w-span)/w
   score=loss[j+1]+(diff**2 if j<n-1 else .07*diff**3)+.34
   if j==n-1 and i and span<w*.20:score+=.17
   if j+1<n and words[j][-1][0] in ('the','a','$','an','to','Press','of','and'):score+=.011
   if score<loss[i]:loss[i]=score;nexts[i]=j+1
 assert not math.isinf(loss[0]),(s,w,z)
 outline=[];i=0
 while i<n:
  end=nexts[i];line=[]
  for j in range(i,end):
   for k,(word,face) in enumerate(words[j]):
    if line and line[-1][1]==face:line[-1][0]+=(' ' if j>i and k==0 else '')+word
    else:line.append([word,face,j>i and k==0])
  outline.append(line);i=end
 return outline

def prose(b,body,x,t,w,z=15.6,leading=20.25,gap=12,draw=True,ink=TYPE,em=None):
 # A bracketed lead is set as a small subheading independent of the body copy.
 for i,src in enumerate(body):
  s=ref(b,src)
  if i:t+=gap
  if s.startswith('!'):
   lab,_,s=s[1:].partition('|')
   if draw:b.text(lab,x,t+z*.87,'Ser',z+1,b.acc,maxw=w,fit=True)
   t+=leading+4.5
  if not s:continue
  indent=0
  if len(s)>1 and s[0].isdigit() and s[1]=='|':
   index,s=s.split('|',1)
   indent=z*1.60
   if draw:
    b.dot(x+z*.57,t+z*.48,z*.566,b.acc)
    b.text(index,x+z*.57,t+z*.70,'Bold',z*.655,CHALK,'c')
  block=compose(s,w-indent,z)
  for ln in block:
   if draw:
    xx=x+indent
    for word,f,space in ln:
     if space:xx+=sw(' ','Text',z)
     xx+=b.text(word,xx,t+z*.805,f,z,ink if f=='Text' else em or b.acc)
    if xx>x+w+.9:b.fail('justification',xx-x,w,src[:22])
   t+=leading
 return t

def bodyfit(b,content,x,t,w,limit,goal=16,minimum=14.2,leading=1.27,method='center',gap=13):
 if not content:return t
 chosen=None
 for size in seq(goal,minimum,.1):
  h=prose(b,content,x,0,w,size,size*leading,gap=gap,draw=False)
  if h<=limit-t+.2:
   chosen=size;break
 if chosen is None:b.fail('needs room',round(h-(limit-t)),round(size,2),content[-1][:33])
 rest=max(0,limit-t-h)
 extra=0 if method=='top' else min(11.5,rest/(len(content)+.65))
 rest-=extra*(len(content)-1)
 add=0 if method=='top' else min(1.25,rest/max(h/(size*leading),1)*.66)
 left=limit-t-prose(b,content,x,0,w,size,size*leading+add,gap+extra,False)
 start=t+(0 if method=='top' else max(0,left*(.34 if method=='center' else .08)))
 b.stats.append([b.pid,'body',round(size,1),round(left,1),round(limit-t,1)])
 return prose(b,content,x,start,w,size,size*leading+add,gap+extra)
def corner(b,x,y,c):
 b.diamond(x,y,3.3,c);b.line(x-7,y,x+7,y,c,.5)
def foot(b,override=None,dark=False):
 p=b.p
 dest=override or p.get('next') or (b.pages[b.n]['id'],b.pages[b.n]['title']) if b.n<len(b.pages) else ('cover','Begin again')
 c=GOLD if dark else b.acc; dim=FADE if dark else MUTED
 b.line(L,815,R,815,BRASS,.65)
 b.text(f'{b.n:03d}',L,841,'Ser',15.5,c)
 b.line(L+39,827,L+39,841,BRASS,.66)
 b.cap('Contents',L+53,838,9.4,dim,sp=1)
 b.link(L+43,818,77,34,'contents')
 b.diamond(L+125,834.7,1.8,BRASS)
 b.cap('Help',L+137,838,9.4,dim,sp=1);b.link(L+129,818,62,34,'index')
 if dest and b.num(dest[0]):
  b.cap(dest[1],R-39,838,9.0,c,'r',299,1.1)
  b.link(R-341,819,311,33,dest[0])
 if b.n>1:
  b.poly([(R-19,830.5),(R-22.5,834.4),(R-19,838.3)],None,c,1.15,False)
  b.link(R-29,819,17.5,33,b.pages[b.n-2]['id'])
 if b.n<len(b.pages):
  b.poly([(R-4,830.5),(R-.5,834.4),(R-4,838.3)],None,c,1.15,False)
  b.link(R-11,819,17.5,33,b.pages[b.n]['id'])

def mast(b,p,deck=True):
 b.header()
 z=min(33.8,(U-1)/width(p['title'],'Black',1))
 if z<25:b.fail('title',p['title'],z)
 b.text(p['title'],L,89.8,'Black',z,INK,maxw=U)
 if not deck:return 106
 t=b.para(ref(b,p['deck']),L,104.5,U,'It',15.6,19.75,MUTED)
 return t+17

def tipline(b,p):
 if not p.get('tip'):return 798
 a,s,*dest=p['tip'];s=ref(b,s);a=ref(b,a)
 icon=p.get('icon'); w=U-29-(35 if icon!=None else 0)
 if dest:w-=61
 x=L+13+(35 if icon!=None else 0)
 h=ph(s,'Text',14.15,w,17.6)+36
 top=801-h
 b.rect(L,top,U,h,mix(PAPER,b.acc,.066))
 b.rect(L,top,2.25,h,b.acc)
 if icon!=None:b.mark(icon,L+12,top+h/2-10,21,b.acc)
 b.cap(a,x,top+16.9,9.15,b.acc,maxw=w,sp=1.16)
 b.para(s,x,top+24,w,'Text',14.15,17.6,TYPE)
 if dest:
  b.line(R-61,top+10,R-61,top+h-10,mix(PAPER,b.acc,.27),.65)
  b.cap('See',R-29,top+h/2-5.5,8.3,b.acc,'c',42,1.25)
  b.text(str(b.num(dest[0])),R-29,top+h/2+14.5,'Ser',18.3,b.acc,'c')
  b.link(R-61,top,61,h,dest[0])
 return top-17

def figure(b,shot,x,t,w,framew=None,tag=None,cap=11.2,draw=True):
 k,label=shot
 framew=framew or w-8
 xpic=x+(w-framew)*.5
 iw,ih=dims(k); y=t+framew*ih/iw
 if draw:b.frame(k,xpic,t,framew,4.3)
 if not label:return y+5
 y+=14
 pad=23 if tag!=None else 0
 if draw:
  if tag!=None:b.text(str(tag).zfill(2),x,y+cap*.82,'Bold',cap*.92,b.acc)
  b.para(label,x+pad,y,w-pad,'Sans',cap,cap*1.285,MUTED)
 return y+ph(label,'Sans',cap,w-pad,cap*1.285)+1

def pairpage(b,p):
 t=mast(b,p);limit=tipline(b,p)
 if p.get('toolbar'):
  top=t+2
  bot=b.frame('training/browser/book-button-1',L+5,top,U-10,3)
  cx=R-5-(U-10)*20/642;cy=.5*(top+bot)
  b.dot(cx,cy,14.5,None,DEEP,3.8)
  b.dot(cx,cy,14.5,None,MINT,1.75)
  t=bot+23
 pics=p['pictures']
 fw=p.get('width',237)
 nt=(U-20)/2
 goal=p.get('font',16.1)
 for i in range(12):
  start=max(figure(b,pics[j],L+j*(nt+20),t+3,nt,fw,j+1,draw=False) for j in [0,1])+18
  if start+prose(b,p['body'],0,0,U,goal,goal*1.27,draw=False)<=limit or fw<=192:break
  fw-=5
 for j,shot in enumerate(pics):
  figure(b,shot,L+j*(nt+20),t+3,nt,fw,j+1)
  if p.get('pointer') and j==0:
   x0=L+(nt-fw)/2
   x=x0+p['pointer']*fw/160;y=t+3+68*fw/160
   for ink,weight in [(DEEP,3.8),(MINT,1.75)]:
    b.line(x+13,y-13,x+38,y-38,ink,weight)
    b.poly([(x+14,y-24),(x+13,y-13),(x+24,y-14)],None,ink,weight,False)
 bodyfit(b,p['body'],L,start,U,limit,goal=goal,minimum=14.0)
 foot(b)
def sidepage(b,p):
 t=mast(b,p);limit=tipline(b,p)
 shots=p['pictures'];ww=p.get('width',224); gap=30
 x=L if p.get('reverse') else R-ww
 tx=L+ww+gap if p.get('reverse') else L
 total=sum(figure(b,s,0,0,ww,draw=False) for s in shots)
 space=limit-t-total
 if space<16:b.fail('side fig',space)
 extra=min(max(0,space-8),38)
 a=t+5+max(0,(space-extra-6)*.34)
 for j,shot in enumerate(shots):
  a=figure(b,shot,x,a,ww)+extra
 bodyfit(b,p['body'],tx,t+1,U-ww-gap,limit,goal=p.get('font',16.3),minimum=14.2,leading=1.29)
 foot(b)
def singlepage(b,p):
 t=mast(b,p);limit=tipline(b,p)
 w=p.get('width',274)
 n=p.get('beside',2)
 g=U-w-28
 x=L if p.get('reverse',True) else R-w
 tx=L+w+28 if p.get('reverse',True) else L
 bottom=figure(b,p['pictures'][0],x,t+4,w)
 ht=prose(b,p['body'][:n],tx,0,g,15.2,19.4,13,False)
 topend=max(bottom,t+ht)
 bodyfit(b,p['body'][:n],tx,t,g,topend,goal=p.get('font',16.4))
 if p['body'][n:]:
  yy=topend+15;b.line(L,yy,R,yy,FAINT,.56)
  bodyfit(b,p['body'][n:],L,yy+17,U,limit,goal=p.get('font',16.4))
 elif topend>limit:b.fail('full',topend,limit)
 foot(b)
def storypage(b,p):
 back=mix(b.acc,DEEP,.825)
 b.rect(0,0,W,T,back)
 b.border(20,BRASS);front.corner4(b,30,30,W-60,T-60,47)
 front.stars(b,65,50,W-130,84,76,b.n)
 front.stamp_edges(b,85,199,40,BRASS);b.seal(M,85,26,back,GOLD)
 b.cap(p['rn']+'     •     '+p['sub'],M,143,11.65,GOLD,'c',466,2.2)
 b.text(p['title'],M,204,'Mast',45,CHALK,'c',W-128,fit=True)
 note=b.para(p['deck'],75,225,W-150,'It',16.5,21.3,'f5dbb6','c')
 a=p['art'];aw=min(W-128,204*dims(a)[0]/dims(a)[1])
 y=front.panel_art(b,a,M-aw/2,note+24,aw)
 lx=72;uw=W-144
 t=y+26
 for s in p['body']:
  t=b.para(ref(b,s),lx,t,uw,'Text',16.4,21,CHALK)+12
 n=len(p['links']);st=754-n*39
 if t>st+5:b.fail('story',t-st)
 for k,(pid,label) in enumerate(p['links']):
  ty=st+k*39
  b.line(lx,ty,R-28,ty,'805754',.65)
  b.diamond(lx+3,ty+19,2.75,BRASS)
  b.text(label,lx+21,ty+25,'Ser',14.35,CHALK,maxw=uw-70,fit=True)
  b.text('%03d'%b.num(pid),W-lx,ty+24.5,'Demi',12.5,GOLD,'r')
  b.link(lx,ty+1,uw,38,pid)
 b.line(lx,754,R-28,754,'805754',.65)
 b.cap('Contents',lx,798,9.4,FADE);b.link(lx-5,776,108,33,'contents')
 b.cap('Help',W-lx,798,9.4,FADE,'r');b.link(W-lx-85,776,97,33,'index')
 b.text('%03d'%b.n,M,799,'Ser',15.4,GOLD,'c');b.link(M-38,772,76,37,p['links'][0][0])

types={'pair':pairpage,'side':sidepage,'single':singlepage,'story':storypage}
def run(name='first-shift',draft=False):
 build=Printer(PAGES,OUT/(name+'.pdf'),title='Undertaking • Your First Shift | A Player’s Guide',draft=draft)
 build.c.setSubject('A new House at Nine Bells. The first four sittings, ten practice lessons and the road to Mount Orra.')
 build.c.setKeywords('Undertaking, Your First Shift, learning to play, House of Hours, Nine Bells, Saint Orra, 51A7, '+ROM[:8])
 for i,p in enumerate(PAGES,1):
  level=0 if p['id']==p['chap'] or not p.get('rn') else 1
  build.start(p,i,level=level)
  types[p['kind']](build,p)
  inline_references(build)
  build.finish()
 build.save()
 if not draft:assert not build.errors and not build.missing,(build.errors,build.missing)
 return build
