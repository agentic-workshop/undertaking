"""Build the offline field book from the R8 C model exports."""
import argparse
from base64 import b64encode
from contextlib import ExitStack
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

BASE = Path(__file__).resolve().parent
SEEDS = 65536
WIDTH = 339
RAIL = 'direct best via changes saved relay abbey road trip'.split()
CITY = 'base goal steps cost rent altcost altrent support altsupport offices altoffices income altincome'.split()
SETS = ['path','prices','altpath','altprices']
METRICS = RAIL + CITY + ['risk','done','altdone'] + [s+str(i) for s in SETS for i in range(7)]

def pack(args):
    maps = args.maps.read_bytes()
    assert len(maps)==WIDTH*SEEDS
    summary = bytearray()
    special = {}
    extra = []
    saving = []
    office = 0
    direct = 0
    reach = 0
    with ExitStack() as scope:
        readers = []
        for source in (args.rail, args.city, args.risk):
            op = gzip.open if source.suffix=='.gz' else open
            readers.append(csv.DictReader(scope.enter_context(op(source,'rt'))))
        for seed,(train, town, risk) in enumerate(zip(*readers,strict=True)):
            assert seed==int(train['seed'])==int(town['seed'])==int(risk['seed'])
            numbers = [int(train[k]) for k in RAIL] + [int(town[k]) for k in CITY]
            numbers += [{'ok':0,'cash':1,'support':2}[risk['status']],int(risk['done']),int(risk['altdone'])]
            for key in SETS:
                lots = list(map(int,town[key].split('.')))
                assert len(lots)==int(town['steps'])<=7
                if 'prices' in key:
                    assert sum(lots)==int(town['altcost' if key.startswith('alt') else 'cost'])
                numbers.extend(lots+[255]*(7-len(lots)))
            assert len(numbers)==len(METRICS)
            summary.extend(numbers)
            assert town['rent']==town['altrent'] and town['support']==town['altsupport']
            assert maps[seed*WIDTH+int(town['base'])]==11
            via = int(train['via'])
            special.setdefault(str(via),seed)
            if risk['status']!='ok':
                special.setdefault(risk['status'],seed)
            extra.append(int(town['cost'])-int(town['altcost']))
            saving.append(int(train['saved']))
            direct += int(train['direct'])<=int(train['abbey'])
            office += int(town['offices'])>int(town['altoffices'])
            reach += town['goal'] in town['altpath'].split('.')
            if int(town['offices'])>int(town['altoffices']):
                special.setdefault('office',seed)
    assert len(saving)==SEEDS
    special.update(widest=saving.index(max(saving)), premium=extra.index(max(extra)), bargain=extra.index(min(extra)))
    report=dict(columns=METRICS, special=special, count=SEEDS, without_relay=direct,
                reach=reach, office=office, med_extra=median(extra), med_saving=median(saving))
    # Group the same measurement across the full population so repeated
    # terrain symbols and the padding at the end of short paths compress.
    raw=b''.join(summary[i::len(METRICS)] for i in range(len(METRICS)))
    raw+=b''.join(maps[i::WIDTH] for i in range(WIDTH))
    report['unpacked_bytes']=len(raw)
    report['data_sha256']=sha256(raw).hexdigest()
    payload=b64encode(gzip.compress(raw,compresslevel=5,mtime=0)).decode()
    template=(BASE/'field.template.html').read_text()
    assert template.count('[[DATA]]')==template.count('[[REPORT]]')==1
    args.out.write_text(template.replace('[[DATA]]',payload).replace('[[REPORT]]',json.dumps(report,separators=(',',':'))))
    print(json.dumps(report | {'bytes':args.out.stat().st_size,'columns':len(METRICS)}))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--maps',type=Path,required=True)
    parser.add_argument('--rail',type=Path,default=BASE/'rail/seedrail.csv.gz')
    parser.add_argument('--city',type=Path,default=BASE/'city/control.csv.gz')
    parser.add_argument('--risk',type=Path,default=BASE/'city/stress.csv.gz')
    parser.add_argument('--out',type=Path,required=True)
    pack(parser.parse_args())
