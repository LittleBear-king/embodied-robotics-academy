from fractions import Fraction as F
from itertools import product


def publish(now, last, velocity, horizon, timeout, max_error, spread):
    if not 0<=horizon<=timeout or max_error<0 or spread<0:
        raise ValueError('invalid policy')
    if last is None:
        return 'not-ready',None,None
    origin,position=last
    age=now-origin
    if age<0:
        raise ValueError('future anchor')
    if age==0:
        return 'observed',position,F(0)
    if age>timeout:
        return 'timeout',None,None
    e=F(spread)*age*age/2
    if velocity is None or age>horizon or e>max_error:
        return 'refused',None,None
    return 'predicted',position+velocity*age,e


def replay(events,q,epoch,derive):
    if any(a[0]>b[0] for a,b in zip(events,events[1:])):
        raise ValueError('event log not in arrival order')
    t=None
    for arrival,source,key,index,value in events:
        if arrival>q:
            continue
        if key!=epoch or source>arrival:
            continue
        if t is not None and (index<=t[0] or source<=t[1]):
            continue
        t=(index,source,value)
    return derive(q,None if t is None else t[1:])


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


if __name__=='__main__':
    def derive(q,last):
        return publish(q,last,F(2),3,5,F(1),F(1,2))
    for age,want in (
        (0,('observed',10,0)),(1,('predicted',12,F(1,4))),
        (2,('predicted',14,1)),(3,('refused',None,None)),
        (5,('refused',None,None)),(6,('timeout',None,None))):
        check(derive(age,(0,10)),want)
    check(derive(6,None),('not-ready',None,None))
    check(publish(2,(0,10),None,3,5,1,F(1,2)),('refused',None,None))
    events=[(0,0,'b',0,10),(2,2,'a',5,99),(3,2,'b',1,14),
            (4,2,'b',1,15),(5,6,'b',3,99),(6,6,'b',4,22)]
    check(replay(events,2,'b',derive),('predicted',14,1))
    check(replay(events,3,'b',derive),('predicted',16,F(1,4)))
    check(replay(events,4,'b',derive),('predicted',18,1))
    check(replay(events,5,'b',derive),('refused',None,None))
    check(replay(events,6,'b',derive),('observed',22,0))
    check(replay([(0,0,'b',0,10),(2,2,'b',2,14),(3,1,'b',1,12)],
                 3,'b',derive),('predicted',16,F(1,4)))
    for action in (
        lambda: publish(0,(1,0),1,2,3,1,1),
        lambda: publish(1,(0,0),1,4,3,1,1),
        lambda: publish(1,(0,0),1,2,3,1,-1),
        lambda: replay(list(reversed(events)),6,'b',derive),
    ):
        try:
            action()
        except ValueError:
            pass
        else:
            raise AssertionError('invalid fixture accepted')
    count=0
    for h,lag,b,s,v,x in product(range(7),range(6),range(7),range(5),
                                 (None,F(-1),F(2)),range(-1,2)):
        deadline=h+lag
        legal={k for k in range(1,h+1) if F(s*k*k,2)<=b and v is not None}
        for q in range(1,deadline+3):
            if q in legal:
                # Sum exact changes over each unit interval under the
                # positive acceleration boundary; not a square-law call.
                radius=sum(F(s*(2*k+1),2) for k in range(q))
                ans=('predicted',x+q*v,radius)
            elif q<=deadline:
                ans=('refused',None,None)
            else:
                ans=('timeout',None,None)
            check(publish(q,(0,x),v,h,deadline,F(b),F(s)),ans)
            count+=1
    print('fixed gates and late/duplicate/wrong epoch scenarios passed')
    print('independent finite policy cases:',count)
