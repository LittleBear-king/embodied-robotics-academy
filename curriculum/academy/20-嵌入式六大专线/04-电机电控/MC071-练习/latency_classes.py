"""Paper-only interval replay. No equipment, real clocks, I/O or device commands."""
from itertools import product

def decide(start, endpoint, deadline):
    if start is None or endpoint is None:
        return 'UNKNOWN'
    if any(type(x) is not int for x in (*start,*endpoint,deadline)):
        return 'INVALID'
    s0,s1 = start
    e0,e1 = endpoint
    if min(s1-s0,e1-e0,deadline) < 0 or e1<s0:
        return 'INVALID'
    low,high = max(0,e0-s1),e1-s0
    return ('WITHIN' if high<=deadline else 'LATE' if low>deadline else 'STRADDLE',
            low,high)

def paper(events, identity):
    if identity != 'paper-v1':
        return ('UNKNOWN','UNKNOWN')
    # Roles are exact: notification / register / attempted action are never substitutes.
    origin = events.get('origin')
    return (decide(origin,events.get('effect'),4),
            decide(origin,events.get('record'),18))

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

gold = {'origin':(10,11),'effect':(13,14),'record':(24,28),
        'flag':(12,12),'read':(23,23),'attempt':(13,13)}
for change,drop,identity,want in [
    ({},None,'paper-v1',(('WITHIN',2,4),('WITHIN',13,18))),
    ({'effect':(13,15)},None,'paper-v1',(('STRADDLE',2,5),('WITHIN',13,18))),
    ({'effect':(16,17)},None,'paper-v1',(('LATE',5,7),('WITHIN',13,18))),
    ({},'effect','paper-v1',('UNKNOWN',('WITHIN',13,18))),
    ({},'record','paper-v1',(('WITHIN',2,4),'UNKNOWN')),
    ({},'origin','paper-v1',('UNKNOWN','UNKNOWN')),
    ({},None,'paper-v2',('UNKNOWN','UNKNOWN')),
    ({'record':(30,30)},None,'paper-v1',(('WITHIN',2,4),('LATE',19,20))),
    ({'record':(28,29)},None,'paper-v1',(('WITHIN',2,4),('STRADDLE',17,19))),
    ({'effect':(5,6)},None,'paper-v1',('INVALID',('WITHIN',13,18))),
    ({'effect':(15,14)},None,'paper-v1',('INVALID',('WITHIN',13,18))),
    ({'effect':(9,11)},None,'paper-v1',(('WITHIN',0,1),('WITHIN',13,18))),
]:
    events = {**gold,**change}
    if drop:
        del events[drop]
    eq(paper(events,identity),want)

# Independent finite oracle enumerates each causally feasible pair, not delta bounds.
intervals = [(a,b) for a in range(8) for b in range(a,8)]
count = 0
for s,e,d in product(intervals,intervals,range(8)):
    delays = sorted(y-x for x in range(s[0],s[1]+1)
                    for y in range(e[0],e[1]+1) if y>=x)
    decisions = {dt<=d for dt in delays}
    expected = 'INVALID' if not delays else (
        {frozenset({True}):'WITHIN',frozenset({False}):'LATE',
         frozenset({False,True}):'STRADDLE'}[frozenset(decisions)],delays[0],delays[-1])
    eq(decide(s,e,d),expected)
    count += 1
print(f'MC071: 12 frozen cases, {count} independent interval contrasts passed')
