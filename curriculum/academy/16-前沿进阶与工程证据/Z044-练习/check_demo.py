import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def task(s):
    return ['none' if not s else 'one' if len(s)==1 else 'many',s]


def root_seq(x,k,v):
    # Independently index the delayed signal, and dot with the root table.
    C=(1,0,-1,0); S=(0,-1,0,1)
    vals=[x[(i-v)%8] for i in range(8)]
    return [sum(y*vec[(i*k//2)%4] for i,y in enumerate(vals)) for vec in (C,S)]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model cards root_grid alias_grid wrap edge'.split()) and
            d['model']=='paper-cycle-delay-v1','schema')
    require(d['cards']==[['many',[2,5,8,11]],['one',[5]],['many',[2,5,8,11]],
                         ['many',[5,17]],['many',[2,5,8,11]],['absent',list(range(12))],
                         ['none',[]],['many',[0,1,29,30,31]],['invalid',[]]],'hand alias cases')
    require(d['wrap']==['7/12','1/6','3/4'],'hand wrap change')
    x=(0,0,0,1)
    require(d['edge']==[[x[(i-1)%4] for i in range(4)],
                        [x[i-1] if i else 0 for i in range(4)]],'hand window edge')
    rows=[]
    for x,v,k in product(((2,1,0,-1,3,0,2,-2),(3,)*8),range(-2,9),(0,2,4,6)):
        re,im=root_seq(x,k,0)
        after=root_seq(x,k,v)
        if re==im==0:
            require(after==[0,0],'excitation in circular contract')
            p_obs=None
        else:
            a,b=after
            val=(re*a+im*b,re*b-im*a)
            # Use arguments of the measured conjugate product, not phase of d.
            lu=[val[0]>0 and val[1]==0,val[0]==0 and val[1]>0,
                val[0]<0 and val[1]==0,val[0]==0 and val[1]<0]
            require(sum(lu)==1,'quarter-turn cross product')
            require(val[0]**2+val[1]**2==(re*re+im*im)**2,'unit amplitude')
            p_obs=str(F(lu.index(True),4))
        rows.append([[re,im],after,p_obs])
    require(d['root_grid']==rows,'shift time domain and transform directly')
    grid=[]
    for n in (4,6,8,12):
        for base,k in product(range(n),range(n)):
            for step in (0,1):
                v=(k+step)%n
                possibilities=[i for i in range(2*n)
                               if (i-base)*k%n==0 and (i-base)*v%n==0]
                grid.append(task(possibilities))
    require(d['alias_grid']==grid,'independent congruence')
    # Verify wrapped hand example by checking explicit integer phase representatives.
    near=[i for i in range(32) if any(abs(-F(i,32)-F(1,32)-j)<=F(1,16)
                                      for j in (-2,-1,0,1))]
    require(d['cards'][7]==task(near),'closed circular distance')
    print(f'Z044 PASS: 9 hand query cards, {len(rows)} independent DFT checks, {len(grid)} congruence queries')


if __name__=='__main__':
    main()
