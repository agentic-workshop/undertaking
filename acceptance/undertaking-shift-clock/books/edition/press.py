"""Undertaking. Typesetting engine. All coordinates use a top-left origin."""
from __future__ import annotations
from pathlib import Path
from functools import lru_cache
from collections import defaultdict,Counter
import os,io,re,math,itertools,json,sys,unicodedata,hashlib,statistics,random
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfdoc
from reportlab.pdfbase.pdfmetrics import stringWidth
from PIL import Image
HM=Path(__file__).parent.resolve()
ROOT=Path.cwd()
H=HM/'support'
if not H.is_dir():
 H=ROOT/'acceptance'/'undertaking-hours'
OUT=HM/'book';OUT.mkdir(exist_ok=True)
WEB=HM/'output/playwright/journey-manual'
CART=Path(os.environ.get('CLOCK_ROM',ROOT/'acceptance/undertaking-shift-clock/release/undertaking.gbc'))
ROM=hashlib.sha256(CART.read_bytes()).hexdigest()
if (HM/'ROM.sha256').is_file():
 assert ROM==(HM/'ROM.sha256').read_text().split()[0], 'The two volumes need the matching Shift Clock cartridge.'
def data(name):
 return json.loads((HM/(name+'.json')).read_text())
def loadfont(alias,name,i):
 for base in (Path('/System/Library/Fonts'),Path('/System/Library/Fonts/Supplemental')):
  f=base/(name+'.ttc')
  if f.exists():
   fm.registerFont(TTFont(alias,str(f),subfontIndex=i))
   return
 raise FileNotFoundError(name)
for n,k,i in [('Rom','Iowan Old Style',0),('Black','Iowan Old Style',4),('Ser','Iowan Old Style',1),('It','Iowan Old Style',2),('Title','Iowan Old Style',6),('Face','Bodoni 72',2),('FaceI','Bodoni 72',1),('Text','Athelas',0),('TextB','Athelas',3),('TextI','Athelas',1),('Mast','Hoefler Text',1),('Bsk','Baskerville',4),('BskI','Baskerville',2),('Sans','Avenir Next',5),('Bold','Avenir Next',0),('Demi','Avenir Next',2),('Con','Avenir Next Condensed',2),('ConB','Avenir Next Condensed',0),('Clar','SuperClarendon',5),('Mono','Menlo',0)]:loadfont(n,k,i)
W,T=648,864
L=44;R=W-L;M=W/2;U=R-L
COL=(U-24)/2
INK='201727';DEEP='150f21';NIGHT='100820';VIOLET='38223e';PURPLE='301b33';PAPER='faf4e5';BONE='fff8e8';PARCH='eee3ce'
TYPE='2d2027';BRASS='b38953';GOLD='eab56e';CREAM='ffe7ad';CHALK='fff4d8';FADE='ceb393';MUTED='705758';FAINT='c5af90';RUST='943e2c';WINE='803746';PINE='155455';MINT='96eaca'
def hx(s):return colors.HexColor('#'+s)
def mix(a,b,x):return ''.join('%02x'%round(int(a[k:k+2],16)*(1-x)+int(b[k:k+2],16)*x) for k in (0,2,4))
def clean(s):
 s=str(s).replace('\u00ad','').replace('\u2011','-').replace('\u2010','-').replace('\u00a0',' ').replace('–','-').replace('…','...').replace(chr(96),'')
 return re.sub(r"(?<=[a-zA-Z])'(?=[a-zA-Z ])","’",s)
def shape(s):return clean(s).replace(' > ','  ›  ').replace('→','›')
@lru_cache(130000)
def sw(s,f,z):return stringWidth(s,f,z)
def width(s,f,z,tracking=0):return sw(clean(s),f,z)+max(0,len(clean(s))-1)*tracking
@lru_cache(25000)
def wrap(s,f,z,w,balanced=True):
 s=clean(s)
 if '\n' in s:return sum((wrap(q,f,z,w,balanced) for q in s.split('\n')),[])
 if not s:return ['']
 words=s.split();sep=sw(' ',f,z);lens=[sw(g,f,z) for g in words];n=len(words)
 cost=[1e12]*n+[0];nxt=[0]*n
 for i in range(n-1,-1,-1):
  wid=0
  for j in range(i,n):
   wid+=lens[j]+(sep if j>i else 0)
   if wid>w+.001 and j>i:break
   last=j==n-1
   bad=(max(w-wid,0)/max(1,w))**2
   if not balanced:bad*=.04
   if last:bad=0 if i==0 else (.130 if wid<min(w*.19,45) and n>4 and balanced else 0)
   if not last and balanced and words[j] in ('a','the','A','an','to','of','at','in','&','[i]','+','$','×'):bad+=.015
   if not last and balanced and re.fullmatch(r'[\d]+',words[j]) and words[j+1].startswith(('shift','tick','sack','in','ore','XP','HP','day','rank','vote')):bad+=.032
   cc=1+bad+cost[j+1]
   if cc<=cost[i]:cost[i]=cc;nxt[i]=j+1
 lines=[];i=0
 while i<n:
  j=nxt[i];assert j>i
  lines.append(' '.join(words[i:j]));i=j
 return lines
def ph(s,f,z,w,lead,balanced=True):return len(wrap(s,f,z,w,balanced))*lead
def seq(a,b,step=.25):
 z=a
 while z>=b-.0001:yield round(z,3);z-=step
def roman(i):
 out=''
 for n,c in [(100,'C'),(90,'XC'),(50,'L'),(40,'XL'),(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')]:
  out+=c*(i//n);i%=n
 return out
@lru_cache(2000)
def picpath(k):
 if isinstance(k,Path):return k
 if k.startswith('@'):return HM/'art'/(k[1:]+'.png')
 if k.startswith('#'):return WEB/(k[1:]+'.png')
 if k.startswith('%'):return HM/'works'/(k[1:]+'.ppm')
 if k.startswith('+'):return H/(k[1:]+'.png')
 for root in (HM,HM/'scenes'):
  p=root/(k+'.png')
  if p.exists():return p
 raise ValueError('Missing image '+k)
@lru_cache(2800)
def dims(k):
 with Image.open(picpath(k))as im:return im.size
@lru_cache(2800)
def digest(k):
 with Image.open(picpath(k)) as im:return hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()
marks=data('art/marks')
# Repeat integer pixels at print resolution for PDF readers that smooth tiny objects.
class PixelPlate(ImageReader):
 def __init__(self,p,s):
  super().__init__(str(p));self.s=s;self._D=super().getSize();self._dataA=None;self.mode="RGB"
 def getSize(self):return tuple(a*self.s for a in self._D)
 def getRGBData(self):
  if hasattr(self,'_big'):return self._big
  d=self._image.convert("RGB").tobytes()
  n=self.s;w,h=self._D
  if n==1:self._big=d;return d
  groups=[d[k:k+3]*n for k in range(0,len(d),3)]
  self._big=b''.join(b''.join(groups[k:k+w])*n for k in range(0,len(groups),w))
  return self._big
@lru_cache(40)
def pixelreader(k,n):return PixelPlate(picpath(k),n)
class Printer:
 def __init__(self,pages,path,title='Undertaking • The House of Hours | Player’s Guide',draft=False):
  self.pages=pages;self.path=path;self.draft=draft
  self.c=c=canvas.Canvas(str(path),pagesize=(W,T),pageCompression=1,pdfVersion=(1,6),invariant=1,initialFontName='Text')
  c.setTitle(title);c.setAuthor('Undertaking • House of Hours')
  c.setSubject('An illustrated field guide to the cartridge, the city, the House, the Old Gods and the playable journal.')
  c.setKeywords('Undertaking, House of Hours, Saint Orra, strategy guide, walkthrough, equipment, patents, cases, endings, 51A7, '+ROM[:8])
  c.setViewerPreference('DisplayDocTitle','true')
  self.map={p['id']:n for n,p in enumerate(pages,1)}
  assert len(pages)==len(self.map)
  self.errors=[];self.stats=[];self.pics=defaultdict(list);self.tex=defaultdict(list);self.links=[];self.missing=set();self.tables={};self.uses=defaultdict(set)
 def fail(self,*what):self.errors.append([self.n,self.pid,*what])
 def start(self,pg,idx,level=1,outline=True,bg=PAPER):
  self.p=pg;self.n=idx;self.pid=pg['id'];self.acc=pg.get('colour',WINE);self.c.bookmarkPage(self.pid)
  if outline:self.c.addOutlineEntry(clean(pg.get('booktitle',pg['title'])),self.pid,level,closed=level==0)
  self.rect(0,0,W,T,bg)
 def finish(self):self.c.showPage()
 def save(self):
  self.c.save()
  self.statsfile={'pages':[{'n':n,'id':p['id'],'title':p['title'],'chapter':p.get('sec','')}for n,p in enumerate(self.pages,1)],'errors':self.errors,'stats':self.stats,'pictures':self.pics,'links':self.links,'text':self.tex,'tables':self.tables,'missing':list(self.missing)}
  self.path.with_suffix('.json').write_text(json.dumps(self.statsfile,ensure_ascii=False))
  print('PAGES',len(self.pages),'ELEMENTS',sum(map(len,self.tex.values())),'PICTURES',sum(map(len,self.pics.values())),'DISTINCT',len(set(x[0] for v in self.pics.values()for x in v)),'LINKS',len(self.links),'WARNINGS',len(self.errors),'MISSING',len(self.missing))
  for x in self.errors[:20]:print(x)
 def num(self,pid):
  if pid in self.map:return self.map[pid]
  if not self.draft:self.missing.add(pid)
  return 0
 def link(self,x,t,w,h,pid,desc=''):
  if not self.num(pid):return
  if not 0<=x<=W-w+.1 or not 0<=t<=T-h+.1:self.fail('unbounded link',x,t,w,h)
  self.c.linkRect(desc or self.pages[self.num(pid)-1]['title'],pid,Rect=(x,T-t-h,x+w,T-t),relative=0,thickness=0)
  self.links.append((self.pid,pid,round(x,1),round(t,1),round(w,1),round(h,1)))
 def rect(self,x,t,w,h,fill=None,stroke=None,lw=.65):
  if fill:self.c.setFillColor(hx(fill))
  if stroke:self.c.setStrokeColor(hx(stroke));self.c.setLineWidth(lw)
  self.c.rect(x,T-t-h,w,h,fill=bool(fill),stroke=bool(stroke))
 def poly(self,pts,fill=None,stroke=None,lw=.55,closed=True):
  c=self.c;p=c.beginPath()
  for i,(x,t)in enumerate(pts):(p.lineTo if i else p.moveTo)(x,T-t)
  if closed:p.close()
  if fill:c.setFillColor(hx(fill))
  if stroke:c.setStrokeColor(hx(stroke));c.setLineWidth(lw)
  c.drawPath(p,fill=bool(fill),stroke=bool(stroke))
 def line(self,x,t,u,v,col=BRASS,lw=.6,dash=None):
  c=self.c;c.setStrokeColor(hx(col));c.setLineWidth(lw)
  if dash:c.setDash(dash)
  c.line(x,T-t,u,T-v)
  if dash:c.setDash()
 def ellipse(self,x,t,rx,ry,fill=None,stroke=None,lw=.6):
  c=self.c
  if fill:c.setFillColor(hx(fill))
  if stroke:c.setStrokeColor(hx(stroke));c.setLineWidth(lw)
  c.ellipse(x-rx,T-t-ry,x+rx,T-t+ry,stroke=bool(stroke),fill=bool(fill))
 def dot(self,x,t,r,col=BRASS,stroke=None,lw=.55):self.ellipse(x,t,r,r,col,stroke,lw)
 def diamond(self,x,t,r=3,fill=BRASS,stroke=None,lw=.6,ratio=1):
  self.poly([(x,t-r),(x+r*ratio,t),(x,t+r),(x-r*ratio,t)],fill,stroke,lw)
 def rule(self,x,t,u,col=BRASS,tips=True):
  self.line(x,t,u,t,col,.65)
  if tips:self.diamond(x,t,2.4,col);self.diamond(u,t,2.4,col)
 def text(self,s,x,y,f='Text',z=13,col=INK,a='l',maxw=None,sp=0,fit=False,track=True):
  s=clean(s)
  if not s:return 0
  wid=width(s,f,z,sp)
  if maxw and wid>maxw+.01:
   if fit:z*=(maxw-(len(s)-1)*sp)/(wid-(len(s)-1)*sp);wid=width(s,f,z,sp)
   else:self.fail('long',s[:75],round(wid,2),round(maxw,2),round(y,2))
  x=x-({'l':0,'c':.5,'r':1}[a])*wid
  if track:
   for ch in s:
    if ord(ch) not in fm.getFont(f).face.charWidths:self.fail('glyph',ch,f)
   if x<-.1 or x+wid>W+.1 or y>T or y<0:self.fail('edge',s,round(x,1),round(y,1))
   self.tex[self.pid].append((s,f,round(z,2),round(x,2),round(y,2),round(wid,2)))
  c=self.c;o=c.beginText(x,T-y);o.setFillColor(hx(col));o.setFont(f,z);o.setCharSpace(sp);o.textOut(s);o.setCharSpace(0);c.drawText(o)
  return wid
 def cap(self,s,x,y,z=9.25,col=None,a='l',maxw=None,sp=1.2,f='Bold'):
  return self.text(s.upper(),x,y,f,z,col or self.acc,a,maxw,sp,True)
 def para(self,s,x,t,w,f='Text',z=13.5,lead=16.5,col=TYPE,a='l',bal=True):
  lines=wrap(s,f,z,w,bal)
  for i,line in enumerate(lines):self.text(line,x+w*dict(l=0,c=.5,r=1)[a],t+z*.82+i*lead,f,z,col,a,w)
  return t+lead*len(lines)
 def pic(self,k,x,t,w,h=None,link=None):
  iw,ih=dims(k)
  if h is None:h=w*ih/iw
  if abs(iw/ih-w/h)>.04:self.fail('ratio',k)
  if x<-.1 or x+w>W+.1 or t<-.1 or t+h>T+.1:self.fail('picture edge',k)
  if isinstance(k,str)and(k.startswith('#') or iw>320):self.c.drawImage(ImageReader(str(picpath(k))),x,T-t-h,w,h)
  else:
   scale=1 if self.draft else (max(2,min(12,int(w/iw*2.2+.9))) if iw<110 else (4 if w>=240 else 3))
   self.c.drawImage(pixelreader(k,scale),x,T-t-h,w,h)
  if link:self.link(x,t,w,h,link)
  self.pics[self.pid].append((str(k),round(x,2),round(t,2),round(w,2),round(h,2)))
  return t+h
 def frame(self,k,x,t,w,pad=4,link=None,tint=None):
  iw,ih=dims(k);h=w*ih/iw
  self.rect(x-pad,t-pad,w+2*pad,h+2*pad,tint or DEEP)
  self.rect(x-pad+1.25,t-pad+1.25,w+2*pad-2.5,h+2*pad-2.5,None,BRASS,.6)
  self.pic(k,x,t,w,h,link)
  return t+h
 def mark(self,idx,x,t,w,col=None):
  cell=w/8
  for j,line in enumerate(marks[idx]):
   for i in range(8):
    if 128>>i & line:self.rect(x+cell*i,t+cell*j,cell+.025,cell+.025,col or self.acc)
 def eye(self,x,t,r,col=GOLD,cut=None):
  self.diamond(x,t,r*.55,None,col,max(.5,r*.083),1.8)
  self.dot(x,t,r*.29,col);self.dot(x,t,r*.145,cut or DEEP)
  for s in [-1,1]:
   self.line(x,t+r*.63*s,x,t+r*.85*s,col,max(.5,r*.06))
   self.diamond(x,t+r*.96*s,r*.10,col)
 def watch(self,x,t,r,base=DEEP,col=GOLD,dim=BRASS,hour=1):
  for part,c,stroke in ((1,col,1.0),(.94,dim,.4),(.79,dim,.5)):
   self.dot(x,t,r*part,base if part==1 else None,c,stroke)
  for j in range(60 if r>30 else 12):
   a=2*math.pi*j/(60 if r>30 else 12);u,v=math.sin(a),-math.cos(a);big=r<=30 or j%5==0
   self.line(x+.8*r*u,t+.8*r*v,x+(.97 if big else .89)*r*u,t+(.97 if big else .89)*r*v,col if big else dim,1.1 if big else .5)
  self.line(x,t-r*.68,x,t,col,1.3);a=math.pi/6*hour;self.line(x,t,x+r*math.sin(a)*.54,t-r*math.cos(a)*.54,col,1.7)
  self.dot(x,t,r*.093,col)
 def seal(self,x,t,r,base=DEEP,col=GOLD):
  pts=[]
  for i in range(112):
   z=r*(1 if i%4 in (0,1) else .937)
   pts.append((x+z*math.cos(2*math.pi*i/112),t+z*math.sin(2*math.pi*i/112)))
  self.poly(pts,base,col,.65)
  self.dot(x,t,r*.85,None,col,.9);self.dot(x,t,r*.77,None,col,.35)
  self.eye(x,t,.62*r,col,base)
 def divider(self,x,t,span=104,col=BRASS):
  for s in (-1,1):
   self.line(x+s*9,t,x+s*span*.5,t,col,.65)
   self.diamond(x+s*span*.5,t,1.75,col)
   self.diamond(x+s*12,t,2.3,col)
  self.diamond(x,t,4,None,col,.8,1.28);self.dot(x,t,.9,col)
 def border(self,pad=22,col=BRASS,second=True):
  for off,lw in [(0,1.12),(3,.42),(7,.45)][:3 if second else 2]:
   a=pad+off;b=pad+off;q=W-a;r=T-b;d=14-off/2
   self.poly([(a+d,b),(q-d,b),(q,b+d),(q,r-d),(q-d,r),(a,r-d),(a,b+d)],None,col,lw)
  for x in [pad+4,W-pad-4]:
   for t in [pad+4,T-pad-4]:
    self.diamond(x,t,4,col);self.dot(x,t,1.2,DEEP)
 def header(self,sub=None):
  p=self.p;col=self.acc
  self.diamond(L+4,30,4.1,col)
  self.cap((p.get('rn','')+'    '+p.get('section','Undertaking')).strip(),L+16,33.2,9.3,col,maxw=302,sp=1.35)
  self.link(L,17,324,24,p.get('chap','contents'))
  self.cap(sub or p.get('sub','House of Hours'),R,33.2,9.1,MUTED,'r',218,1.0,'Demi')
  self.line(L,45,R,45,BRASS,.68)
 def footer(self,dark=False,own=None):
  col=GOLD if dark else self.acc;sub=FADE if dark else MUTED
  self.line(L,816,R,816,BRASS,.62)
  self.text('%03d'%self.n,L,841,'Ser',15.8,col)
  self.line(L+40,827,L+40,841,BRASS,.6)
  self.cap('Contents',L+53,838,8.8,sub,sp=1);self.link(L+44,820,78,33,'contents')
  self.cap('Index',L+140,838,8.8,sub,sp=1);self.link(L+129,820,61,33,'index')
  self.diamond(L+126,834.5,1.9,BRASS)
  if own is None:own=self.p.get('next')
  if own and self.num(own[0]):
   target,label=own
   self.cap(label,R-38,838,8.7,col,'r',284,1.05)
   self.link(R-326,820,294,33,target)
  else:
   self.cap('Screen finder',R-38,838,8.7,col,'r',180,1.05);self.link(R-182,820,151,33,'chap-finder')
  for j,offset in [(-1,19),(1,0)]:
   x=R-offset-2;self.poly([(x-2.2*j,831.1),(x+1.4*j,834.6),(x-2.2*j,838.1)],None,col,1.1,False)
   if 0<self.n+j<=len(self.pages):self.link(x-9,820,18,33,self.pages[self.n+j-1]['id'])
 def heading(self,p=None,extra=None):
  p=p or self.p;self.header(extra)
  self.text(p['title'],L,91,'Black',34,INK,maxw=U,fit=True)
  y=self.para(p['deck'],L,104,U,'It',14.8,18.3,MUTED)
  if p.get('route'):
   self.diamond(L+3.5,y+12.2,3.8,self.acc)
   self.text(shape(p['route']),L+16,y+16,'Demi',11.7,self.acc,maxw=U-16,fit=True)
   y+=22
  return y
 def note(self,s,top=750,bottom=802,label='Field note'):
  c=self.acc
  self.rect(L,top,U,bottom-top,mix(PAPER,c,.068))
  self.rect(L,top,2.45,bottom-top,c)
  self.cap(label,L+14,(top+bottom)/2+3.6,9.5,c,'l',87,1.05)
  self.line(L+108,top+9,L+108,bottom-9,mix(c,PAPER,.54),.5)
  for sz in seq(12.7,9.8,.16):
   lead=sz*1.14
   h=ph(s,'Text',sz,U-137,lead)
   if h<=(bottom-top)-10:break
  if h>bottom-top-8:self.fail('note',s,h)
  self.para(s,L+122,(top+bottom-h)/2+1,U-137,'Text',sz,lead,INK)
 def jump(self,label,pid,x,t,w,font='Demi',size=12,colour=None):
  col=colour or self.acc;n=self.num(pid)
  wid=self.text(label,x,t+size*.88,font,size,INK,'l',w-46,fit=True)
  self.line(x+wid+8,t+size*.72,x+w-32,t+size*.72,FAINT,.5,[1.4,2.3])
  self.text('%03d'%n,x+w,t+size*.88,'Ser',size,col,'r')
  self.link(x,t-1,w,size+6,pid)
