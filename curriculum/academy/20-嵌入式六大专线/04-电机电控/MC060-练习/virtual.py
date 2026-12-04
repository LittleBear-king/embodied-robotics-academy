from fractions import Fraction as F
from itertools import product


def delta(period, a, b, cap):
    raw=b-a
    first=-cap+(raw+cap)%period
    return first if first<=cap<first+period else None


def read(rows,now,epoch,period=8,rate=2,timeout=3):
    if period<2 or min(rate,timeout)<0:
        raise ValueError('invalid policy')
    if any(a[0]>b[0] for a,b in zip(rows,rows[1:])):
        raise ValueError('arrival order')
    last=None
    velocity=None
    for receive,source,key,seq,phase,anchor in rows:
        if receive>now:
            break
        if key!=epoch or source>receive or not 0<=phase<period:
            continue
        if last and (seq<=last[0] or source<=last[1]):
            continue
        if anchor is not None:
            if anchor%period!=phase:
                continue
            last=(seq,source,phase,anchor)
            velocity=None
        elif last:
            elapsed=source-last[1]
            d=delta(period,last[2],phase,rate*elapsed)
            if d is None:
                continue
            velocity=F(d,elapsed)
            last=(seq,source,phase,last[3]+d)
    if last is None:
        return 'unready',None,None,None
    _,source,_,x=last
    age=now-source
    if age>timeout:
        return 'timeout',None,source,None
    if age:
        return 'historical',x,source,velocity
    return 'current',x,source,velocity


def verify(actual,wanted):
    if actual!=wanted:
        raise AssertionError((actual,wanted))


if __name__=='__main__':
    normal=[(0,0,'A',0,7,7),(1,1,'A',1,1,None),(2,2,'A',2,2,None)]
    reversal=normal+[(3,3,'A',3,1,None),(4,4,'A',4,7,None)]
    for j,x,v in ((0,7,None),(1,9,2),(2,10,1),(3,9,-1),(4,7,-2)):
        verify(read(reversal,j,'A'),('current',x,j,v))
    lost=normal+[(4,3,'B',8,3,99),(5,4,'A',3,6,None),
                 (6,1,'A',1,6,14),(7,7,'A',4,3,19)]
    verify(read(lost,3,'A'),('historical',10,2,1))
    verify(read(lost,5,'A'),('historical',10,2,1))
    verify(read(lost,6,'A'),('timeout',None,2,None))
    verify(read(lost,7,'A'),('current',19,7,None))
    verify(read(normal,2,'B'),('unready',None,None,None))
    verify(read([(0,0,'A',0,3,4)],0,'A'),('unready',None,None,None))
    verify(read([(2,0,'A',0,7,7)],1,'A'),('unready',None,None,None))
    verify(read([(2,0,'A',0,7,7)],2,'A'),('historical',7,0,None))
    verify(read([(0,0,'A',0,7,7),(2,2,'A',2,0,None)],2,'A'),
           ('current',8,2,F(1,2)))
    verify(read([(0,0,'A',0,7,7),(2,2,'A',2,3,None)],2,'A'),
           ('historical',7,0,None))
    verify(read(normal+[(3,3,'A',3,2,18)],3,'A'),('current',18,3,None))
    verify(read([(0,0,'A',0,1,None),(1,1,'A',1,2,None)],1,'A'),
           ('unready',None,None,None))
    for params in ((normal,2,'A',0),(list(reversed(normal)),2,'A',8)):
        try:
            read(*params)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid replay accepted')
    alternative=lost[:-1]+[(7,7,'A',4,3,11)]
    verify([read(lost,q,'A') for q in range(7)],
           [read(alternative,q,'A') for q in range(7)])
    verify(read(alternative,7,'A'),('current',11,7,None))
    verify(read(normal+[(3,4,'A',3,3,11)],3,'A'),
           ('historical',10,2,1))
    n=0
    for r,a,b,w in product(range(2,11),range(12),range(12),range(13)):
        if max(a,b)>=r:
            continue
        possible=[d for d in range(-w,w+1) if (a+d)%r==b]
        verify(delta(r,a,b,w),possible[0] if len(possible)==1 else None)
        n+=1
    print('normal=7,9,10; reverse=9,7; loss=historical/timeout/reanchor')
    print('independent displacement sets:',n)
