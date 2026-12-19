"""Score a separately supplied, prospectively collected, normalized noon block."""
import datetime, json, subprocess, sys
from pathlib import Path
from engine import batch
from run import dump
if not __debug__:
    raise RuntimeError('assertions required')
date=datetime.date.fromisoformat(sys.argv[1])
if date.year<2027 or date>datetime.datetime.now(datetime.timezone.utc).date():
    raise ValueError('unfinished: requires an elapsed eligible session after 2026-12-31')
rows=[tuple(map(int,r.split(','))) for r in Path(sys.argv[2]).read_text().splitlines()]
assert len(rows)==384 and all(len(r)==6 and 43200*10**9<=r[0]<57600*10**9 for r in rows)
freeze=json.loads(Path('evidence/history-plan.json').read_text())['history00/plan']
assert json.loads(subprocess.check_output(
    ['git','show','05376c04ec3a189ab152385c4202b851ab41a4d6:evidence/history-plan.json']))['history00/plan']==freeze
out=Path('scratch/forward')
out.mkdir(parents=True,exist_ok=False)
ids={d['id'] for p in freeze['plans'].values() for d in p['actions'].values()}
scores,stamp=batch(rows,ids,'base',out,'prospective')
values={k:{a:scores[d['id']]['utility']/10000-d['credits']/100 for a,d in p['actions'].items()}
        for k,p in freeze['plans'].items()}
(out/'verdict.json').write_text(dump(dict(day=str(date),stamp=stamp,scores=scores,values=values)))
