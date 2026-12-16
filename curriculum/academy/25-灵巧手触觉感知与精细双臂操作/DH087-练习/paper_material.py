"""DH087: offline shortcut diagnosis on invented paper cards."""
from fractions import Fraction as F
from itertools import product
import numpy as np


POINTS = tuple(product((0,1), repeat=3))  # X, M, Y.


def need(ok, why):
    if not ok:
        raise ValueError(why)


def report(n, errors, changed, bad_pair_sides, bad_pairs):
    total = sum(n)
    group = tuple(F(e,k) if k else None for e,k in zip(errors,n))
    return (tuple(n), tuple(errors), F(sum(errors),total), group,
            None if None in group else max(group),
            F(changed,total), F(bad_pair_sides,2*total), F(bad_pairs,total))


def rows(data):
    need(bool(data),"no paper rows")
    n = [0,0]
    err = [[0,0],[0,0],[0,0]]
    changed = [0,0,0]
    sides = [0,0,0]
    bad = [0,0,0]
    for x,m,y in data:
        need(all(type(z) is int and z in (0,1) for z in (x,m,y)), "not a paper bit")
        g = 0 if m==y else 1
        n[g] += 1
        normal, flipped = (x,m,0),(x,1-m,0)
        for i,(p,q) in enumerate(zip(normal,flipped)):
            err[i][g] += p!=y
            changed[i] += p!=q
            sides[i] += int(p!=y)+int(q!=y)
            bad[i] += (p!=y or q!=y)
    return tuple(report(n,err[i],changed[i],sides[i],bad[i]) for i in range(3))


def histogram(data):
    x,m,y = np.asarray(data,dtype=np.int64).T
    cubes = np.bincount(4*x+2*m+y,minlength=8)
    xx,mm,yy = np.array(POINTS,dtype=np.int64).T
    split = (mm != yy).astype(np.int64)
    n = tuple(int(cubes[split==i].sum()) for i in range(2))
    estimates = (xx,mm,np.zeros(8,dtype=np.int64))
    pair = (xx,1-mm,np.zeros(8,dtype=np.int64))
    summary = []
    for a,b in zip(estimates,pair):
        wrong,pair_wrong = a!=yy,b!=yy
        errors = tuple(int(cubes[(split==i)&wrong].sum()) for i in range(2))
        summary.append(report(n,errors,int(cubes[a!=b].sum()),
                       int(cubes[wrong].sum()+cubes[pair_wrong].sum()),
                       int(cubes[wrong|pair_wrong].sum())))
    return tuple(summary)


def compare(data):
    a,b = rows(data),histogram(data)
    need(a==b,"independent grid counts")
    return a


def make(aligned,conflict):
    g = [(x,y,y) for x,y in ((1,0),(1,1),(0,0),(1,1))]
    h = [(x,1-y,y) for x,y in ((1,0),(1,1),(0,0),(1,1))]
    return tuple(g*aligned+h*conflict)


def validate_pair(x, x2, root, root2):
    a,m,y = x
    b,n,z = x2
    need(a==b and y==z and n==1-m and root==root2, "not a lawful counterfactual")


def reject(fun,msg):
    try:
        fun()
    except ValueError as e:
        need(str(e)==msg,("unexpected rejection",e))
    else:
        raise ValueError("bad paper input passed")


def port(report0,p):
    if None in report0[3]:
        raise ValueError("group not supported")
    a,b = report0[3]
    return (1-p)*a+p*b


def main():
    train = make(7,1)
    leave = make(1,7)
    ta,tb,tc = compare(train)
    va,vb,vc = compare(leave)
    need(ta[2]==va[2]==F(1,4) and tb[2]==F(1,8) and vb[2]==F(7,8),"average reversal")
    need(ta[4]==va[4]==F(1,4) and tb[4]==vb[4]==1,"worst groups")
    need(ta[5]==tc[5]==0 and tb[5]==1 and tb[6:]==(F(1,2),1),"different invariances")
    need(tc[2]==vc[2]==F(1,2),"constant is not accurate")
    need(port(tb,F(1,4))==port(ta,F(1,4))==F(1,4),"composition crossing")
    for q in (F(1,6), F(3,10)):
        need(port(tb,q)==q,"stable risk slope")
    need(compare(tuple((1-x,1-m,1-y) for x,m,y in train))[:2]==(ta,tb),"rename binary classes")
    need(all(F(sum(m!=y0 for x,m,y0 in train if m==k),
                    sum(m==k for x,m,y0 in train))==F(1,8) for k in (0,1)), "coarse group trap")
    validate_pair((0,0,0),(0,1,0),"root","root")
    reject(lambda: validate_pair((0,0,0),(0,1,1),"root","root"),"not a lawful counterfactual")
    single = compare(make(2,0))[1]
    need(single[4] is None,"absent group is not safe")
    reject(lambda: port(single,F(1,4)),"group not supported")
    reject(lambda: compare(((False,0,0),)),"not a paper bit")
    count = 0
    missing = 0
    for ns in product(range(3),repeat=len(POINTS)):
        if not any(ns):
            continue
        d = tuple(row for row,n in zip(POINTS,ns) for _ in range(n))
        scores = compare(d)
        count += 1
        missing += scores[0][4] is None
    print(f"paper-only tables={count} absent_group={missing} named=12")
    print("training shortcut=1/8 held shortcut=7/8 stable=1/4 paired_shortcut=1")


if __name__ == "__main__":
    main()
