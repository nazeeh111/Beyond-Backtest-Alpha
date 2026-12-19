"""Release regression tests against committed data and the installed CLI."""
import json, random, subprocess, os
from statistics import mean
from run import ROOT,read,dump,digest,Path,ACTIONS,ARMS
from engine import audit
from tapes import synth, encode

def check():
    # A release checkout must already contain all referenced seals.
    for stage in ('prior','plan','score'):
        for split in ['dev','transfer']+(['history'] if os.getenv('DATA') else []):
            assert Path(f'evidence/{split}-{stage}.json').is_file()
    assert Path('evidence/model.json').is_file()
    rows=synth('transfer',3)[1]
    tape=rows[784:]
    f=Path('evidence/example.csv')
    assert f.read_bytes()==encode(tape)
    raw=subprocess.check_output([os.getenv('BBA','bba'),str(f),'base','42'])
    assert raw==Path('evidence/example.fills').read_bytes()
    ledger,summary,_=audit(tape,42,'base')
    assert summary==[38510,7620,4740] and len(ledger)==60
    assert summary[0]-summary[1]/4-800==35805
    # Change the future. No earlier decision or fill can respond.
    altered=list(tape)
    altered[-1]=(900000,100000,110000,1,1,0)
    assert audit(altered,42,'base')==audit(tape,42,'base')
    altered[200:]=[(900000+i,100000,110000,1,1,0) for i in range(184)]
    assert [x for x in audit(altered,42,'base')[0] if x[0]<25]==[x for x in ledger if x[0]<25]
    print('Verified example, cost attribution and time boundaries.')

def extra():
    model=read('model')
    dev={a:[] for a in ACTIONS}
    learned=[]
    errors=[[],[]]
    rejected=[]
    for i in range(48):
        path=f'dev{i:02}/'
        scores=read(path+'score')['tests']['base']['scores']
        for key,plan in read(path+'plan')['plans'].items():
            pool=key.split('_')[0]
            if int(pool[-1])==model['tune'][pool[:-1]]:
                for a,d in plan['actions'].items():
                    dev[a].append((scores[str(d['id'])]['utility']-100*d['credits'])/10000)
        path=f'transfer{i:02}/'
        prior=read(path+'prior')
        plan=read(path+'plan')
        score=read(path+'score')
        vals=[]
        for x in plan['plans'].values():
            d=x['actions'][x['learned']]
            s=score['tests']['base']['scores'][str(d['id'])]
            vals.append((s['utility']-100*d['credits'])/10000)
            k=str(x['actions']['commit']['id'])
            persistence,decay,_=prior['rivals'][k]
            for e,p in zip(errors,[persistence,decay]):
                e.append(abs(p-score['tests']['base']['scores'][k]['pnl'])/10000)
            if persistence>0:
                rejected.append(int(plan['diagnostics'][k]['utility']<=0))
        learned.append((score['kind'],mean(vals)))
    rng=random.Random(574)
    groups=[[v for k,v in learned if k==kind] for kind in sorted(set(k for k,v in learned))]
    boot=sorted(sum(sum(rng.choices(v,k=12)) for v in groups)/48 for _ in range(4000))
    result=dict(dev={a:round(mean(v),7) for a,v in dev.items()},
                commit_mae=[round(mean(v),7) for v in errors],
                joint_veto=[sum(rejected),len(rejected)],
                exploratory_cash_ci=[round(boot[j],7) for j in (99,3899)])
    (ROOT/'checks.json').write_text(dump(result))
    print(result)
if __name__=='__main__':
    if __import__('sys').argv[1]=='check':
        check()
    else:
        extra()
