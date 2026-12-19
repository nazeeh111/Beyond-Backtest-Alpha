"""Run one stage at a time, hashing the full replay stream for each stage."""
import json, sys, statistics, os
from pathlib import Path
from engine import batch
from tapes import synth, historical, encode, digest

if not __debug__:
    raise RuntimeError("Python assertions required")
ARMS=['solo','pool','team','stat','evo']
ASTRA={'solo':[32,31,42,41,2,12,52,-22],
       'pool':[32,32,42,41,1,2,52,51],
       'team':[32,41,2,12,-20,-51]}
ACTIONS=['cash','commit','challenge','search']
MODES='base delay spread fee queue partial impact joint'.split()
ROOT=Path(os.getenv('RUN','scratch/run'))
DATA=os.getenv('DATA')
def dump(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'))+'\n'
def save(name,obj):
    path=ROOT/(name+'.json')
    s=dump(obj)
    if path.exists():
        assert path.read_text()==s, f'checkpoint differs: {name}'
    else:
        path.write_text(s)
def read(name):
    return json.loads((ROOT/(name+'.json')).read_text())
def block(rows,phase):
    start=[0,392,784][phase]
    return rows[start:start+384]

def select(records,rule):
    # Anonymous scores only. Identity mapping remains with caller.
    return max(range(len(records)),key=lambda i:(
        records[i][0]-(records[i][1] if rule=='guard' else 0),records[i][2]))

def pick(keys,stats,rule):
    unique=sorted(set(keys))
    scores=[(stats[k]['utility'],stats[k]['width'],digest(str(k).encode())) for k in unique]
    return unique[select(scores,rule)]

def initial(arm,opt):
    if arm in ASTRA:
        ids=ASTRA[arm] if arm!='team' or not opt else [41,2,32,-20,-51,12]
        return ids[:3] if arm=='team' else (ids[:4] if not opt else ids[-4:])
    if arm=='stat':
        return [0,10,20,30] if not opt else [2,12,22,32]
    return [1,11,21,31] if not opt else [2,12,-21,41]

def expand(arm,opt,keys,stats):
    if arm in ASTRA:
        ids=ASTRA[arm] if arm!='team' or not opt else [41,2,32,-20,-51,12]
        return ids[3:] if arm=='team' else (ids[4:] if not opt else ids[:-4])
    if arm=='stat':
        # Estimate the preferred polarity of each factor after a cost correction.
        return [-(abs(k)//10*10+1) if stats[k]['pnl']+stats[k]['drag']<0
                else abs(k)//10*10+1 for k in keys]
    parents=sorted(keys,key=lambda k:stats[k]['utility'],reverse=True)[:2]
    return [(-1 if k<0 else 1)*(abs(k)//10*10+(abs(k)%10+j)%3)
            for k in parents for j in (1,2)]

def choice(k,spent,stats):
    p=stats[k]
    return dict(id=k,credits=spent,forecast=p['pnl']-spent*100,width=p['width'])

def stage(split,phase):
    dev=split=='dev'
    hist=split=='history'
    model=None if dev else read('model')
    for i in range(1 if hist else 48):
        name=f'{split}{i:02}'
        folder=ROOT/name
        folder.mkdir(parents=True,exist_ok=True)
        kind,rows=historical(DATA) if hist else synth(split,i)
        assert len(rows)==1168 and all(a[0]<b[0] for a,b in zip(rows,rows[1:]))
        seals=[digest(encode(block(rows,p))) for p in range(3)]
        if phase=='prior':
            pools={a+str(o):initial(a,o) for a in ARMS for o in ([0,1] if dev else [model['tune'][a]])}
            stats,stamp=batch(block(rows,0),[99]+sum(pools.values(),[]),'base',folder,'train')
            rivals={k:[v['pnl'], -v['drag'],v['width']] for k,v in stats.items()}
            save(name+'/prior',dict(seals=seals,pools=pools,rivals=rivals,stats=stats,stamp=stamp))
            continue
        prior=read(name+'/prior')
        assert prior['seals']==seals
        if phase=='plan':
            pools=prior['pools']
            stats={int(k):v for k,v in prior['stats'].items()}
            diag,check=batch(block(rows,1),sum(pools.values(),[]),'joint',folder,'diagnostic')
            more={a:expand(a[:-1],int(a[-1]),ks,stats) for a,ks in pools.items()}
            extra,stamp=batch(block(rows,0),sum(more.values(),[]),'base',folder,'expansion')
            stats.update(extra)
            plans={}
            for a,keys in pools.items():
                for rule in ('max','guard'):
                    lead=pick(keys,stats,rule)
                    p=stats[lead]
                    cell=str(int(p['utility']>0))+str(int(p['trades']>=24))
                    picks=[99,lead,lead if diag[lead]['utility']>0 else 99,
                           pick(keys+more[a],stats,rule)]
                    decisions={action:choice(k,cost,stats)
                               for action,k,cost in zip(ACTIONS,picks,[4,4,8,8])}
                    plans[a+'_'+rule]=dict(cell=cell,actions=decisions,
                        learned=None if dev else model['bins'].get(cell,model['fixed']))
            save(name+'/plan',dict(check=check,stamp=stamp,more=more,plans=plans,
                 diagnostics=diag,extra=extra,prior=digest(dump(prior).encode())))
            continue
        plan=read(name+'/plan')
        assert plan['prior']==digest(dump(prior).encode())
        ids={d['id'] for x in plan['plans'].values() for d in x['actions'].values()}
        control=lambda k:k+100 if k>=0 else k-100
        tests={}
        for mode in (['base'] if dev else MODES):
            ks=ids|{control(k) for k in ids if k!=99} if mode=='base' else ids
            scores,stamp=batch(block(rows,2),ks,mode,folder,'out_'+mode)
            tests[mode]=dict(stamp=stamp,scores=scores)
        save(name+'/score',dict(kind=kind,tests=tests,plan=digest(dump(plan).encode())))
    print(split,phase,'verified',flush=True)

def fit():
    sample=[]
    for i in range(48):
        path=f'dev{i:02}/'
        scores=read(path+'score')['tests']['base']['scores']
        for key,item in read(path+'plan')['plans'].items():
            values={a:scores[str(d['id'])]['utility']-100*d['credits']
                    for a,d in item['actions'].items()}
            sample.append((key.split('_')[0],item['cell'],values))
    # Tune all five proposal families on the same two-configuration grid.
    tune={a:max([0,1],key=lambda o:statistics.mean(v['search'] for k,c,v in sample if k==a+str(o)))
          for a in ARMS}
    train=[(c,v) for k,c,v in sample if tune[k[:-1]]==int(k[-1])]
    def best(sub):
        return max(ACTIONS,key=lambda a:statistics.mean(v[a] for c,v in sub))
    save('model',dict(tune=tune,fixed=best(train),bins={
        c:best([(b,v) for b,v in train if b==c]) for c in sorted(set(b for b,v in train))}))

if __name__=='__main__':
    if sys.argv[1]=='fit':
        fit()
    else:
        stage(*sys.argv[1:])
