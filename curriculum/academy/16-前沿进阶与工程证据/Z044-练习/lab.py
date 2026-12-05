import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

Z=((1,0),(0,-1),(-1,0),(0,1))
X=(2,1,0,-1,3,0,2,-2)
V=(3,)*8


def phase(n,k,d):
    return (-F(k*d,n))%1


def match(n,upper,obs):
    if n<=0 or upper<0 or any(not 0<=k<n or not 0<=tol<=F(1,2)
                              for k,p,tol,wired in obs):
        return ['invalid',[]]
    live=[(k,p%1,tol) for k,p,tol,wired in obs if wired]
    chosen=[]
    for d in range(upper+1):
        if all(min(z,1-z)<=e for k,p,e in live
               for z in (abs(phase(n,k,d)-p),)):
            chosen.append(d)
    return ['absent' if not live else 'none' if not chosen else
            'one' if len(chosen)==1 else 'many',chosen]



def mul(a,b):
    return a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]


def original(x,k):
    terms=[mul((v,0),Z[(k//2*i)%4]) for i,v in enumerate(x)]
    return sum(z[0] for z in terms),sum(z[1] for z in terms)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    out=p.parse_args().out
    f=(4,F(1,3),0,True);g=(3,F(3,4),0,True); h=(8,F(2,3),0,True)
    cards=[match(12,11,[f]),match(12,11,[f,g]),match(12,11,[f,h]),
           match(12,23,[f,g]),match(12,11,[f,(3,F(3,4),0,False)]),
           match(12,11,[(3,F(3,4),0,False)]),match(12,11,[f,(4,0,0,True)]),
           match(32,31,[(1,F(1,32),F(1,16),True)]),
           match(12,11,[(12,0,0,True)])]
    dots=[]
    for x,d,k in product((X,V),range(-2,9),(0,2,4,6)):
        X0=original(x,k)
        Y=mul(X0,Z[(k//2*d)%4])
        dots.append([list(X0),list(Y),None if X0==(0,0) else str(phase(8,k,d))])
    grid=[]
    for n in (4,6,8,12):
        for d,k in product(range(n),range(n)):
            for delta in (0,1):
                v=(k+delta)%n
                o=[(k,phase(n,k,d),0,True),(v,phase(n,v,d),0,True)]
                grid.append(match(n,2*n-1,o))
    out.mkdir()
    d=dict(model='paper-cycle-delay-v1',cards=cards,root_grid=dots,alias_grid=grid,
           wrap=[str(phase(12,k,5)) for k in range(1,4)],
           edge=[[1,0,0,0],[0,0,0,0]])
    (out/'report.json').write_text(json.dumps(d,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
