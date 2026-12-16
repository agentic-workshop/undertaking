#!/usr/bin/env python3
"""Compare 49 rendered cabinet cards, seven living gallery plates and all 48 personnel journeys."""
from pathlib import Path
from importlib import util
from importlib.metadata import version
import argparse, json, os, sys, subprocess, hashlib
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OLD=ROOT/'acceptance/undertaking-first-shift'
os.environ['UNDERTAKING_HOURS']='1'
os.environ.pop('UNDERTAKING_TRIAL',None)
sys.path[:0]=[str(ROOT/'mine/campaign'), str(ROOT/'mine/tools/replay')]
from playtest import Run, E, TABLE, SIZE, digest
spec=util.spec_from_file_location('careers',OLD/'portraits/recheck.py')
visits=util.module_from_spec(spec)
spec.loader.exec_module(visits)
visits.Run, visits.E, visits.TABLE, visits.SIZE = Run,E,TABLE,SIZE
def sha(b): return hashlib.sha256(b).hexdigest()

def clock(game):
    turn=game.r('turn')
    hours=game.s['_realm']+TABLE['Realm']['hours'][0]
    q=game.read('Hours',hours,'quarter')
    return turn,q

def clock_pixels(game):
    turn,q=clock(game)
    plate=[row[:] for row in index['faces'][q]]
    text=str(turn)
    for j,k in enumerate(text):
        for y,line in enumerate(index['numerals'][int(k)]):
            for x in range(3):
                if line & (4 >> x):
                    plate[17+y][12-2*len(text)+4*j+x]=3
    return [bytes(c for v in row for c in index['ink'][v]) for row in plate]

def visible(game,height):
    pixels=game.p.screen.image.convert('RGB').crop((0,0,160,height)).tobytes()
    expected=clock_pixels(game)
    for row in range(3):
        at=0x9c00+32*row+17
        assert game.m[0,at:at+3]==list(range(78+row*3,81+row*3))
        assert game.m[1,at:at+3]==[136]*3
    for y,seq in enumerate(expected):
        p=(160*y+136)*3
        assert pixels[p:p+72]==seq,(game.page,y,clock(game))
    return outside(pixels)

def outside(rgb):
    return b''.join(rgb[n:n+408] for n in range(0,160*24*3,480))+rgb[160*24*3:]

def card(game,label,id,title=None,duty=None):
    game.check()
    assert game.u('start')==5
    assert game.m[0xff40]&0x70==0x60 and game.m[0xff4a]==0 and game.m[0xff4b]==7
    for row in range(18):
        address=0x9c00 + 32*row
        cells=17 if row<3 else 20
        start=20*row if row<5 else 20*row+28 if row<10 else 96+20*(row-10)
        assert game.m[0,address:address+cells]==list(range(start,start+cells))
        assert [v&8 for v in game.m[1,address:address+cells]]==[8 if row>=10 else 0]*cells
    assert all(5<=game.u('row',i)<17 for i in range(game.u('choices')))
    if title is not None: assert game.lines()[5].strip()==title, game.dump()
    if duty is not None: assert duty in game.lines()[6],game.dump()
    actual=visible(game,40)
    assert actual==refs[id], (label,id,game.dump())
    counts[id]+=1
    record=visits.show(game,label)
    record.update(portrait_id=id,art_sha256=sha(actual))
    return record

def painted(game,id):
    assert game.u('start')==10
    rgb=visible(game,80)
    assert rgb in plates[id],(id,game.dump(),sha(rgb))
    return sha(rgb)

def gallery(args,seed,people):
    run=Run(args.out/'gallery',rom=args.rom,ram=seed)
    proof=[]
    try:
        run.resume(2)
        run.desk()
        run.nav('CANDIDATES')
        run.tab(3)
        assert run.u('leaves')==7
        stamp=clock(run),run.r('cash')
        for i in range(7):
            run.leaf(i)
            name=people[i]['name']
            assert name==run.lines()[11].strip() and '[Portraits]' in run.lines()[10]
            assert run.find('PG_CANDIDATE',i)==0
            run.capture(f'sitting-{i}')
            variations=set()
            for n in range(114):
                # Allow one coherent LCD scan through an in-progress tile swap.
                if n in (0,4,12,16,21,28,34,45,57,70,75,85,93,96,102,110):
                    try:
                        frame=painted(run,i)
                    except AssertionError:
                        run.advance(2)
                        frame=painted(run,i)
                    variations.add(frame)
                run.advance(1)
            assert len(variations)>=2
            run.nav('CANDIDATE',i)
            card(run,f'interview-{i}',i,name)
            run.back('CANDIDATES')
            assert (run.u('tab'),run.u('leaf'),run.u('cursor'))==(3,i,0)
            assert stamp==(clock(run),run.r('cash'))
            painted(run,i)
            proof.append({'id':i,'name':name,'states':len(variations),'sha256':digest(run.out/f'sitting-{i}.png')})
    finally:
        result,battery=run.stop()
        assert battery==seed
    return proof

def career(args,seed,person):
    i,name=person['id'],person['name']
    folder=args.out/'appointments'/f'{i:02d}'
    if not i:
        folder.mkdir(parents=True)
        # The five-stage guided playthrough produces this identical Shaw save.
        cold=visits.check_cold(args,folder,seed,0,0,name,2)
        return {'name':name,'id':i,'slot':0,'save':sha(seed)}
    run=Run(folder,ram=seed,rom=args.rom)
    try:
        run.resume(2)
        run.desk()
        run.nav('CANDIDATES')
        run.tab(person['tab'])
        run.leaf(person['page'])
        run.nav('CANDIDATE',i)
        card(run,'interview',i,name)
        cash=run.r('cash')
        visits.signed(run,'RECRUIT',i)
        assert cash>run.r('cash') and clock(run)==(2,1)
        if i<7:
            assert run.lines()[10].strip()==name
            painted(run,i)
            run.capture('signed-retainer')
        else:
            card(run,'signed-retainer',i,name)
        assert 'Choose an appointment'==run.lines()[15]
        run.nav('OFFICER')
        slot=run.u('ref')
        assert slot>0
        visits.officer_card(run,'retained',slot,i,name,'At liberty')
        run.nav('WATCH',slot)
        visits.signed(run,'ASSIGN',(E['HOME_PIT']<<4)|(slot+1))
        assert run.lines()[6].strip()==f'Steward    {name}'
        visits.reopen_from_roster(run,slot)
        visits.officer_card(run,'appointed',slot,i,name,'Nine Bells')
        run.save('saved-journal')
        turn=run.r('turn')
    except BaseException:
        run.p.stop(save=False)
        raise
    result,battery=visits.checkpoint(run,folder)
    assert seed!=battery and any(c['turn']==turn for c in result['journal_records'])
    visits.check_cold(args,folder,battery,slot,i,name,turn)
    return {'id':i,'name':name,'slot':slot,'save':sha(battery)}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True)
    expected=args.out/'expected'
    subprocess.run(['node',HERE/'frames.mjs',expected],check=True)
    subprocess.run(['node',HERE.parent/'cards/check-rom.mjs',args.rom,expected],check=True)
    index=json.loads((expected/'faces.json').read_text())
    seed=(OLD/'lessons/checkpoints/a-spare-hand.sav').read_bytes()
    assert sha(seed)==visits.SHIFT_2_SHA
    refs={i:outside(Image.open(expected/'shift-clock'/f'{i:02d}.ppm').tobytes()) for i in range(49)}
    plates=[{outside((expected/f'{name}-{n}.rgb').read_bytes()) for n in range(8)}
            for name in index['subjects'][:7]]
    counts=[0]*49
    visits.set_reference(visits.reference_cards(OLD/'portraits/native-report.json'))
    visits.portrait=card
    people,seal=visits.interview_register(args,seed)
    print('All 48 interviews and the House seal matched',flush=True)
    art=gallery(args,seed,people)
    print('All seven paintings, animation and return positions matched',flush=True)
    careers=[]
    for id in range(48):
        careers.append(career(args,seed,people[id]))
        if id%8==7: print(f'{id+1}/48 careers passed',flush=True)
    report=dict(rom=digest(args.rom),symbols=digest(args.rom.with_suffix('.noi')),battery=sha(seed),
        pyboy=version('pyboy'),paintings=art,cards_checked=sum(counts),by_id=counts,
        career_cold_starts=len(careers),careers=careers)
    visits.write_json(args.out/'report.json',report)
