from fractions import Fraction as F
from itertools import product

ORIGINS = ((0,0),(2,0),(0,2))


def need(ok,label):
    if not ok:
        raise ValueError(label)


def clip(v,lo,hi):
    return max(lo,min(hi,v))


def project(a,b):
    if a>=0 and b>=0 and a+b<=2:
        return a,b
    d=clip((a-b+2)/2,0,2)
    choices=((F(0),clip(b,0,2)),(clip(a,0,2),F(0)),(d,2-d))
    return min(choices,key=lambda p:(p[0]-a)**2+(p[1]-b)**2)


def certify(a,b,x,y):
    need(x>=0 and y>=0 and x+y<=2,"candidate admissibility")
    need(all((a-x)*(u-x)+(b-y)*(v-y)<=0 for u,v in ORIGINS),
         "independent whole-triangle certificate")


def active(x,y):
    return (x==0,y==0,x+y==2)


def main():
    probes=tuple(F(i,2) for i in range(-4,5))
    cases=0
    for a,b in product(probes,repeat=2):
        x,y=project(a,b)
        certify(a,b,x,y)
        need(project(b,a)==(y,x),"exchange symmetry")
        cases+=1
    expected=[
        (-1,(0,1),(True,False,False)),
        (0,(0,1),(True,False,False)),
        (1,(1,1),(False,False,True)),
        (2,(F(3,2),F(1,2)),(False,False,True)),
        (3,(2,0),(False,True,True)),
        (4,(2,0),(False,True,True)),
    ]
    for t,p,edges in expected:
        q=project(F(t),F(1))
        need(q==p and active(*q)==edges,"fixed active witnesses")
        certify(F(t),F(1),*q)
    try:
        certify(F(2),F(1),F(1),F(1))
    except ValueError:
        pass
    else:
        raise RuntimeError("feasible but nonoptimal point accepted")
    print("independently certified projection cases:",cases)
    print("paper active-set cases:",len(expected))
    print("boundary equality, symmetry and invalid certificate: OK")


if __name__ == "__main__":
    main()
