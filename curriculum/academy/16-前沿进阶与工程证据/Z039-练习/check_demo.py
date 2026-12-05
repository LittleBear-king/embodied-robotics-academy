import argparse
from collections import defaultdict
from itertools import product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def manual(kind,loads,pos):
    return dict(kind=kind,loads=loads,positive=pos)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model load_cases geometry tangent dynamics grid time_grid'.split())
            and d['model']=='paper-contact-observability-v1','schema')
    loads=[[0,4,0],[1,2,1],[2,0,2]]
    none=manual('none',[],None)
    cards=[manual('many',loads,['mixed']*3),manual('one',loads[2:],['yes','no','yes']),
           manual('many',loads[1:],['yes','mixed','yes']),
           manual('one',loads[1:2],['yes']*3),manual('one',loads[1:2],['yes']*3),
           none,manual('invalid',[],None),
           manual('many',[[2,4,0],[3,2,1],[4,0,2]],['yes','mixed','mixed']),
           manual('one',[[0,0,0]],['no']*3),manual('one',[[0,0,2]],['no','no','yes'])]
    require(d['load_cases']==cards,'hand force and mode cards')
    require(d['geometry']==[[0,1],[1],[0],[]] and d['tangent']==[[0,0],[0,1]],'force is not geometry or slip')
    span=list(range(-2,3))
    require(d['dynamics']==[span,span,[1],[],[]],'hand time cards')
    forward=defaultdict(list)
    for l,c,r in product(range(5),repeat=3):
        forward[(l+c+r,2*l-2*r)].append([l,c,r])
    expected=[]
    for f,m,mid in product(range(13),range(-9,10),(None,(0,0),(0,2),(1,3),(2,2),(5,5))):
        matches=[a for a in forward[(f,m)] if mid is None or mid[0]<=a[1]<=mid[1]]
        labels=[]
        for i in range(3):
            signs={a[i]!=0 for a in matches}
            labels.append('yes' if signs=={True} else 'no' if signs=={False} else 'mixed')
        expected.append(manual('none' if not matches else 'one' if len(matches)==1 else 'many',
                               matches,labels if matches else None))
    require(d['grid']==expected,'independent forward observation table')
    time=[]
    for s0,y,gain in product(range(-2,3),range(-6,7),range(3)):
        time.append([v for v in range(-2,3) if s0+gain*v==y])
    require(d['time_grid']==time,'independent forward dynamic trace')
    print(f'Z039 PASS: 10 hand loads, 4 geometry, 2 slip hypotheses, 5 time cards, '
          f'{len(expected)} load queries, {len(time)} time queries')


if __name__=='__main__':
    main()
