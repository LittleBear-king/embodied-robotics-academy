import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def card(j,e,n):
    return dict(support=j,sse=e,mse=str(F(e,len(j))) if j else None,complete=len(j)==n)


def area8(a,b,c,d,u,v,cap):
    if a>=b or c>=d or max(a,c)<min(b,d):
        return None
    lengths=[]
    for i in range(8):
        hits=[value for start,stop,value in ((a,b,u),(c,d,v)) if start<=i<stop]
        if hits:
            lengths.append(hits[0])
    seen=F(len(lengths),2); subtotal=F(sum(lengths),2)
    missing=4-seen
    upper=subtotal+missing*cap if cap is not None else subtotal if not missing else None
    return [str(seen),str(missing),str(subtotal),str(subtotal),None if upper is None else str(upper)]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model delays shared areas grid bounds'.split()) and
            d['model']=='paper-incomplete-window-v1','schema')
    hand=[card([2,3,4,5],11,4),card([2,3,4,5],6,4),card([2,3,4,5],0,4),
          card([3,4,5],2,4),card([4,5],1,4),card([5],0,4),card([],0,4)]
    require(d['delays']==hand,'manual unequal support')
    require(d['shared']==[[5],card([5],0,1),card([5],0,1)],'manual common support')
    require(d['areas']==[['4','1','8','8','12'],['4','1','8','8',None],['4','1','8','8','8'],
                         ['5','0','8','8','8'],['2','3','6','6','18'],None,
                         ['0','5','0','0',None]],'manual clipped, absent and zero')
    grid=[]
    for xs,ym,mx,my,v in product(product((0,1),repeat=5),((0,1,0,0,1),(1,0,1,0,0)),
                                  ((0,),(2,),()),((0,),(3,),()),range(6)):
        fx={i+v:y for i,y in enumerate(xs) if i not in mx}
        fy={i:y for i,y in enumerate(ym) if i not in my}
        shared=sorted(fx.keys()&fy.keys())
        grid.append(card(shared,sum((fy[i]-fx[i])**2 for i in shared),5))
    require(d['grid']==grid,'independent forward support intersection')
    bounds=[area8(*args) for args in product((-1,0,1),(1,2),(0,2,3),(3,4,5),(0,2),(0,3),(None,0,4))]
    require(d['bounds']==bounds,'independent half-tick partition')
    print(f'Z045 PASS: 7 delay and 7 area cards, {len(grid)} masked trials, {len(bounds)} area trials')


if __name__=='__main__':
    main()
