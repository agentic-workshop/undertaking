"""Bind the account book to real LCD captures, signed ledgers and native trials."""
import argparse
import base64
import csv
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PIT = ROOT.parent / "undertaking-pit-books"
PAD = ROOT / "pad"
ROM = "ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68"
PIT_ROM = "6de07564ae20804f8bd833fcb6365c115cd89cf8a468b8da2c53501bc9b44c74"


def read(path):
    return json.loads(path.read_text())


def table(path):
    return list(csv.DictReader(path.read_text().splitlines()))


def image(file, digest=None):
    data = file.read_bytes()
    assert data[:8] == b'\x89PNG\r\n\x1a\n' and data[16:24] == bytes([0,0,0,160,0,0,0,144])
    assert not digest or hashlib.sha256(data).hexdigest() == digest
    return 'data:image/png;base64,' + base64.b64encode(data).decode()


def city(path):
    folder = PAD / "land" / path
    proof, ledger = read(folder / "proof.json"), table(folder / "ledger.csv")
    assert proof["rom_sha256"] == ROM
    assert proof["initial_save_sha256"] == hashlib.sha256((PAD / "visits/shift-11.sav").read_bytes()).hexdigest()
    base = int(ledger[0]['receipts'])
    points = {}
    for row in ledger:
        shift, cash, clock, deeds, receipts, expenses, ward = (
            int(row[k]) for k in ('shift','cash','clock','deeds','receipts','outlay','ward_receipts'))
        assert receipts-expenses == cash
        # Last settled state at each observed shift. No interpolated orders.
        points[shift] = dict(shift=shift, cash=cash, clock=clock, deeds=deeds,
                             ward=ward, pits=receipts-base-ward)
    last = list(points.values())[-1]
    assert (last['shift'], last['deeds'], last['cash']) == (
        (151,126,1436) if path == 'full' else (80,64,849))
    gallery = []
    for key, title in [
        ('restored','Red Abbey'),('city-arrival','Saint Orra'),('first-workshop','First lease'),
        ('first-deed-quote','First block'),('ward-closure','A shuttered ward'),
        ('natural-wake','The awakening'),('chapel-offer','Ash Chapel'),
        ('chapel-clock-restored','Time bought'),('map-majority','A majority'),
        ('map-before-election','Saint Orra'),('council-votes','Ward support'),
        ('council-bond','Council bond'),('elected','Lord Provost'),('score','The Warden')
    ]:
        if key in proof['captures']:
            frame = proof['captures'][key]
            gallery.append(dict(shift=frame['turn'], title=title, key=key,
                                src=image(folder/(key+'.png'),frame['sha256'])))
    orders = [row for row in ledger if row['action']=='BLOCK']
    return dict(points=list(points.values()), gallery=gallery,
                presses=int(ledger[-1]['inputs']), blocks=len(orders),
                gains=sum(int(r['cash'])>int(r['cash_before']) for r in orders),
                offerings=sum(r['action']=='WARD' for r in ledger))


def mines():
    trace = read(PIT / 'orders/receipt.json')
    assert trace['candidate']['rom_sha256']==PIT_ROM and trace['r8']['rom_sha256']==ROM
    assert trace['r8']==read(PIT/'shifts/receipt.json')['r8']
    frames = []
    for name, title in [
        ('restored','The first seam'),('one-mine','One shift'),('three-orders','Three more shifts'),
        ('mail-unsent-to-warehouse','A report in transit'),('mail-delivered-statement','The next delivery'),
        ('last-sample-statement','Last shipment'),('dry-mine','A dry seam'),('dry-three-statement','Three quiet shifts'),
        ('red-abbey-one-mine','A second mineral')
    ]:
        values = trace['candidate']['checkpoints'][name]['accounts']
        assert values == trace['r8']['checkpoints'][name]['accounts']
        capture = trace['candidate']['route']['captures'][name]
        assert capture['turn'] == values['turn'] and capture['cash'] == values['cash']
        mineral = values['product']
        source = PIT / 'orders/lcd' / (name+'.png')
        if not source.exists():
            source = PIT / 'shifts/candidate' / (name+'.png')
        frames.append(dict(title=title, shift=values['turn'], mineral=mineral, cash=values['cash'],
                           live=values['live_reserve'], signed=values['known']['tick'],
                           reserve=values['known']['stock'], held=values['inventory'][mineral],
                           src=image(source,capture['sha256'])))
    assert [(f['reserve'],f['held']) for f in frames[:3]] == [(46,0),(43,1),(34,4)]
    model = read(ROOT / 'life/results.json')
    assert model['sample_size'] == 256
    life = []
    for name,label in [('east_field','In command'),('east_orra','No steward'),('east_shaw','Shaw'),
                       ('east_shaw_patrol','Shaw and patrols'),('east_shaw_return','Owner returns'),
                       ('deep_shaw_patrol','Deep works with patrols')]:
        row = model['sample'][name]
        life.append([label,row['sold'][1],row['last_ship'][1],row['operating_net'][1],
                     row['officer_deaths'][3],row['return_visits'][3]])
    return dict(frames=frames,life=life,tonic=tonic())


def tonic():
    folder = PIT/'orders/tonic'
    proof = read(folder/'evidence.json')
    assert proof['rom_sha256']==PIT_ROM
    assert proof['source_sha256']==hashlib.sha256((PAD/'visits/shift-22.sav').read_bytes()).hexdigest()
    scenes=[]
    for staffed in (False,True):
        name='staffed' if staffed else 'unstaffed'
        branch=proof['visits'][name]
        journal=folder/('shift-23-staffed.sav' if staffed else 'shift-23.sav')
        assert branch['save_sha256']==hashlib.sha256(journal.read_bytes()).hexdigest()
        moments=[]
        for label in ('before','after-one','after-three'):
            sample=branch['observations'][label]
            a=sample['accounts']
            made=a['tonic']+a['tonic_in_letter']+a['tonic_pending']
            assert a['ore_at_drills']==0 and a['salt']==a['ichor']==5-made
            assert made==((a['turn']-23) if staffed else 0)
            key='restored' if label=='before' else label
            shot=branch['run']['captures'][key]
            assert shot['turn']==a['turn'] and shot['cash']==a['cash']
            moments.append(dict(title='Miss Finch' if staffed else 'Post vacant',
                                shift=a['turn'],held=a['ichor'],salt=a['salt'],cash=a['cash'],
                                made=made,stored=a['tonic'],mail=a['tonic_in_letter'],
                                waiting=a['tonic_pending'],receipt=sample.get('receipt',''),
                                src=image(folder/name/(key+'.png'),shot['sha256'])))
        assert [m['shift'] for m in moments]==[23,24,27]
        scenes.append(moments)
    return scenes


def investment():
    data = read(ROOT / 'returns/results.json')
    assert data['seeds'] == 65536 and data['checkpoints']==2162688
    ref = table(ROOT / 'returns/reference.csv')
    labels = {'bare_wait':'Bare pit', 'bare_work':'Bare pit and wages','one_wait':'One developed pit',
              'one_work':'One pit and wages','two_wait':'Two developed pits','two_work':'Two pits and wages',
              'property':'Property','property_maintained':'Serviced property','rail':'Rail to town',
              'glass':'Glassworks','glass_maintained':'Serviced Glassworks'}
    choices = {}
    for key, title in labels.items():
        values = {'all':{}}
        for t, sample in data['strategies'][key].items():
            metrics = sample['metrics']
            values['all'][t] = [metrics[k]['median'] for k in ('house_cash','orders','note_due')]
            values['all'][t] += [sample['probe'].get('ok',0)]
        for record in ref:
            if record['policy'] == key:
                values.setdefault(record['seed'],{})[record['shift']] = [
                    *[int(record[k]) for k in ('house_cash','orders','note_due')], int(record['probe_status']=='ok')]
        choices[title] = values
    two_pits = choices['Two developed pits']['all']['24']
    assert (two_pits[0],two_pits[3]) == (379,62936)
    return choices


def trials():
    mine = {r['plan']:r for r in table(ROOT/'trials/summary.csv')}
    gallery = []
    for key,title in [('baseline','West seam'),('longer','Longer seams'),('officer','Officer extension'),
                      ('combined','Combined'),('combined_early','Earlier approval'),
                      ('combined_service','One service visit')]:
        row=mine[key]
        gallery.append([title,*[float(row[k]) for k in ('median_sold_at_8','median_last_ship','median_net',
                                                      'orders','total_officer_loss')]])
    rows=read(ROOT/'chapel/results.json')['groups']
    chapel=[]
    for key,percent,title in [('none',100,'No offerings'),('repeat',100,'Repeat offerings'),
                              ('two',100,'Two offerings'),('escalating',100,'Rising Tonic cost'),
                              ('repeat',75,'75% of rents'),('repeat',50,'Half of rents')]:
        row,=[r for r in rows if r['group']=='sample' and r['policy']==key
              and r['rent_percent']==percent and not r['gift']]
        assert row['runs']==1024
        chapel.append([title,row['median']['owned'],row['warden'],row['full_and_warden']])
    market=[]
    for name, title in [('r8','Flat bid'),('bands_8','Bands of 8'),('bands_4','Bands of 4'),
                        ('raw_4_made_16','4 raw, 16 finished')]:
        stats=read(ROOT/'market/results.json')['results'][name]
        spot=stats['spot_checks'][0]
        assert spot['sold']==21 and spot['before']==323
        market.append([title,spot['proceeds'],spot['after'],
                       *[stats['campaigns'][k]['cash_42'] for k in ('liquidate','maker','wage')]])
    return dict(gallery=gallery,chapel=chapel,market=market)


def document():
    template=(HERE/'sheet.html').read_text()
    ledger=read(PAD/'ledger.json')
    assert ledger['rom']==ROM
    shots=re.findall(r"shot\('([a-z-]+)','[^']+',(\d+)\)",template)
    assert len(shots)==template.count("shot('")
    for key, shift in shots:
        assert ledger['checkpoints'][key].get('shift',0)==int(shift), key
    frames=sorted({key for key,_ in shots})
    data = dict(city=[city('full'),city('no-chapel')], mines=mines(),
                investment=investment(), trials=trials(),
                photos={k:image(PAD/'lcd'/f'{k}.png') for k in frames})
    assert template.count('/*DATA*/')==1
    return template.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':')))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    out=HERE/'Accounts.html'
    payload=document().encode()
    if args.check:
        assert out.read_bytes()==payload
    else:
        out.write_bytes(payload)
    print(len(payload),'bytes',hashlib.sha256(payload).hexdigest())
