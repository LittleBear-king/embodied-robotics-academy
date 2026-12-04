from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def onset(ts, ys, strict):
    ok = (lambda y:y>0) if strict else (lambda y:y>=0)
    if ok(ys[0]):
        return 'initial', Q(ts[0])
    for i in range(1,len(ts)):
        if ok(ys[i]):
            a,b=ys[i-1],ys[i]
            if a==b:
                raise ValueError('unexpected flat transition')
            return str(i), ts[i-1] + Q(-a,b-a)*(ts[i]-ts[i-1])
    return 'not_in_model_window',None

def paper(ts,ys):
    results=[onset(ts,ys,s) for s in (False,True)]
    return [[flag,str(t) if t is not None else None] for flag,t in results]

def bounds(tleft,tright,left,right,rate):
    if abs(right-left)>rate*(tright-tleft):
        return None
    return Q(left+right,2)+rate*Q(tright-tleft,2)

def run():
    cards={
      'ramp':paper((0,4),(-1,3)),
      'touch':paper((0,2,4),(-1,0,-1)),
      'plateau':paper((0,2,3,5),(-1,0,0,2)),
      'endpoint_only':paper((0,4),(-1,-1)),
      'hidden_tent':paper((0,2,4),(-1,1,-1)),
      'at_start':paper((0,4),(0,-1)),
    }
    grid=list(product((-1,0,1),repeat=3))
    distributions=[dict(Counter(onset((0,2,4),row,s)[0] for row in grid)) for s in (False,True)]
    alpha=Q(1,2)
    clock_box=[(1-alpha)*a+alpha*b for a,b in ((10,14),(12,17))]
    return {'cards':cards,'table_size':len(grid),'stage_counts':distributions,
            'lipschitz_peaks':[str(bounds(0,4,-1,-1,k)) for k in (Q(1,4),Q(1,2),Q(1))],
            'clock_box':[str(x) for x in clock_box],'wrong_arrival_mid':'17'}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
