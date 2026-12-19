"""Read a single decision from an audited run, independently sum its fills."""
from run import read,ROOT,digest,sys,dump
if not __debug__:
    raise RuntimeError('assertions required')
name,arm,rule,policy=sys.argv[1:]
plan,score,prior=[read(name+'/'+x) for x in ('plan','score','prior')]
assert digest(dump(plan).encode())==score['plan']
assert digest(dump(prior).encode())==plan['prior']
pool=arm+str(read('model')['tune'][arm])
cell=plan['plans'][pool+'_'+rule]
action={'fixed':read('model')['fixed'],'learned':cell['learned']}.get(policy,policy)
d=cell['actions'][action]
keys=prior['pools'][pool]
slots=list(keys)
if arm=='team':
    slots+=['send']
if action=='search':
    slots+=plan['more'][pool]
    if arm=='team':
        slots+=['receive']
if action=='challenge':
    slots+=['stress '+str(k) for k in keys]+['reserved']*(4-len(keys))
assert len(slots)==d['credits']
raw=(ROOT/name/'out_base.fills').read_bytes()
assert digest(raw)==score['tests']['base']['stamp']['fills']
balance=100000000
position=0
active=False
for line in raw.decode().splitlines():
    tag,*items=line.split(',')
    if tag=='I':
        active=int(items[0])==d['id']
    elif active and tag=='F':
        i,time,q,p,fee,cash,inventory=map(int,items)
        balance-=q*p+fee
        position+=q
        assert (balance,position)==(cash,inventory)
        print(line)
    elif active and tag=='S':
        pnl,dd,drag=map(int,items)
        assert position==0 and balance-100000000==pnl
        value=pnl-dd/4-100*len(slots)
        result=score['tests']['base']['scores'][str(d['id'])]
        assert value==result['utility']-100*d['credits']
        print(name,pool,rule,policy,action,'ID',d['id'],'slots',slots)
        print('PnL',pnl,'drawdown',dd,'fees and slippage',drag,'research',100*len(slots),'utility USD',value/10000)
        break
else:
    raise ValueError('missing verdict')
