from fractions import Fraction as F
from itertools import product


def align(left,right,source,arrival,now,epoch,max_span,limit):
    if right[0]<=left[0] or source>arrival or max_span<0 or limit<0:
        raise ValueError('invalid contract')
    if arrival>now:
        return 'not-seen',None,None
    a,x,ea=left
    b,y,eb=right
    if ea!=epoch or eb!=epoch:
        return 'incomparable',None,None
    if source<a or source>b:
        return 'out-of-span',None,None
    if source==a or source==b:
        return 'endpoint',x if source==a else y,F(0)
    if b>now:
        return 'not-ready',None,None
    if b-a>max_span:
        return 'span-too-wide',None,None
    f=F(source-a,b-a)
    return 'interpolated',(1-f)*x+f*y,F(limit,2)*(source-a)*(b-source)


def check(actual,want):
    if actual!=want:
        raise AssertionError((actual,want))


if __name__=='__main__':
    a,b=(0,0,'A'),(4,8,'A')
    check(align(a,b,1,3,2,'A',5,2),('not-seen',None,None))
    check(align(a,b,1,3,3,'A',5,2),('not-ready',None,None))
    check(align(a,b,1,3,4,'A',5,2),('interpolated',2,3))
    check(align(a,b,2,3,4,'A',5,2),('interpolated',4,4))
    check(align(a,b,0,3,3,'A',0,2),('endpoint',0,0))
    check(align(a,b,4,4,4,'A',0,2),('endpoint',8,0))
    check(align(a,b,1,5,5,'A',3,2),('span-too-wide',None,None))
    check(align(a,b,5,5,5,'A',5,2),('out-of-span',None,None))
    check(align(a,(4,8,'B'),1,5,5,'A',5,2),('incomparable',None,None))
    for args in ((a,a,0,0,0,'A',3,1),(a,b,2,1,4,'A',3,1),
                 (a,b,1,2,4,'A',-1,1)):
        try:
            align(*args)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid contract accepted')
    check(align((10,0,'A'),(14,8,'A'),11,13,14,'A',5,2),
          align(a,b,1,3,4,'A',5,2))
    check(align((0,0,'A'),(8,8,'A'),2,6,8,'A',10,F(1,2)),
          align(a,b,1,3,4,'A',5,2))
    check(align(a,b,1,3,4,'A',4,0),('interpolated',2,0))
    check(align(a,b,F(1,4),2,4,'A',4,2),
          ('interpolated',F(1,2),F(15,16)))
    n=0
    for origin,h,d,acc,offset in product(range(-2,3),range(1,9),range(-3,4),
                                         range(-3,4),range(-2,3)):
        def truth(k):
            return offset+d*k+F(acc,2)*k*k
        left=(origin,truth(0),'A')
        right=(origin+h,truth(h),'A')
        for k in range(1,h):
            _,line,radius=align(left,right,origin+k,origin+h,origin+h,'A',h,abs(acc))
            # Direct trajectory evaluation, not a repetition of endpoint weights.
            check(abs(line-truth(k)),radius)
            n+=1
    print('fixed: sample 1 -> 2 +/- 3; midpoint -> 4 +/- 4; receive and bracket checked separately')
    print('independent quadratic witnesses:',n)
