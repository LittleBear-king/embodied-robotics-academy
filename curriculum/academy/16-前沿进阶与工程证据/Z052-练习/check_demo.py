import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def main():
    p=argparse.ArgumentParser(); p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model main additional manual_bands manual_angle manual_filter angle_grid band_grid filter_grid'.split())
            and d['model']=='paper-error-difference-v1','schema')
    require(d['main']==[['0','start',None],['1','valid',['2','2','0','0']],
                        ['3/4','valid',['-1/4','0','1/4','-1/4']],
                        ['1/2','valid',['-1/2','0','1/2','-1/2']]],'hand time sensitivity')
    require(d['additional']==[[['0','start',None],[None,'unknown',None],['0','unknown',None],
                                ['0','valid',['0','1','1','-1']]],
                               [['0','start',None],['1','valid',['1','1','0','0']],
                                ['0','invalid_interval',None]]],'missing and repeated time')
    require(d['manual_bands']==[['1/4','3/2'],['-3/2','-1/4'],['-5/2','2'],None],
            'hand signed intervals')
    require(d['manual_angle']==[2,-2,None,None,0] and
            d['manual_filter']==[['1','1/6','-1/6'],None],'wrap and filter')
    exact=[]
    for w in range(-721,722):
        aliases=[w+360*k for k in range(-4,5)]
        shortest=min(map(abs,aliases))
        wins=[v for v in aliases if abs(v)==shortest]
        exact.append(wins[0] if len(wins)==1 else None)
    require(d['angle_grid']==exact,'independent cycle aliases')
    cases=[]
    ib=tuple((a,b) for a in range(-2,3) for b in range(a,3))
    for x,y,h in product(ib,ib,((F(1,4),F(1,2)),(F(1,2),F(1,2)),(1,2),(0,2))):
        if 0 in h:
            cases.append(None)
        else:
            pool=[F(b-a,w) for a,b,w in product(x,y,h)]
            cases.append(list(map(str,(min(pool),max(pool)))))
    require(d['band_grid']==cases,'independent eight endpoint ratios')
    controls=list(product(product((-2,-1,0,1,2),repeat=3),
                          ((F(1),)*3,(F(1,2),F(1),F(1,2))),(F(1,2),F(2))))
    require(len(d['filter_grid'])==len(controls),'filter coverage')
    for (ds,hs,t),out in zip(controls,d['filter_grid']):
        z=(F(0),*map(F,out))
        require(len(z)==4 and all(t*(z[i+1]-z[i])+h*z[i+1]==h*u
                                  for i,(h,u) in enumerate(zip(hs,ds))),
                'independent filter balance')
    print(f'Z052 PASS: hand cases, {len(exact)} angle, {len(cases)} intervals, {len(controls)} filters')


if __name__=='__main__':
    main()
