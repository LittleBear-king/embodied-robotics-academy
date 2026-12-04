from fractions import Fraction as F
from itertools import product


def sign(x):
    return (x>0)-(x<0)


def rest(total,static,kinetic):
    if not 0<=kinetic<=static:
        raise ValueError('invalid magnitudes')
    if abs(total)<=static:
        return 'stick',-total,F(0)
    s=sign(total)
    return ('positive' if s>0 else 'negative'),-s*kinetic,total-s*kinetic


def direction(lo,hi,fresh):
    if lo>hi:
        raise ValueError('inverted interval')
    if not fresh or lo<=0<=hi:
        return None
    return 1 if lo>0 else -1


def candidates(net,spread,static,kinetic):
    if spread<0 or not 0<=kinetic<=static:
        raise ValueError('invalid envelope')
    lo,hi=net-spread,net+spread
    return ({'negative'} if lo < -static else set()) | (
        {'positive'} if hi>static else set()) | (
        {'stick'} if lo<=static and hi>=-static else set())


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


if __name__=='__main__':
    for total,expected in (
        (0,('stick',0,0)),(2,('stick',-2,0)),(-2,('stick',2,0)),
        (F(5,2),('positive',-1,F(3,2))),(-3,('negative',1,-2))):
        check(rest(total,2,1),expected)
    check(rest(F(3,2)+1,2,1),('positive',-1,F(3,2)))
    check(rest(F(3,2)-1,2,1),('stick',F(-1,2),0))
    check(rest(-1+F(7,2),2,1),('positive',-1,F(3,2)))
    check(direction(F(1,8),F(1,4),True),1)
    check(direction(F(-1,4),F(-1,8),True),-1)
    check(direction(0,F(1,4),True),None)
    check(direction(F(1,8),F(1,4),False),None)
    check(candidates(0,3,2,1),{'positive','negative','stick'})
    for fn,args in ((rest,(0,1,2)),(direction,(1,-1,True)),
                    (candidates,(0,-1,2,1))):
        try:
            fn(*args)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid fixture accepted')
    check(candidates(2,0,2,1),{'stick'})
    check(candidates(F(5,2),F(1,2),2,1),{'stick','positive'})
    check(candidates(3,F(1,2),2,1),{'positive'})
    check(candidates(-3,F(1,2),2,1),{'negative'})
    check(rest(0,0,0),('stick',0,0))
    check(rest(F(1,2),0,0),('positive',0,F(1,2)))
    for q in (F(0),F(1,2),F(2),F(5,2),F(11,4)):
        pos=rest(q,2,1)
        neg=rest(-q,2,1)
        check(neg,('negative' if pos[0]=='positive' else 'stick',-pos[1],-pos[2]))
    n=0
    for threshold,k,net,spread in product(range(6),range(6),range(-10,11),range(8)):
        if k>threshold:
            continue
        expected=set()
        for doubled in range(2*(net-spread),2*(net+spread)+1):
            q=F(doubled,2)
            # Independent equilibrium search over the entire static interval.
            possible=[F(j,2) for j in range(-2*threshold,2*threshold+1) if q+F(j,2)==0]
            expected.add('stick' if possible else ('positive' if q>0 else 'negative'))
            if not possible:
                check(rest(q,threshold,k)[1],-k if q>0 else k)
        check(candidates(net,spread,threshold,k),expected)
        n+=1
    print('fixed: threshold sticks; guessed sign can initiate unintended motion; uncertain rest stays explicit')
    print('independent static equilibrium sets:',n)
