import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def cross(r,s):
    return tuple(r[(i+1)%3]*s[(i+2)%3]-r[(i+2)%3]*s[(i+1)%3] for i in range(3))


def vel(r,w,cv,pv):
    delta=cross((0,w,0),r)
    return tuple(v+d-b for v,d,b in zip(cv,delta,pv))


def bottom(r,w,u,z,b,bz,state):
    x,_,n=vel((0,0,-r),w,(u,0,z),(b,0,bz))
    mode={'apart':'apart','unknown':'unknown'}.get(state)
    if mode is None:
        mode='depart' if n>0 else 'approach' if n<0 else 'slip' if x else 'roll_candidate' if w else 'relative_rest'
    return x,n,mode


def normal(a,left,right,origin):
    if min(left,right)<0:
        return None
    n=left+right
    m=sum(cross((x-origin,0,0),(0,0,f))[1] for x,f in ((-a,left),(a,right)))
    cp=F(a*(right-left),n) if n else None
    return [str(n),str(m),str(cp) if cp is not None else None]


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    out=ap.parse_args().out
    rd=[(6,0,0,0,3,'closed'),(0,0,0,0,3,'closed'),(10,0,4,0,3,'closed'),
        (10,0,2,0,3,'closed'),(6,1,0,0,3,'closed'),(6,-1,0,0,3,'closed'),
        (6,0,0,0,3,'apart'),(6,0,0,0,3,'unknown'),(4,0,4,0,0,'closed')]
    rolls=[bottom(2,w,u,z,b,bz,s) for u,z,b,bz,w,s in rd]
    poses=[]
    for c,s in [(1,0),(0,1),(0,-1),(-1,0),(F(3,5),F(4,5)),(F(3,5),F(-4,5))]:
        poses.append([str(3-2*s),str(2-2*c),'3','0'])
    edges=[]
    for w,z in ((2,0),(2,4),(-2,4),(0,0)):
        edges.append([vel((x,0,0),w,(0,0,z),(0,0,0))[2] for x in (-2,2)])
    points=[(2,4,2,0),(2,3,3,0),(2,6,0,0),(2,4,2,1),(2,0,0,0),(2,-1,1,0)]
    pair=[((-2,0,0),(0,1,3)),((2,0,0),(0,-1,3))]
    fs=[sum(f[i] for _,f in pair) for i in range(3)]
    ms=[sum(cross(q,f)[i] for q,f in pair) for i in range(3)]
    gridvel=[vel((x,0,z),w,(u,0,v),(b,0,bz)) for x,z,w,u,v,b,bz in product(range(-2,3),repeat=7)]
    gridload=[normal(a,l,r,o) for a,l,r,o in product(range(1,5),range(6),range(6),range(-3,4))]
    delay=[(7-2*3)*2,(5-2*3)*2]
    out.mkdir()
    d=dict(model='paper-roll-v1',rolls=rolls,poses=poses,edges=edges,
           points=[normal(*p) for p in points],couple=[fs,ms],gridvel=gridvel,
           gridload=gridload,net=[delay,sum(delay)])
    (out/'report.json').write_text(json.dumps(d,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
