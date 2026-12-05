import argparse
from fractions import Fraction as F
from itertools import combinations,product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def extrema(x):
    return [str(min(x)),str(max(x))]


def vertices(rows,q):
    if len({x for x,v,w in rows})==1:
        x=rows[0][0]
        ls,hs=zip(*[(a,b) for _,a,b in rows])
        lo,hi=max(ls),min(hs)
        if lo>hi:return dict(kind='empty')
        ranges=[list(map(str,(lo,hi))) if z==x else [None,None] for z in q]
        return dict(kind='unbounded',k=[None,None],b=ranges[0],q=ranges)
    edges=[(x,y) for x,a,b in rows for y in (a,b)]
    seen=set()
    for (x,y),(p,qv) in combinations(edges,2):
        if p==x:continue
        k=F(qv-y,p-x)
        b=y-x*k
        if all(l<=b+k*z<=h for z,l,h in rows):
            seen.add((b,k))
    if not seen:return dict(kind='empty')
    return dict(kind='bounded',k=extrema([k for b,k in seen]),
                b=extrema([b for b,k in seen]),
                q=[extrema([b+k*x for b,k in seen]) for x in q])


def main():
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model queries cards loose gate grid'.split()) and
            d['model']=='paper-parameter-bands-v1' and d['queries']==[0,2,4,6],'schema')
    hand=[dict(kind='bounded',b=['1','2'],k=['3/2','9/4'],q=[['1','2'],['5','6'],['8','10'],['11','29/2']]),
          dict(kind='bounded',b=['2','2'],k=['3/2','2'],q=[['2','2'],['5','6'],['8','10'],['11','14']]),
          dict(kind='bounded',b=['2','2'],k=['3/2','3/2'],q=[['2','2'],['5','5'],['8','8'],['11','11']]),
          dict(kind='unbounded',b=[None,None],k=[None,None],q=[[None,None],['6','6'],[None,None],[None,None]]),
          dict(kind='empty'),dict(kind='invalid'),dict(kind='no_obs'),dict(kind='empty'),
          dict(kind='unbounded',b=['0','1'],k=[None,None],q=[['0','1'],[None,None],[None,None],[None,None]])]
    require(d['cards']==hand,'hand compatible strips')
    require(d['loose']==[['7','11'],['10','31/2']], 'marginal box is not joint')
    require(d['gate']==['none','unknown','all','all','unknown','all','not_applicable'],
            'task quantifiers and no vacuous permission')
    grid=[]
    for pos,lows,widths in product(((-2,0,3),(0,0,2),(1,1,1),(0,1,4)),
                                   product(range(-1,2),repeat=3),product((0,1,2),repeat=3)):
        grid.append(vertices([(x,v,v+w) for x,v,w in zip(pos,lows,widths)],d['queries']))
    require(d['grid']==grid,'independent vertices and aligned observations')
    print(f'Z048 PASS: 9 hand strips, box and gates, {len(grid)} exact independent strip queries')


if __name__=='__main__':
    main()
