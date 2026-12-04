from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json

def plan(releases):
    pending=sorted((start+offset,priority,service,f'{axis}{label}')
                   for axis,start in enumerate(releases)
                   for offset,priority,service,label in ((0,axis,120,'C'),(120,axis+3,100,'S')))
    t=0
    out={}
    while pending:
        t=max(t,min(r[0] for r in pending))
        row=min((r for r in pending if r[0]<=t),key=lambda r:r[1])
        pending.remove(row)
        born,_,duration,key=row
        out[key]=[born,t,t+duration]
        t+=duration
    return {'demand_us':660,'window_us':1000,
            'max_queue_us':max(start-born for born,start,_ in out.values()),
            'entries_us':out,'end_us':t}

def circuit(active):
    total=sum(active)
    supply=24000-total*100
    split=supply-total*150
    return [supply,split,[split-current*200 for current in active]]

def differences(sample):
    if None in sample:
        return {'status':'missing'}
    a,b,c,d=sample
    return {'status':'paper_partition','drops_mv':[a-b,b-c,c-d]}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    path=p.parse_args().new_dir
    path.mkdir()
    patterns={'cluster':(0,0,0),'phased':(0,330,660),'mixed':(0,330,330)}
    loads={'cluster':[(2,2,2),(0,0,0),(0,0,0)],
           'phased':[(2,0,0),(0,2,0),(0,0,2)]}
    samples={'source_and_path':(24000,23400,22500,22100),
             'branch_only':(24000,24000,24000,22100),
             'missing_split':(24000,23400,None,22100),
             'known_zero':(24000,24000,24000,24000)}
    report={'scope':'offline-paper-only','bus':{k:plan(v) for k,v in patterns.items()},
            'power':{k:[circuit(v) for v in series] for k,series in loads.items()},
            'drop':{k:differences(v) for k,v in samples.items()},
            'bus_grid':{','.join(map(str,v)):plan(v) for v in product((0,120,330),repeat=3)},
            'power_grid':{','.join(map(str,v)):circuit(v) for v in product((0,1,2),repeat=3)}}
    (path/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
