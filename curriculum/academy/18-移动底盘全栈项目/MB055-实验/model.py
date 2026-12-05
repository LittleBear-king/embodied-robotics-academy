from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import json


def det(a):
    if not a:
        return 1
    return sum((-1)**j*v*det([row[:j]+row[j+1:] for row in a[1:]])
               for j,v in enumerate(a[0]))


def valid(a,n):
    if len(a)!=n or any(len(row)!=n or None in row for row in a):
        return False
    if any(a[i][j]!=a[j][i] for i in range(n) for j in range(n)):
        return False
    return all(det([[a[i][j] for j in ix] for i in ix])>=0
               for k in range(1,n+1) for ix in combinations(range(n),k))


def multiply(a,b):
    return [[sum(x*y for x,y in zip(row,col)) for col in zip(*b)] for row in a]


def sandwich(j,a):
    return multiply(multiply(j,a),list(zip(*j)))


def predict(case):
    if case.get('independent') is not True:
        return {'status':'joint_model_needed'}
    if case['heading'] not in range(4) or case['track']<=0:
        return {'status':'out_of_scope'}
    p,q=case['P'],case['Q']
    if not valid(p,3) or not valid(q,2):
        return {'status':'invalid_covariance'}
    distance=F(case['left']+case['right'],2)
    c,s=((1,0),(0,1),(-1,0),(0,-1))[case['heading']]
    fp=[[1,0,-distance*s],[0,1,distance*c],[0,0,1]]
    inv=F(1,case['track'])
    g=[[F(c,2),F(c,2)],[F(s,2),F(s,2)],[-inv,inv]]
    a,b=sandwich(fp,p),sandwich(g,q)
    out=[[x+y for x,y in zip(ar,br)] for ar,br in zip(a,b)]
    return {'status':'predicted','P':out}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    print(json.dumps({k:predict(case) for k,case in load().items()},sort_keys=True,default=str))
