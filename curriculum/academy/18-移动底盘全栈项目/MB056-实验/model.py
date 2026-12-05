from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import json


def determinant(a):
    if not a:
        return 1
    return sum((-1)**j*v*determinant([row[:j]+row[j+1:] for row in a[1:]])
               for j,v in enumerate(a[0]))


def valid(a,n):
    return (len(a)==n and all(len(row)==n for row in a)
            and all(a[i][j]==a[j][i] for i in range(n) for j in range(n))
            and all(determinant([[a[i][j] for j in idx] for i in idx])>=0
                    for k in range(1,n+1) for idx in combinations(range(n),k)))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def update(case):
    m=list(map(F,case['m']))
    p=[list(map(F,row)) for row in case['P']]
    n=len(m)
    if n not in (1,3) or not valid(p,n):
        return {'status':'invalid_covariance'}
    held={'m':m,'P':p}
    if case.get('z') is None:
        return dict(held,status='held_missing')
    if case.get('aligned') is not True or case.get('independent') is not True:
        return dict(held,status='held_contract')
    h=list(map(F,case['H']))
    r=F(case['R'])
    if r<0 or len(h)!=n:
        return {'status':'invalid_measurement_model'}
    cross=[dot(row,h) for row in p]
    s=dot(cross,h)+r
    innovation=F(case['z'])-dot(h,m)
    if s==0:
        return dict(held,status='degenerate_consistent' if innovation==0 else 'degenerate_conflict')
    k=[x/s for x in cross]
    a=[[(i==j)-k[i]*h[j] for j in range(n)] for i in range(n)]
    ap=[[dot(row,col) for col in zip(*p)] for row in a]
    cov=[[dot(ap[i],a[j])+k[i]*r*k[j] for j in range(n)] for i in range(n)]
    return {'status':'updated','m':[x+y*innovation for x,y in zip(m,k)],
            'P':cov,'gain':k,'innovation':innovation,'S':s}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    print(json.dumps({key:update(value) for key,value in load().items()},sort_keys=True,default=str))
