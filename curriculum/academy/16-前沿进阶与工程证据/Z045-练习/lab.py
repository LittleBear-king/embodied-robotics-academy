import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

X=(0,0,1,0,2,3)
Y=(None,None,0,0,1,0)
T=(2,3,4,5)


def score(x,y,target,d):
    pairs=[]
    for j in target:
        i=j-d
        if 0<=i<len(x) and 0<=j<len(y) and x[i] is not None and y[j] is not None:
            pairs.append((j,y[j]-x[i]))
    cost=sum(v*v for _,v in pairs)
    n=len(pairs)
    return {'support':[j for j,_ in pairs],'sse':cost,'mse':str(F(cost,n)) if n else None,
            'complete':n==len(target)}


def bound(start,stop,segments,cap):
    if start>=stop or (cap is not None and cap<0):
        return None
    old=None; seen=area=F(0)
    for a,b,v in sorted(segments):
        if a>=b or v<0 or (old is not None and a<old):
            return None
        old=b
        width=max(0,min(b,stop)-max(a,start))
        seen+=width
        area+=width*v
    missing=stop-start-seen
    upper=area+cap*missing if cap is not None else area if not missing else None
    return [str(seen),str(missing),str(area),str(area),None if upper is None else str(upper)]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    out=p.parse_args().out
    main=[score(X,Y,T,d) for d in range(7)]
    shared=sorted(set(main[2]['support']) & set(main[5]['support']))
    ar=((0,2,1),(3,5,3))
    z=((0,2,1),(2,3,0),(3,5,3))
    cards=[bound(0,5,ar,c) for c in (4,None,0)]
    cards.extend([bound(0,5,z,None),bound(0,5,((-1,1,2),(4,6,4)),4),
                  bound(0,5,((0,2,1),(1,3,1)),4),bound(0,5,(),None)])
    grid=[]
    for xs,ym,mx,my,d in product(product((0,1),repeat=5),((0,1,0,0,1),(1,0,1,0,0)),
                                  ((0,),(2,),()),((0,),(3,),()),range(6)):
        x=tuple(None if i in mx else v for i,v in enumerate(xs))
        y=tuple(None if i in my else v for i,v in enumerate(ym))
        grid.append(score(x,y,(0,1,2,3,4),d))
    bounds=[]
    for a,b,c,d,e,f,cap in product((-1,0,1),(1,2),(0,2,3),(3,4,5),(0,2),(0,3),(None,0,4)):
        bounds.append(bound(F(0),F(4),((F(a,2),F(b,2),e),(F(c,2),F(d,2),f)),cap))
    out.mkdir()
    data=dict(model='paper-incomplete-window-v1',delays=main,shared=[shared,score(X,Y,shared,2),score(X,Y,shared,5)],
              areas=cards,grid=grid,bounds=bounds)
    (out/'report.json').write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
