import json
from fractions import Fraction as Q
from pathlib import Path

def diff(a,b):
    return a[0]-b[1],a[1]-b[0]

def envelope(rows):
    low=max(Q(0),max(x[0] for x in rows)-min(x[1] for x in rows))
    high=max(x[1]-y[0] for i,x in enumerate(rows) for j,y in enumerate(rows) if i!=j)
    return low,high

def evaluate(rows,limit,identity=True):
    if not identity:
        return 'scope_mismatch',None
    if rows is None or limit is None or len(rows)!=5 or any(r is None or any(v is None for v in r) for r in rows):
        return 'uncovered',None
    tol=Q(limit)
    vals=tuple(tuple(map(Q,r)) for r in rows)
    if tol<0 or any(b<a for a,b in vals):
        return 'invalid_interval',None
    a,b,c,d,mid=vals
    x=(diff(b,a),diff(d,c))
    y=(diff(c,a),diff(d,b))
    band=envelope(vals)
    status=('sampled_covered' if band[1]<=tol else 'sampled_excluded' if band[0]>tol else 'sampled_indeterminate')
    return status,(x,y,band)

def main():
    report={}
    for k,args in json.loads(Path(__file__).with_name('cases.json').read_text()).items():
        tag,r=evaluate(*args)
        report[k]={'state':tag,'values':None if r is None else {'x':[[str(x) for x in a] for a in r[0]],'y':[[str(x) for x in a] for a in r[1]],'span':[str(t) for t in r[2]]}}
    print(json.dumps({'cards':report,'real_part_measured':False,'whole_surface_released':False},sort_keys=True))
if __name__=='__main__':
    main()
