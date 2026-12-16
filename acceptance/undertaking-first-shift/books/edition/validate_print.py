from press import *
import pymupdf as fitz
from pypdf import PdfReader
from PIL import Image
from collections import Counter
from itertools import combinations
def check(name):
 path=OUT/(name+'.pdf')
 pdf=fitz.open(path)
 d=json.loads(path.with_suffix('.json').read_text())
 assert not d['errors'] and not d['missing']
 assert len(d['pages'])==len(pdf)
 by={v['id']:v['n']-1 for v in d['pages']}
 annotations=Counter((by[v[0]],by[v[1]])for v in d['links'])
 viewed=Counter();spans=0;words=0;imgnum=0;messages=[];risks=[]
 fonts=set();nlig=0
 for i,p in enumerate(pdf):
  links=p.get_links();txt=p.get_text('text');words+=len(txt.split());imgnum+=len(p.get_image_info())
  assert len(txt)>24 and links,(i,p)
  assert '\ufffd' not in txt,(i,'unicode')
  assert abs(p.rect.width-W)<.01 and abs(p.rect.height-T)<.01
  for x in links:
   assert x['kind']==fitz.LINK_GOTO and 0<=x['page']<len(pdf),(i,x)
   assert p.rect.contains(x['from']),(i,x)
   viewed[(i,x['page'])]+=1
  for a,b in combinations(links,2):
   if a['page']==b['page']:continue
   r=a['from']&b['from']
   if not r.is_empty and r.get_area()>min(a['from'].get_area(),b['from'].get_area())*.04:messages.append((i+1,'link overlap',a['page']+1,b['page']+1,round(r.get_area())))
  for item in p.get_fonts():
   fonts.add((item[0],item[3]))
  for block in p.get_text("dict",flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)['blocks']:
   if block['type']:continue
   for line in block['lines']:
    for span in line['spans']:
     spans+=1
     if not p.rect.contains(fitz.Rect(span['bbox'])):messages.append((i+1,'clipped',span['text']))
  # Strict validation of the compositor's baseline positions and reserved image space.
  k=d['pages'][i]['id'];ts=d['text'].get(k,[]);ps=d['pictures'].get(k,[])
  for a,b in combinations(ts,2):
   if a[0]==b[0]:continue
   overlap=min(a[3]+a[5],b[3]+b[5])-max(a[3],b[3])
   if overlap>1.25 and abs(a[4]-b[4])<min(a[2],b[2])*.73:
    risks.append((i+1,'text',a[0],b[0]))
  for v in ts:
   for pic in ps:
    if min(v[3]+v[5],pic[1]+pic[3])-max(v[3],pic[1])>3 and pic[2]+1.8<v[4]<pic[2]+pic[4]+.3:risks.append((i+1,'over image',v[0],pic[0]))
  raster=p.get_pixmap(matrix=fitz.Matrix(.50,.50),alpha=False,colorspace=fitz.csGRAY)
  assert len(set(raster.samples))>45,(i,'blank page')
 assert annotations==viewed,(annotations-viewed,viewed-annotations)
 missing_fonts=[v for v in fonts if len(pdf.extract_font(v[0])[-1])==0]
 toc=pdf.get_toc()
 for lv,title,n in toc:assert 1<=n<=len(pdf)
 p=PdfReader(str(path),strict=True);assert len(p.pages)==len(pdf)
 print(f'{path.name} • {len(pdf)} complete pages, {len(toc)} bookmarks, {sum(viewed.values())} links, {words} words, {imgnum} image placements, {len(fonts)} fonts. Not embedded: {missing_fonts}')
 print('messages',len(messages),messages[:14]); print('Candidate overlaps',len(risks),risks[:12])
 (OUT/(name+'-check.json')).write_text(json.dumps(dict(pages=len(pdf),outline=len(toc),links=sum(viewed.values()),words=words,illustrations=imgnum,fonts=len(fonts),missing_fonts=missing_fonts,warnings=messages,candidates=risks,sha256=hashlib.sha256(path.read_bytes()).hexdigest()),ensure_ascii=False,indent=1))
if __name__=='__main__':check(sys.argv[1])
