from fractions import Fraction as F
from itertools import product


def position(samples, left, right):
    if right <= left:
        raise ValueError('invalid endpoints')
    if left not in samples or right not in samples:
        return None
    return F(samples[right]-samples[left],right-left)


def period(events, q, max_age):
    if max_age < 0 or any(
        b <= a or j <= i for (i,a),(j,b) in zip(events,events[1:])
    ):
        raise ValueError('invalid event history')
    past=[(i,t) for i,t in events if t <= q]
    if len(past)<2:
        return 'not-ready',None,None
    (i,a),(j,b)=past[-2:]
    age=q-b
    if j-i!=1:
        return 'gap',None,age
    if age>max_age:
        return 'stale',None,age
    return 'available',F(1,b-a),age


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


if __name__ == '__main__':
    points={t:t//8+(-1)**t for t in range(17)}
    check([position(points,t,t+1) for t in range(8)],[-2,2,-2,2,-2,2,-2,3])
    check(position(points,0,8),F(1,8))
    check(position(points,0,16),F(1,8))
    check(position(points,0,17),None)
    events=[(0,0),(1,8),(2,16)]
    for q,result in (
        (7,('not-ready',None,None)), (8,('available',F(1,8),0)),
        (11,('available',F(1,8),3)), (12,('stale',None,4)),
        (16,('available',F(1,8),0))):
        check(period(events,q,3),result)
    check(period([(0,0),(2,16)],16,3),('gap',None,0))
    check(period([(0,0),(1,9),(2,16)],9,3),('available',F(1,9),0))
    check(period([(0,0),(1,9),(2,16)],16,3),('available',F(1,7),0))
    for records in ([(0,0),(1,0)],[(0,0),(0,1)],[(0,4),(1,3)]):
        try:
            period(records,10,3)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid event history accepted')
    event_count=0
    for start,d1,d2,max_age in product(range(-2,3),range(1,6),range(1,6),range(6)):
        middle=start+d1
        end=middle+d2
        entries=[(0,start),(1,middle),(2,end)]
        for q in range(start-1,end+max_age+2):
            if q < middle:
                expected=('not-ready',None,None)
            else:
                age=q-(middle if q < end else end)
                expected=(('stale',None,age) if age>max_age else
                          ('available',F(1,d1 if q < end else d2),age))
            check(period(entries,q,max_age),expected)
            event_count+=1
    count=0
    # Endpoint difference equals the sum of all signed adjacent increments.
    for values in product(range(-2,3),repeat=5):
        samples=dict(enumerate(values))
        for i in range(4):
            for j in range(i+1,5):
                steps=[samples[t+1]-samples[t] for t in range(i,j)]
                check(position(samples,i,j),F(sum(steps),len(steps)))
                count+=1
    print('fixed: short -2,+2 alternation, long 1/8, period 1/8 with age, jitter 1/9 then 1/7')
    print('independent finite telescoping checks:',count)
    print('independent piecewise event checks:',event_count)
