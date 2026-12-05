import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def mul(a,b):
    return tuple(tuple(sum(x*y for x,y in zip(r,c)) for c in zip(*b)) for r in a)


def power(a,n):
    p=((1,0),(0,1))
    while n:
        if n%2:
            p=mul(p,a)
        a=mul(a,a)
        n//=2
    return p


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('report',type=Path)
    d=json.loads(ap.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model factors common one_tick substeps jitter schedule gate loop_grid gate_grid'.split())
            and d['model']=='paper-frozen-timing-v1','schema')
    require(d['factors']==[['1/2','decay'],['0','decay'],['-1/2','decay'],
                           ['-1','edge'],['-3/2','growth']], 'manual factors')
    require(d['common']==[['1','1/2','1/4','1/8','1/16'],['1','0','0']], 'same terminal time')
    require(d['one_tick']==['1','0','-1','-1','0','1','1'],'independent history')
    require(d['substeps']==[['1','1/2','0'],['1','1/2','1/4']] and
            d['jitter']==[['1','1/2','1/4'],['1','3/4','3/16']], 'hold, refresh and jitter')
    require(d['schedule']==[[['0','1/8','0','1/8'],['9/8','7/8','9/8']],
                             [['0','1/8','1/4','3/8'],['9/8','9/8','9/8']]], 'manual timing')
    require(d['gate']==['ontime','unknown','late','unknown','invalid'],'manual deadlines')
    g=[]
    for k,h,x,z,n in product(range(4),(F(1,4),F(1,2),F(3,4),F(1),F(5,4)),(-1,0,1),(-1,0,1),range(7)):
        # Integrate constant u explicitly in each mathematical segment.
        a=F(1)+h*(-k)
        status='decay' if -1<a<1 else 'edge' if a in (-1,1) else 'growth'
        v=F(x)
        for _ in range(n):
            u=-k*v
            v+=h*u
        y=mul(power(((1,-k*h),(1,0)),n),((x,),(z,)))[0][0]
        g.append([[str(a),status],str(v),str(y)])
    require(d['loop_grid']==g,'independent hold and delayed matrix powers')
    q=[]
    for a,b,t in product((None,F(0),F(1,2),F(1),F(3,2)),
                          (None,F(0),F(1,2),F(1),F(3,2)),(F(0),F(1,2),F(1))):
        if a is None or b is None:
            q.append('unknown')
        elif a>b:
            q.append('invalid')
        else:
            sides={x<=t for x in (a,b)}
            q.append('ontime' if sides=={True} else 'late' if sides=={False} else 'unknown')
    require(d['gate_grid']==q,'independent endpoint side membership')
    print(f'Z051 PASS: fixed holds, histories and timing, {len(g)} loop queries, {len(q)} deadline queries')


if __name__=='__main__':
    main()
