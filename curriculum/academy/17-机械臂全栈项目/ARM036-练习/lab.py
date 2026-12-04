from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json

def assess(rows, window=4):
    cursor=0
    values=[]
    for start,end,tau in rows:
        if end<=start:
            return {'status':'invalid_interval'}
        if start!=cursor:
            return {'status':'gap' if start>cursor else 'overlap_or_order'}
        if end>window:
            return {'status':'outside_window'}
        if tau is None:
            return {'status':'unknown_torque'}
        values.append((end-start,tau))
        cursor=end
    if cursor!=window:
        return {'status':'gap'}
    sq=sum(dt*x*x for dt,x in values)
    mean=sum(dt*x for dt,x in values)
    state=F(0)
    max_state=state
    for dt,x in values:
        for _ in range(dt):
            state=state/2+F(x*x,2)
            max_state=max(max_state,state)
    return dict(status='arithmetic_only', peak=max(abs(x) for _,x in values),
                extrema=[min(x for _,x in values),max(x for _,x in values)],
                square_time=sq,rms_squared=str(F(sq,window)),mean=str(F(mean,window)),
                proxy_max=str(max_state),proxy_end=str(state),real_thermal='unverified')

def units(ts):
    return [(i,i+1,x) for i,x in enumerate(ts)]

cards={
 'cluster':[(0,1,6),(1,2,-6),(2,4,0)],
 'alternating':units((6,0,-6,0)),
 'all_high':[(0,2,6),(2,4,-6)],
 'steady_low':[(0,4,3)],
 'not_idle':[(0,2,6),(2,4,2)],
 'zero':[(0,4,0)],
 'negative_only':[(0,4,-3)],
 'gap_middle':[(0,1,6),(2,4,0)],
 'gap_end':[(0,3,6)],
 'overlap':[(0,2,6),(1,4,0)],
 'invalid':[(0,0,2)],
 'outside':[(0,5,2)],
 'unknown':[(0,4,None)],
}
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    path=p.parse_args().new_dir
    path.mkdir()
    report={'scope':'synthetic-only','cards':{k:assess(v) for k,v in cards.items()},
            'grid':{','.join(map(str,v)):assess(units(v)) for v in product((-3,0,2),repeat=4)}}
    (path/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
