"""Path-paired inference. Outputs monetary entries in dollars."""
import random, itertools, sys, os, csv
from collections import Counter
from statistics import mean
from run import read, dump, digest, ACTIONS, ARMS, MODES, ROOT, Path

def collect(split):
    rows=[]
    for i in range(1 if split=='history' else 48):
        path=f'{split}{i:02}'
        score=read(path+'/score')
        plan=read(path+'/plan')
        assert score['plan']==digest(dump(plan).encode())
        for key,x in plan['plans'].items():
            pool,rule=key.split('_')
            for mode in MODES:
                scores=score['tests'][mode]['scores']
                utility=lambda d:(scores[str(d['id'])]['utility']-100*d['credits'])/10000
                vals={a:utility(d) for a,d in x['actions'].items()}
                for policy in [*ACTIONS,'learned','fixed']:
                    action=dict(learned=x['learned'],fixed=model['fixed']).get(policy,policy)
                    d=x['actions'][action]
                    k=d['id']
                    result=scores[str(k)]
                    random_id=k if k==99 else k+100 if k>=0 else k-100
                    control=(scores[str(random_id)]['utility']-100*d['credits'])/10000 if mode=='base' else None
                    error=result['pnl']-100*d['credits']-d['forecast']
                    rows.append(dict(path=path,kind=score['kind'],pool=pool[:-1],rule=rule,
                        mode=mode,policy=policy,action=action,id=k,utility=vals[action],
                        control=control,regret=max(vals.values())-vals[action],
                        promoted=int(k!=99),trades=result['trades'],drawdown=result['dd']/10000,
                        research=d['credits']/100,drag=result['drag']/10000,
                        pnl=result['pnl']/10000,forecast=d['forecast']/10000,
                        error=error/10000,covered=int(abs(error)<=d['width'])))
    return rows

def avg(rows,key='utility'):
    return round(mean(r[key] for r in rows),7)
def report(rows):
    base=[r for r in rows if r['mode']=='base']
    learned=[r for r in base if r['policy']=='learned']
    def stats(rs):
        out={k:avg(rs,k) for k in 'utility control regret drawdown research drag pnl forecast error covered promoted trades'.split()}
        out['actions']=dict(Counter(r['action'] for r in rs))
        neg=[r for r in rs if r['kind'] not in ('tradable','historical')]
        out['false_count']=sum(r['promoted'] for r in neg)
        out['negative_n']=len(neg)
        active=[r for r in rs if r['promoted']]
        if active:
            out['active_coverage']=avg(active,'covered')
            out['active_mae']=round(mean(abs(r['error']) for r in active),7)
        return out
    by=lambda field:{key:stats([r for r in learned if r[field]==key])
                     for key in sorted(set(r[field] for r in learned))}
    return dict(pools=by('pool'),selectors=by('rule'),classes=by('kind'),
        policies={p:stats([r for r in base if r['policy']==p]) for p in ACTIONS+['learned','fixed']},
        cross={a+'_'+s:avg([r for r in learned if r['pool']==a and r['rule']==s])
              for a in ARMS for s in ('max','guard')},
        stress={m:avg([r for r in rows if r['mode']==m and r['policy']=='learned']) for m in MODES})

def inference(rows):
    rng=random.Random(1871)
    strata={}
    pools=[]
    for path in sorted(set(r['path'] for r in rows)):
        base=[r for r in rows if r['path']==path and r['mode']=='base']
        rs=[r for r in base if r['policy']=='learned']
        assert len(rs)==10
        d=avg(rs)-avg([r for r in base if r['policy']=='fixed'])
        strata.setdefault(rs[0]['kind'],[]).append(d)
        pools.append({a:avg([r for r in rs if r['pool']==a]) for a in ARMS})
    assert sorted(map(len,strata.values()))==[12]*4
    boot=sorted(sum(sum(rng.choices(v,k=12)) for v in strata.values())/48 for _ in range(4000))
    comparisons={}
    for a,b in itertools.combinations(ARMS,2):
        delta=[round((x[a]-x[b])*10000000) for x in pools]
        count=sum(abs(sum(x if rng.getrandbits(1) else -x for x in delta))>=abs(sum(delta))
                  for _ in range(9999))
        comparisons[a+'-'+b]=[round(mean(delta)/1e7,7),min(1,(1+count)/1000)]
    return dict(estimate=round(mean(sum(strata.values(),[])),7),lo=round(boot[99],7),
                hi=round(boot[3899],7),superior=boot[99]>0.1,pairs=comparisons)

def figure(summary):
    vals=summary['policies']
    # A self-contained LaTeX picture. Horizontal bars start at zero.
    parts=[r'\setlength{\unitlength}{1pt}\begin{picture}(342,110)']
    scale=104/max(abs(v['utility']) for v in vals.values())
    for i,key in enumerate(['cash','commit','challenge','search','learned']):
        y=90-i*20
        v=vals[key]['utility']
        left=185+min(0,v)*scale
        parts.extend([rf'\put(0,{y}){{\makebox(70,8)[l]{{{key.title()}}}}}',
            rf'\put({left:.3f},{y}){{\rule{{{abs(v)*scale:.3f}pt}}{{7pt}}}}',
            rf'\put(292,{y}){{\makebox(48,8)[r]{{{v:+.3f}}}}}'])
    return '\n'.join(parts+[r'\put(185,5){\line(0,1){98}}',r'\end{picture}'])+'\n'

if __name__=='__main__':
    model=read('model')
    for split in ['transfer']+(['history'] if os.getenv('DATA') else []):
        rows=collect(split)
        out=report(rows)
        if split=='transfer':
            out['inference']=inference(rows)
            (ROOT/'plot.tex').write_text(figure(out))
            with (ROOT/'verdicts.csv').open('w') as f:
                w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
                w.writeheader()
                w.writerows(r for r in rows if r['mode']=='base')
        (ROOT/(split+'.json')).write_text(__import__('json').dumps(out,indent=2,sort_keys=True)+'\n')
        print(split,out.get('inference'),out['policies']['learned'])
