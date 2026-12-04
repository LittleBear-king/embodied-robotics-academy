"""BF256: balanced presentation manifest and deterministic abstract motion evidence."""
import argparse
import csv
from itertools import permutations
from pathlib import Path
from random import Random

LENGTH=16
PROTECTED=set(range(6,10))
VERSIONS={
    'still':{},
    'sparse':{2:1,3:2,4:1,12:1,13:1},
    'busy':{1:1,2:2,3:3,5:2,6:1,7:2,9:2,10:1,12:3,13:1,14:1},
}
LIMITS={'active':6,'starts':2,'protected':0,'peak':2}


def score(v):
    active=sum(x>0 for x in v)
    starts=sum(x>0 and (i==0 or v[i-1]==0) for i,x in enumerate(v))
    protected=sum(v[t]>0 for t in PROTECTED)
    peak=max(v)
    return (active,starts,protected,peak)


def run():
    order=list(permutations(VERSIONS))
    Random(256).shuffle(order)
    key, orders, playlist, responses, summary, disposition=[],[],[],[],[],[]
    for block,p in enumerate(order,1):
        for slot,name in enumerate(p,1):
            token=f'K{block:02d}{slot}'
            key.append((token,name))
            orders.append((block,slot,token))
            for t in range(LENGTH):
                playlist.append((token,t,VERSIONS[name].get(t,0),int(t in PROTECTED)))
            responses.append((block,slot,token,'','','not_collected'))
    for name,mov in VERSIONS.items():
        metrics=score([mov.get(t,0) for t in range(LENGTH)])
        flags=[k for k,v in zip(LIMITS,metrics) if v>LIMITS[k]]
        summary.append((name,LENGTH,*metrics,';'.join(flags),'over_budget' if flags else 'within_fixture'))
        disposition.extend((name,k,v,LIMITS[k],v>LIMITS[k]) for k,v in zip(LIMITS,metrics))
    if [r[2:6] for r in summary]!=[(0,0,0,0),(5,2,0,2),(11,4,3,3)]:
        raise RuntimeError('motion counts changed')
    if any(sum(p[i]==x for p in order)!=2 for i in range(3) for x in VERSIONS):
        raise RuntimeError('position balance changed')
    if any(row[3] or row[4] for row in responses):
        raise RuntimeError('human evidence must stay blank')
    return {
      'order.csv':('block,slot,token', orders),
      'display.csv':('token,tick,abstract_offset,protected_window',playlist),
      'blank-review.csv':('block,slot,token,review_note,review_rating,status',responses),
      'key.csv':('token,version',key),
      'technical-report.csv':('version,total_ticks,active_ticks,event_starts,protected_active,peak,violations,status',summary),
      'limits.csv':('version,check,actual,maximum,over',disposition),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(h,rows) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(h.split(','));w.writerows(rows)
    print('BF256: 6 balanced blocks, 3 complete versions, no human ratings')
