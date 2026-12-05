import json
from fractions import Fraction as Q
from pathlib import Path

def bounds(points):
    return tuple((min(v),max(v)) for v in zip(*points))

def corners(rect):
    (a,b),(c,d)=rect
    return ((a,c),(a,d),(b,c),(b,d))

def first_class(a,b):
    g=max(max(x-v,u-y) for (x,y),(u,v) in zip(a,b))
    return 'separated' if g>0 else 'boundary' if g==0 else 'interior_overlap'

def inspect(parts,obstacle,shift,q,covered=True):
    if not covered or not parts or obstacle is None or shift is None or q is None:
        return 'uncovered',None
    rects=[tuple(tuple(map(Q,pair)) for pair in r) for r in (*parts,obstacle)]
    if q not in (0,1,2,3) or any(len(r)!=2 or any(a>=b for a,b in r) for r in rects):
        return 'invalid',None
    dx,dy=map(Q,shift)
    def transform(p):
        x,y=p
        for _ in range(q):
            x,y=-y,x
        return x+dx,y+dy
    local=bounds([p for rect in rects[:-1] for p in corners(rect)])
    radius2=max(x*x+y*y for rect in rects[:-1] for x,y in corners(rect))
    poses=[bounds([transform(p) for p in corners(rect)]) for rect in rects[:-1]]
    global_box=bounds([p for rect in poses for p in corners(rect)])
    classes=tuple(first_class(b,rects[-1]) for b in poses)
    aggregate=('interior_overlap' if 'interior_overlap' in classes else 'boundary' if 'boundary' in classes else 'separated')
    return aggregate,(local,radius2,global_box,first_class(global_box,rects[-1]),classes)

def stringify(x):
    if isinstance(x,tuple):
        return list(map(stringify,x))
    return str(x)

def main():
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={}
    for name,args in data.items():
        tag,val=inspect(*args)
        out[name]={'status':tag,'geometry':None if val is None else stringify(val)}
    print(json.dumps({'cases':out,'real_motion_observed':False,'real_release':False},sort_keys=True))
if __name__=='__main__':
    main()
