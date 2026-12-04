from itertools import product
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent timing audit mismatch')

def row(state, lo_hi=None, arrive=140):
    r={'arrival':arrive,'state':state}
    if lo_hi is not None:
        r['exposure']=list(lo_hi)
    return r

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','cards','grid'} and o['scope']=='synthetic-time-intervals')
need(o['cards']=={'top':row('old',(86,90)),'bottom':row('new',(110,114)),
    'mid':row('unresolved',(98,102)),'top_reverse':row('new',(110,114)),
    'border':row('unresolved',(96,100)),'new_start':row('new',(104,108)),
    'future_arrival':row('new',(110,114),170),'early_arrival':row('arrival_contradiction',(110,114),105),
    'clock_reset':row('clock_unbound'),'stale_joint_clock':row('clock_unbound'),
    'clock_missing':row('clock_unbound'),'row_missing':row('row_unbound'),'out_of_frame':row('row_unbound'),
    'support_missing':row('unresolved',(86,90)),'support_conflict':row('unresolved',(86,90))})
grid={}
centers=[88,91,94,97,100,103,106,109,112]
for r,o_name,u in product(range(9),('down','up'),(0,1,3)):
    mid=(centers if o_name=='down' else list(reversed(centers)))[r]
    # Explicit integer support-set inclusion, independent of endpoint comparisons.
    span={mid+dx+du for dx in (-1,0,1) for du in range(-u,u+1)}
    label='old' if span<=set(range(100)) else 'new' if span<=set(range(104,200)) else 'unresolved'
    grid[f'{r},{o_name},{u}']=row(label,(min(span),max(span)))
need(o['grid']==grid)
print('15 named time cases and 54 independent interval grid checks passed')
