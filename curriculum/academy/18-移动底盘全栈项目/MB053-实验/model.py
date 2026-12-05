import json
from fractions import Fraction as F
from itertools import accumulate
from pathlib import Path


def adjacent(v,m):
    if m<=0:
        raise ValueError('block size')
    k=len(v)//m
    means=[F(sum(v[j*m:(j+1)*m]),m) for j in range(k)]
    pairs=max(k-1,0)
    square=(sum((b-a)**2 for a,b in zip(means,means[1:]))/(2*pairs)
            if pairs else None)
    return {'used':k*m,'pairs':pairs,'square':square}


def summary(rows, scales=(1,2,3)):
    if not rows or any(x[1] is None or x[0] is None for x in rows):
        return {'state':'unknown_grid'}
    if any(b[0]-a[0]!=1 for a,b in zip(rows,rows[1:])):
        return {'state':'unknown_grid'}
    v=[row[1] for row in rows]
    mu=F(sum(v),len(v))
    angle=list(accumulate(v))
    return {'state':'described','mean':mu,
            'center2':sum((x-mu)**2 for x in v)/len(v),
            'end':angle[-1],'peak':max(map(abs,angle)),
            'scales':{m:adjacent(v,m) for m in scales}}


def compare_temperature(two_runs):
    if len(two_runs)!=2 or any(len(q)!=2 for q in two_runs):
        return {'state':'unknown_design'}
    (a,b),(c,d)=two_runs
    if any(t is None or y is None for t,y in (a,b,c,d)):
        return {'state':'unknown_design'}
    if a[0]==b[0] or (a[0],b[0])!=(d[0],c[0]):
        return {'state':'unknown_design'}
    deltas=[max(run)[1]-min(run)[1] for run in two_runs]
    return {'state':'same_contrast' if deltas[0]==deltas[1] else 'conflicting_contrasts','deltas':deltas}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    cases=load()
    print(json.dumps({'signals':{k:summary(list(enumerate(v))) for k,v in cases['signals'].items()},
                      'temps':{k:compare_temperature(v) for k,v in cases['temperatures'].items()}},
                     default=str, sort_keys=True))
