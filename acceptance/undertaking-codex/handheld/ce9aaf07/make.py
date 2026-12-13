from pathlib import Path
from hashlib import sha256
from html import escape
from base64 import b64encode
from itertools import groupby
import json
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
base=Path("acceptance/undertaking-survey/release/ce9aaf07")
output=Path(__file__).with_name('Chromatic-Check-ce9aaf07.html')
player=Path('mine/campaign/player.html').read_text()
validator=player[player.index('function checksum(data,sum)'):player.index('// Opening a file is a trial.')]
def b64(p):
    return b64encode(p.read_bytes()).decode()
def hashfile(p):
    return sha256(p.read_bytes()).hexdigest()
def picture(p,alt):
    return '<img alt="'+escape(alt)+'" width="160" height="144" src="data:image/png;base64,'+b64(p)+'">'
def keys(seq):
    arr=[]
    for k,g in groupby(seq):
        count=len(list(g))
        arr.append(k.title()+(' ×'+str(count) if count>1 else ''))
    return ' · '.join(arr)
rom=hashfile(base/'undertaking.gbc')
assert rom == 'ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68'
volatile=hashfile(base/'undertaking-volatile.gbc')
intro=[
('junction','The missing link','A · A · Select · Up ×4 · A · Right ×2 · A · Right',
'Compare $35 direct with $20 via Dove Relay. A traces the line. Change legs with the pad. A+B changes scale. B returns to the comparison. Down, A opens the cheaper petition. A signs or B leaves it unsigned.',
'quick/junction/comparison','route/bridge/proposed-second','The two quotes','Train at the second leg'),
('lamps','Council by gaslight','A · A · Left ×6 · Up ×3 · A · Down · A',
'Plan an approach from Glassworks to C1. Press Down, A to mark the next deed and A+B for the full chain. B, Up returns to Inspect. Press A three times, then B for each purchase. Three deeds should cost $31 over three shifts.',
'quick/lamps/approach','approach/route/ribbon-C3','Approach to the last lot','Street plan with pins'),
('pit','Nine Bells','A · A · B · Down ×4 · A+B',
'Watch a moving load as you toggle A+B twice. Leave a purchase unsigned at 3×. Start opens pause. Try Info / Codex, press A then B quickly, and leave with Start. Check cursor, cash, order and scale. The second image is another busy pit at 3×.',
'../visits/journals/pit','screens/sprites/busy-3x','Nine Bells','A working pit')]
sections=[]
def save(slug):
    path=base/'visits/journals'/(slug+'.sav')
    info=json.loads(path.with_suffix('.json').read_text())
    assert info['rom_sha256']==rom and hashfile(path)==info['save_sha256']
    return f'<a href="data:application/octet-stream;base64,{b64(path)}" download="{slug}.sav">↓ {slug}.sav</a>',info
for slug,title,buttons,desc,p1,p2,l1,l2 in intro:
    a,d=save(slug)
    sections.append(f'<section><div class="row"><h2>{title}</h2>{a}</div><span class="small">Deed {d["seed"]} · Shift {d["turn"]}</span><p class="keys">{buttons}</p><div class="pair">{picture(base/"checks"/(p1+".png"),l1)}{picture(base/"checks"/(p2+".png"),l2)}</div><p>{desc}</p><label>What happened?<textarea rows="2" data-label="{title}" placeholder="Buttons, response, anything hard to see"></textarea></label></section>')
extra=[]
for slug in ['freight','rents','surplus','election']:
    a,d=save(slug)
    extra.append(f'<article><div class="row"><h3>{escape(d["title"])}</h3>{a}</div><p class="keys">{keys(d["preview"])}</p><p>{escape(d["goal"])}</p></article>')
template=Path(__file__).with_name('shell.html').read_text()
for token,v in dict(ROM=rom,VOLATILE=volatile,VALIDATOR=validator,ROUTES=''.join(sections),OTHER=''.join(extra)).items():
    assert '[['+token+']]' in template
    template=template.replace('[['+token+']]',v)
output.write_text(template)
member = ZipInfo(output.name, (2026, 12, 13, 0, 0, 0))
member.external_attr = 0o100644 << 16
with ZipFile(output.with_suffix(".zip"), "w") as archive:
    archive.writestr(member, output.read_bytes(), ZIP_DEFLATED, 6)
print(output,output.stat().st_size)
