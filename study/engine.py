"""Independent reconstruction of every fill, mark, fee and balance."""
import os, subprocess, statistics, math
from pathlib import Path
from tapes import encode, digest

def direction(key, old, tick):
    if key==99:
        return 0
    _,bid,ask,bz,az,b=tick
    a=bz-az
    c=int((bid+ask-old[1]-old[2])/2)
    sign=lambda x:(x>0)-(x<0)
    f,t=divmod(abs(key)%100,10)
    score=(a,b,c,sign(a)+sign(b)+sign(c),a+b,b+c)[f]
    flip=abs(key)>=100 and (tick[0]*6364136223846793005)%2**64>=2**63
    return sign(score)*(-1 if (key<0)^flip else 1) if abs(score)>t else 0

def audit(rows,key,mode):
    stressed=lambda x:mode in (x,'joint')
    capital=peak=balance=100000000
    dd=drag=position=0
    ledger=[]
    blocks=[0]*8
    latency=2+stressed('delay')
    for i in range(48):
        window=rows[8*i:8*i+8]
        side=direction(key,*window[:2])
        available=min(window[latency][3:5])-2*stressed('queue')
        n=min(1 if stressed('partial') else 3,available)
        if n<=0 or not side or balance<capital//2:
            continue
        before=balance
        for j in range(latency,7):
            time,bid,ask,bs,az,_=window[j]
            if j in (latency,6):
                amount=n*side if j==latency else -position
                price,depth=(ask,az) if amount>0 else (bid,bs)
                fee=n*(10+100*stressed('fee'))
                extra=100*stressed('spread')+60*n*stressed('impact')+100*max(0,n-depth)
                total=price*amount+extra*n+fee
                drag+=extra*n+fee
                balance-=total
                position+=amount
                ledger.append([i,time,amount,(total-fee)//amount,fee,balance,position])
            value=balance+min(bid*position,ask*position)
            peak=max(value,peak)
            dd=max(dd,peak-value)
        assert position==0
        blocks[i//6]+=balance-before
    assert balance==capital+sum(blocks)
    return ledger,[sum(blocks),dd,drag],round(2*math.sqrt(8)*statistics.stdev(blocks),4)

def batch(rows,keys,mode,folder,tag):
    assert len(rows)==384 and all(x[0]<y[0] for x,y in zip(rows,rows[1:]))
    path=folder/(tag+'.csv')
    raw=encode(rows)
    path.write_bytes(raw)
    ids=sorted(set(keys))
    output=subprocess.check_output([os.getenv('BBA','bba'),str(path),mode,*map(str,ids)])
    (folder/(tag+'.fills')).write_bytes(output)
    lines=iter(output.decode().splitlines())
    results={}
    for k in ids:
        assert next(lines)==f'I,{k}'
        fills,summary,width=audit(rows,k,mode)
        for f in fills:
            assert next(lines)=='F,'+','.join(map(str,f)),(tag,k,f)
        assert next(lines)=='S,'+','.join(map(str,summary))
        pnl,dd,drag=summary
        results[k]=dict(id=k,pnl=pnl,dd=dd,drag=drag,trades=len(fills)//2,
                        utility=pnl-dd/4,width=width)
    assert next(lines,None) is None
    return results,dict(tape=digest(raw),fills=digest(output))
