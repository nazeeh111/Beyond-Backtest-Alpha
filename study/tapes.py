"""No network. Historical files reside outside the repository."""
from hashlib import sha256
from pathlib import Path
from itertools import groupby
from decimal import Decimal
import random

def digest(data):
    return sha256(data).hexdigest()

def encode(rows):
    return ''.join(','.join(map(str,r))+'\n' for r in rows).encode()

def synth(split,index):
    held = split=='transfer'
    classes=['tradable','spurious','artifact','null']*12
    random.Random(117+held).shuffle(classes)
    kind=classes[index]
    rng=random.Random(10000+index+1000*held)
    def noise():
        return rng.randrange(-3,4)*100
    mid=1000000
    rows=[]
    for i in range(146):
        a,b=rng.choice([-1,1]),rng.choice([-1,1])
        c=rng.choice([-1,1])
        driver=(b if a==b else -c) if held else a
        for j in range(8):
            move=c*100 if j==1 else noise()
            if kind=='tradable' or (kind=='spurious' and i<48):
                if 3<=j<=6:
                    move+=driver*(250 if held else 200)
            if kind=='artifact' and j==(1+int(not held)):
                move+=b*700
            mid+=move
            half=rng.choice([50,100,150] if held else [50,100])
            bid,ask=rng.randint(1,7),rng.randint(1,7)
            if j==1:
                bid,ask=4+2*a,4-2*a
            rows.append((100000+len(rows),mid-half,mid+half,bid,ask,b*rng.randint(1,5) if j==1 else rng.randint(-5,5)))
    return kind,rows

def historical(folder):
    paths=[Path(folder)/(n+'.csv') for n in ['message','orderbook']]
    assert [digest(p.read_bytes()) for p in paths]==[
        'be35922a0a6e677d153b5e47dd63c0107a32ae35e3a15003eed089e19f0a882e',
        'e2d3408318ae76200eba27cb9b7cb326aeb73e933d45af261b7db6886051caae']
    def events():
        with paths[0].open() as m, paths[1].open() as book:
            for msg,line in zip(m,book,strict=True):
                t,k,_,qty,_,side=msg.strip().split(',')
                ask,az,bid,bz=map(int,line.split(',')[:4])
                yield int(Decimal(t)*10**9),bid,ask,bz,az,-int(side)*int(qty) if k in ('4','5') else 0
    rows=[]
    for time,g in groupby(events(),key=lambda e:e[0]):
        group=list(g)
        if rows:
            assert time>rows[-1][0]
        _,bid,ask,x,y,_=group[-1]
        if 0<bid<ask and x>0 and y>0:
            rows.append((time,bid,ask,x,y,sum(e[-1] for e in group)))
    # One contiguous midday segment decided by clock, never by performance.
    rows=[r for r in rows if r[0]>=43200*10**9][:146*8]
    assert len(rows)==146*8
    return 'historical',rows
