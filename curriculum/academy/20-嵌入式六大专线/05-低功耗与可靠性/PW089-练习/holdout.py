"""Toy labels only: no files, cells, charge data, or training framework."""
from fractions import Fraction as F
from itertools import product

A='A'
B='B'
# family, origin, x, y
def blocks(f,shift):
    return tuple((f,f+'-origin',x,x+shift) for x in range(4))

def eligible(train,test):
    if not train or not test or any(f is None or o is None for f,o,x,y in (*train,*test)):
        return 'unknown'
    if ({r[0] for r in train}&{r[0] for r in test}
        or {r[1] for r in train}&{r[1] for r in test}):
        return 'leak'
    return 'scorable'

def score(train,test):
    label=eligible(train,test)
    if label!='scorable':
        return label,None
    offset=F(sum(y-x for f,o,x,y in train),len(train))
    err=tuple(x+offset-y for f,o,x,y in test)
    return ('pass' if max(map(abs,err))<=1 else 'fail'),(sum(map(abs,err))/len(err),max(map(abs,err)))

def reference(train,test):
    if not train or not test or any(f is None or o is None for f,o,x,y in (*train,*test)):
        return 'unknown',None
    for a,b in product(train,test):
        if a[0]==b[0] or a[1]==b[1]:
            return 'leak',None
    n=len(train)
    residual=tuple(sum((x-xx)+(yy-y) for _,_,xx,yy in train) for _,_,x,y in test)
    peak=max(map(abs,residual))
    return ('fail' if peak>n else 'pass'),(F(sum(map(abs,residual)),n*len(test)),F(peak,n))

def main():
    a,b=blocks(A,0),blocks(B,3)
    anchors=[
        (a,b,('fail',(F(3),F(3)))),
        (b,a,('fail',(F(3),F(3)))),
        (a,a,('leak',None)),
        (a,((B,a[0][1],0,0),),('leak',None)),
        (a,((B,None,0,0),),('unknown',None)),
        (a,blocks(B,0),('pass',(F(0),F(0)))),
        (a,blocks(B,1),('pass',(F(1),F(1)))),
        ((),b,('unknown',None)),
    ]
    for train,test,want in anchors:
        if score(train,test)!=want or reference(train,test)!=want:
            raise RuntimeError((train,test))
    count=0
    for sa,sb,i,j in product(range(-3,4),range(-3,4),range(1,5),range(1,5)):
        tr,te=blocks(A,sa)[:i],blocks(B,sb)[:j]
        if score(tr,te)!=reference(tr,te):
            raise RuntimeError((tr,te))
        count+=1
    # Same-family leakage can give a perfect number before eligibility is checked.
    naive=F(sum(abs(x-y) for _,_,x,y in a[2:]),len(a[2:]))
    if naive!=0 or score(a[:2],a[2:])!=('leak',None):
        raise RuntimeError('record-wise split')
    print(f'anchors=8 checks={count} same_family_naive=0 cross_mae=3 no_io=true')
if __name__=='__main__':
    main()
