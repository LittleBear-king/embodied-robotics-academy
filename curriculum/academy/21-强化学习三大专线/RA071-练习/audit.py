"""Exact paper budget ledger. No jobs, clocks, or services are queried."""
from dataclasses import dataclass
from fractions import Fraction as F

@dataclass(frozen=True)
class Checkpoint:
    ident:str
    cost:tuple[int,int,int]   # interactions, accelerator slots, review slots
    validation:int
    heldout:int|None
A=(Checkpoint('A1',(2,5,1),4,5),Checkpoint('A2',(4,7,2),7,6),
   Checkpoint('A3',(6,9,2),8,4),Checkpoint('A4',(8,10,3),10,None))
B=(Checkpoint('B1',(3,2,1),3,3),Checkpoint('B2',(5,4,1),6,8),
   Checkpoint('B3',(7,6,2),9,9))

def costvector(v):
    if len(v)!=3 or any(type(x) is not int or x<0 for x in v):raise ValueError('invalid cost vector')
    return tuple(v)

def validate(rows):
    previous=(0,0,0);ids=set()
    if not rows:raise ValueError('no receipt')
    for r in rows:
        c=costvector(r.cost)
        if r.ident in ids or not r.ident or c==previous or any(x<y for x,y in zip(c,previous)):
            raise ValueError('invalid identity or noncumulative receipt')
        if type(r.validation) is not int or r.heldout is not None and type(r.heldout) is not int:
            raise ValueError('invalid metric')
        ids.add(r.ident);previous=c

def allowed(checkpoint,cap):
    return all(x<=y for x,y in zip(checkpoint.cost,cap))

def choose(rows,cap):
    validate(rows);cap=costvector(cap)
    eligible=[r for r in rows if allowed(r,cap)]
    if not eligible:return 'no-eligible',None,None
    pick=max(eligible,key=lambda r:r.validation)  # earliest in order on ties
    return ('selected-not-evaluated' if pick.heldout is None else 'measured'),pick.ident,pick.heldout

def first_validation_hit(rows,cap,threshold):
    validate(rows);cap=costvector(cap)
    eligible=[r for r in rows if allowed(r,cap)]
    for r in eligible:
        if r.validation>=threshold:return 'hit',r.ident,r.cost
    return 'not-observed-at-budget',eligible[-1].ident if eligible else None,None

def occupancy(intervals):
    """Return sum of worker slot lengths and wall span of the given complete intervals."""
    if not intervals or any(type(s) is not int or type(e) is not int or s<0 or e<s for s,e in intervals):
        raise ValueError('invalid intervals')
    return sum(e-s for s,e in intervals),max(e for _,e in intervals)-min(s for s,_ in intervals)

def main():
    caps=((4,9,2),(7,6,2),(7,4,2),(6,9,2),(8,10,3),(7,9,1))
    for cap in caps:print(cap,choose(A,cap),choose(B,cap))
    for label,m in [('A',A),('B',B)]:
        print('first validation >= 7',label,first_validation_hit(m,(7,9,2),7))
        print('first validation >= 10',label,first_validation_hit(m,(7,9,2),10))
    print('resource slots / wall span',occupancy([(0,4),(1,5)]),occupancy([(0,4),(4,8)]))
if __name__=='__main__':main()
