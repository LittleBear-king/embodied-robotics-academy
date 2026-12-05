import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('report',type=Path)
    d=json.loads(ap.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model rolls poses edges points couple gridvel gridload net'.split())
            and d['model']=='paper-roll-v1','schema')
    require(d['rolls']==[[0,0,'roll_candidate'],[-6,0,'slip'],[0,0,'roll_candidate'],
                         [2,0,'slip'],[0,1,'depart'],[0,-1,'approach'],[0,0,'apart'],
                         [0,0,'unknown'],[0,0,'relative_rest']],'manual roll modes')
    require(d['edges']==[[4,-4],[8,0],[0,8],[0,0]],'manual edge lift')
    require(d['points']==[['6','4','-2/3'],['6','0','0'],['6','12','-2'],
                          ['6','10','-2/3'],['0','0',None],None],'manual loading')
    require(d['net']==[[2,-2],0] and d['couple']==[[0,0,6],[0,0,-4]],'counterexamples')
    # Recover the old point from the inverse rigid pose and check the new
    # bottom exactly attains the minimum radius projection.
    for (c,s),vals in zip([(1,0),(0,1),(0,-1),(-1,0),(F(3,5),F(4,5)),(F(3,5),F(-4,5))],d['poses']):
        x,z,qx,qz=map(F,vals)
        def inv(xx,zz):
            return c*(xx-3)-s*(zz-2),s*(xx-3)+c*(zz-2)
        require(inv(x,z)==(0,-2) and (qx,qz)==(3,0),'inverse material point')
        q=inv(qx,qz)
        require(q[0]**2+q[1]**2==4 and ((x,z)==(qx,qz))==(c==1),'bottom and distinct identity')
    require(len(d['poses'])==6,'pose coverage')
    # Differentiate the exact rational rotation parametrized by
    # tan(theta/2) at zero. Numerators before division are
    # (1-t²)x+2tz and -2tx+(1-t²)z; the denominator's slope is zero.
    vgrid=[]
    for x,z,w,u,v,b,bz in product(range(-2,3),repeat=7):
        speed_x=F(w,2)*(2*z)
        speed_z=F(w,2)*(-2*x)
        vgrid.append([int(u+speed_x-b),0,int(v+speed_z-bz)])
    require(d['gridvel']==vgrid,'rational rotation tangent')
    require(len(d['gridload'])==1008,'load coverage')
    for (a,l,r,o),(n,m,p) in zip(product(range(1,5),range(6),range(6),range(-3,4)),d['gridload']):
        n,m=F(n),F(m)
        require(n==l+r,'net normal')
        if n==0:
            require(p is None and m==0,'undefined CoP')
        else:
            cp=F(p)
            # Invert the barycentric mixture and then shift the moment
            # from its equivalent load point to the requested origin.
            require(-a<=cp<=a and (cp+a)*n/(2*a)==r and (a-cp)*n/(2*a)==l
                    and m==(o-cp)*n,'barycentric reconstruction')
    print(f'Z038 PASS: 9 roll, 6 pose, 4 edge, 6 load, {len(vgrid)} velocity, {len(d["gridload"])} force cases')


if __name__=='__main__':
    main()
