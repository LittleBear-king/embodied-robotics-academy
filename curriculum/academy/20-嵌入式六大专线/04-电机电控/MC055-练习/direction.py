from fractions import Fraction as F
from itertools import product


def fit(samples, scale, namespace):
    if scale <= 0 or len(samples)<2:
        raise ValueError('invalid fixture')
    if any(key != namespace for key,_,_ in samples):
        return 'incomparable',()
    _,x0,y0=samples[0]
    if all(x==x0 for _,x,_ in samples):
        return ('unknown' if all(y==y0 for _,_,y in samples) else 'conflict'),()
    choices=[]
    for sign in (-1,1):
        slope=sign*scale
        offset=y0-slope*x0
        if all(slope*x+offset==y for _,x,y in samples):
            choices.append((slope,offset))
    return ('exact' if choices else 'conflict'),tuple(choices)


def reference(samples,scale,namespace):
    if any(key!=namespace for key,_,_ in samples):
        return 'incomparable',()
    pairs=[(x,y) for _,x,y in samples]
    slopes=set()
    for (x,y),(a,b) in product(pairs, repeat=2):
        if x==a and y!=b:
            return 'conflict',()
        if x!=a:
            slopes.add(F(y-b,x-a))
    if not slopes:
        return 'unknown',()
    if len(slopes)!=1:
        return 'conflict',()
    slope=slopes.pop()
    if abs(slope)!=scale:
        return 'conflict',()
    x,y=pairs[-1]
    return 'exact',((slope,y-slope*x),)



def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


if __name__=='__main__':
    rows=[('v1',4,0),('v1',6,-1),('v1',2,1)]
    check(fit(rows,F(1,2),'v1'),('exact',((F(-1,2),2),)))
    check(fit(rows+[('v1',8,-2)],F(1,2),'v1'),('exact',((F(-1,2),2),)))
    check(fit(rows+[('v1',8,0)],F(1,2),'v1'),('conflict',()))
    check(fit([('v1',4,0)]*2,F(1,2),'v1'),('unknown',()))
    check(fit([('v1',4,0),('v1',4,1)],F(1,2),'v1'),('conflict',()))
    check(fit(rows+[('v2',8,-2)],F(1,2),'v1'),('incomparable',()))
    for bad in (0,-1):
        try:
            fit(rows,bad,'v1')
        except ValueError:
            pass
        else:
            raise AssertionError('invalid scale accepted')
    check(fit([('v1',x+2,y) for _,x,y in rows],F(1,2),'v1'),
          ('exact',((F(-1,2),3),)))
    check(fit([('v1',x,-y) for _,x,y in rows],F(1,2),'v1'),
          ('exact',((F(1,2),-2),)))
    check(fit(rows,F(2),'v1'),('conflict',()))
    check(fit(list(reversed(rows)),F(1,2),'v1'),fit(rows,F(1,2),'v1'))
    count=0
    for p,q,r,scale in product(product(range(-2,3),repeat=2),
                               product(range(-2,3),repeat=2),
                               product(range(-2,3),repeat=2),
                               (F(1,2),F(1),F(2))):
        pairs=[('v1',x,y) for x,y in (p,q,r)]
        check(fit(pairs,scale,'v1'),reference(pairs,scale,'v1'))
        count+=1
    print('fixed: mapping y=2-x/2, held-out agrees, zero-only/mixed epoch refused')
    print('independent pairwise checks:',count)
