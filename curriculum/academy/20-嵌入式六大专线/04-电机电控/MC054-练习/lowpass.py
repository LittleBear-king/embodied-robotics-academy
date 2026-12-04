from fractions import Fraction as F
from itertools import product
from math import acos, pi


def replay(a, values, seed=0):
    if not 0 <= a < 1:
        raise ValueError('invalid old-output weight')
    y=F(seed)
    out=[]
    for x in values:
        y=a*y+(1-a)*x
        out.append(y)
    return out


def direct(a,values,seed):
    return [a**(k+1)*seed+(1-a)*sum(
        a**(k-i)*x for i,x in enumerate(values[:k+1]))
        for k in range(len(values))]


def gain_squared(a,cos_w):
    return (1-a)**2 / (1+a*a-2*a*cos_w)


def half_power_cos(a):
    if a==0:
        return None
    c=1-(1-a)**2/(2*a)
    return c if -1<=c<=1 else None


def first_at_least(vals,thr):
    return next((k for k,v in enumerate(vals,1) if v>=thr),None)


def check(actual,expected):
    if actual!=expected:
        raise AssertionError((actual,expected))


if __name__=='__main__':
    for a, expected in ((F(1,2),(F(1,3),4,F(3,4),F(1))),
                        (F(3,4),(F(1,7),9,F(23,24),F(3)))):
        ny, n, c, delay=expected
        check(replay(a,[1,-1],-ny),[ny,-ny])
        check(first_at_least(replay(a,[1]*12),F(9,10)),n)
        check(half_power_cos(a),c)
        check(gain_squared(a,c),F(1,2))
        check(gain_squared(a,1),1)
        check(a/(1-a),delay)
        print(a,'nyquist=',ny,'updates90=',n,'corner/nyquist=',round(acos(c)/pi,6),'dc-delay=',delay)
    a=F(1,2)
    wave=replay(a,[1,0,-1,0],F(-1,5))
    check(wave,[F(2,5),F(1,5),F(-2,5),F(-1,5)])
    check(wave[0]**2+wave[1]**2,gain_squared(a,0))
    check(replay(a,[1,2,3,4],-1),[0,1,2,3])
    check(half_power_cos(F(1,10)),None)
    check(half_power_cos(F(0)),None)
    check(replay(F(0),[1,0,-1],9),[1,0,-1])
    for a in (F(1),F(-1,2)):
        try:
            replay(a,[1])
        except ValueError:
            pass
        else:
            raise AssertionError('invalid weight accepted')
    n=0
    for a,seed,values in product((F(0),F(1,10),F(1,2),F(3,4)),range(-1,2),
                                 product(range(-2,3),repeat=5)):
        check(replay(a,values,seed),direct(a,values,seed))
        n+=1
    print('independent direct-weight records:',n)
