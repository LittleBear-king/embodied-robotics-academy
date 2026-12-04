from itertools import product
from pathlib import Path
import json,sys

def need(test):
    if not test:
        raise ValueError('independent paper witness mismatch')

def bus(row,times):
    todo={f'{i}{k}':(t+(120 if k=='S' else 0), (3 if k=='S' else 0)+i)
          for i,t in enumerate(times) for k in ('S','C')}
    seen={}
    remaining=0
    for tick in range(1200):
        if remaining:
            remaining-=1
            continue
        chosen=min((name for name,v in todo.items() if v[0]<=tick),
                   key=lambda name:todo[name][1],default=None)
        if chosen is None:
            continue
        dur=100 if chosen.endswith('S') else 120
        seen[chosen]=[todo.pop(chosen)[0],tick,tick+dur]
        remaining=dur-1
    need(not todo and len(seen)==6)
    need(row=={'demand_us':sum(v[2]-v[1] for v in seen.values()),'window_us':1000,
               'max_queue_us':max(v[1]-v[0] for v in seen.values()),
               'entries_us':seen,'end_us':max(v[2] for v in seen.values())})

def power(row, currents):
    source,split,branches=row
    j=sum(currents)
    need(24000-source==100*j and source-split==150*j)
    need(len(branches)==3)
    for i,v in enumerate(branches):
        need(v+200*currents[i]+250*j==24000)

def grid(rows, vals, checker):
    combinations={','.join(map(str,v)):v for v in product(vals,repeat=3)}
    need(set(rows)==set(combinations))
    for k,v in combinations.items():
        checker(rows[k],v)

data=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(data)=={'scope','bus','power','drop','bus_grid','power_grid'})
need(data['scope']=='offline-paper-only')
patterns={'cluster':(0,0,0),'phased':(0,330,660),'mixed':(0,330,330)}
need(set(data['bus'])==set(patterns))
for k,v in patterns.items():
    bus(data['bus'][k],v)
need(data['bus']['cluster']['max_queue_us']==440 and data['bus']['phased']['max_queue_us']==0)
need(data['power']=={'cluster':[[23400,22500,[22100,22100,22100]],
                                [24000,24000,[24000,24000,24000]],
                                [24000,24000,[24000,24000,24000]]],
                     'phased':[[23800,23500,[23100,23500,23500]],
                               [23800,23500,[23500,23100,23500]],
                               [23800,23500,[23500,23500,23100]]]})
need(data['drop']=={'source_and_path':{'status':'paper_partition','drops_mv':[600,900,400]},
                    'branch_only':{'status':'paper_partition','drops_mv':[0,0,1900]},
                    'missing_split':{'status':'missing'},'known_zero':{'status':'paper_partition','drops_mv':[0,0,0]}})
grid(data['bus_grid'],(0,120,330),bus)
grid(data['power_grid'],(0,1,2),power)
print('9 named cases and 54 independent tick/KVL grids passed')
