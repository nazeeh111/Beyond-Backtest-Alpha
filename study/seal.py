"""Publish forecasts and commitments without including market tapes."""
from run import ROOT,read,dump,digest,Path,sys
if not __debug__:
    raise RuntimeError('assertions required')
stage=sys.argv[1]
dest=Path('evidence')
dest.mkdir(exist_ok=True)
def pin(name,obj):
    p=dest/(name+'.json')
    s=dump(obj)
    if p.exists():
        assert p.read_text()==s,name
    else:
        p.write_text(s)
for split,n in [('dev',48),('transfer',48),('history',1)]:
    if split=='history' and not __import__('os').getenv('DATA'):
        continue
    docs={}
    for i in range(n):
        name=f'{split}{i:02}/{stage}'
        doc=read(name)
        if split=='history':
            # Retain hashes and decision forecasts, never individual observations.
            item={'sha256':digest(dump(doc).encode())}
            if stage=='plan':
                item['plans']=doc['plans']
            if stage=='prior':
                item['rivals']=doc['rivals']
            doc=item
        docs[name]=doc
    pin(split+'-'+stage,docs)
pin('model',read('model'))
