import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def normal(g,m,u,h):
    if g<0 or min(m,h)<=0:
        return None
    v=max(u,-F(g,h))
    j=m*(v-u)
    return [str(g+h*v),str(v),str(j),str(j/h),None]


def cone(x,y,n):
    if n<0:
        return None
    r=F(n,2)
    return [abs(x)+abs(y)<=r,x*x+y*y<=r*r,max(abs(x),abs(y))<=r]


def mode(a,b,s):
    if s=='s':
        return 'apart'
    if s=='u':
        return 'unknown'
    lo,hi=a[0]-b[1],a[1]-b[0]
    mn=0 if lo<=0<=hi else min(abs(lo),abs(hi))
    mx=max(abs(lo),abs(hi))
    return 'high' if mn>=2 else 'low' if mx<=1 else 'mixed'


def track(windows):
    old=None
    age=0
    res=[]
    for a,b,cl in windows:
        if cl!='high' or a!=old:
            age=0
        if cl=='high':
            age+=b-a
        res.append([cl,str(age),str(b) if age>=2 else None])
        old=b
    return res


def infer(f,m,band):
    out=[]
    if m%2==0:
        for c in range(5):
            if band is not None and not band[0]<=c<=band[1]:
                continue
            i=f-c+m//2
            if i%2:
                continue
            l=i//2;r=l-m//2
            if 0<=l<=4 and 0<=r<=4:
                out.append([l,c,r])
    out.sort()
    labels=[(1 if min(col)>0 else 0 if max(col)==0 else None) for col in zip(*out)]
    return [out,labels] if out else None


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    out=parser.parse_args().out
    ncases=[(0,2,-3,F(1)),(0,2,-3,F(1,2)),(1,2,-3,F(1,4)),(1,2,-3,F(1,2)),
            (1,2,-2,F(1,2)),(-1,2,-2,F(1,2)),(1,2,-2,F(0))]
    force=[(2,2,6),(3,3,6),(4,0,6),(F(9,5),F(12,5),6),(0,0,0),(1,0,0),(0,0,-1)]
    windows=[(0,1,(3,3),(3,3),'c'),(1,2,(0,0),(3,3),'c'),(2,3,(0,0),(3,3),'c'),
             (3,4,(2,4),(1,3),'c'),(4,5,(9,9),(0,0),'s'),(5,6,(9,9),(0,0),'u'),
             (6,7,(2,2),(0,0),'c'),(8,9,(2,2),(0,0),'c'),(9,10,(2,2),(0,0),'c')]
    feed=[(a,b,mode(up,board,k)) for a,b,up,board,k in windows]
    steps=[]
    for cs in product(('high','low','mixed','unknown','apart'),repeat=3):
        for widths in product((F(1,2),F(1),F(2)),repeat=3):
            for gap in (0,F(1,2)):
                a,b,c=widths
                steps.append(track([(0,a,cs[0]),(a+gap,a+b+gap,cs[1]),
                                    (a+b+gap,a+b+c+gap,cs[2])]))
    bands=[None,(0,2),(2,2),(5,5)]
    h=F(1,2)
    fw=(F(1),-h*4)
    w=-h*4/(1+4*h*h)
    bk=(1+h*w,w)
    def output(pair):
        x,v=pair
        return list(map(str,(x,v,2*x*x+v*v/2)))
    d=dict(model='paper-capstone-v1',
           normal=[normal(*x) for x in ncases],force=[cone(*x) for x in force],
           windows=track(feed),observations=[infer(4,0,b) for b in bands],
           energy=[output(fw),output(bk)],
           roll=[[u-r*w-board,u] for u,r,w,board in ((6,2,3,0),(0,2,3,0),(10,2,3,4))],
           gridn=[normal(*x) for x in product(range(4),range(1,4),range(-5,4),(F(1,4),F(1,2),F(1)))],
           gridf=[cone(*x) for x in product(range(-5,6),range(-5,6),range(8))],
           gridt=steps,
           grido=[infer(*x) for x in product(range(13),range(-8,9),bands)])
    out.mkdir()
    (out/'report.json').write_text(json.dumps(d,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
