from fractions import Fraction as F
from itertools import product


def fixture(q,v,a):
    return q+v+2*a


def run(q,v,a,policy,cap=None,scale=2):
    if cap is not None and cap<0:
        raise ValueError('negative cap')
    if policy=='position':
        request=q
    elif policy=='model':
        request=q+v+scale*a
    else:
        raise ValueError('unknown policy')
    actual=request if cap is None else min(cap,max(-cap,request))
    want=fixture(q,v,a)
    return request,actual,want,actual-want


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


if __name__=='__main__':
    expected=[
        ((2,0,0),None,2,((2,2,2,0),(2,2,2,0))),
        ((2,1,1),None,2,((2,2,5,-3),(5,5,5,0))),
        ((2,1,-1),None,2,((2,2,1,1),(1,1,1,0))),
        ((2,1,1),4,2,((2,2,5,-3),(5,4,5,-1))),
        ((2,1,1),None,4,((2,2,5,-3),(7,7,5,2))),
        ((2,1,1),None,6,((2,2,5,-3),(9,9,5,4))),
    ]
    for state,cap,scale,want in expected:
        check(tuple(run(*state,p,cap,scale) for p in ('position','model')),want)
    check(run(2,2,-1,'position'),(2,2,2,0))
    check(run(2,-1,1,'model'),(3,3,3,0))
    check(run(2,1,1,'model',5,4),(7,5,5,0))
    check(run(2,1,1,'model',2),(5,2,5,-3))
    check(run(2,1,1,'position',2),(2,2,5,-3))
    for p in ('position','model'):
        check(run(-2,-1,-1,p,4),tuple(-z for z in run(2,1,1,p,4)))
    for p,cap in (('model',-1),('bad',1)):
        try:
            run(0,0,0,p,cap)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid fixture')
    n=0
    for q,v,a,c,s,p in product(range(-2,3),range(-2,3),range(-2,3),
                                (None,0,1,4),range(5),('position','model')):
        req,adopt,true,err=run(q,v,a,p,c,s)
        # Independent convert back to acceleration for this defined plant.
        acc=F(adopt-v-q,2)
        check(err,2*(acc-a))
        if c is not None:
            direction=(req>0)-(req<0)
            check(adopt,direction*min(abs(req),c))
        check(true,req+(0 if p=='model' else v)+
              ((2-s)*a if p=='model' else 2*a))
        n+=1
    print('static ties; changing dynamics reverses residual; exact model at cap 4 leaves -1')
    print('independent acceleration ledgers:',n)
