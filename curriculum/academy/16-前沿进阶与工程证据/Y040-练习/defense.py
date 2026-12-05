from fractions import Fraction as Q
from itertools import product

# One fictional query per row, never device input or output.
# Row = (source_isolated, on_time, proposed, result_matches_or_unknown).
P=(True,True,True,True)
F=(True,True,True,False)
U=(True,True,True,None)
L=(False,True,True,True)
T=(True,False,True,True)
N=(True,True,False,None)

def summarize(rows):
    proposed=tuple(y for g,t,p,y in rows if g and t and p)
    verified=tuple(x for x in proposed if x is not None)
    total=len(rows)
    wins=verified.count(True)
    pending=len(proposed)-len(verified)
    return ((Q(len(proposed),total),
             Q(wins,len(verified)) if verified else None,
             (Q(wins,total),Q(wins+pending,total)),
             sum(not x[0] for x in rows),sum(not x[1] for x in rows))
            if total else None)

def independent(rows):
    count=len(rows)
    if not count:
        return None
    def bits(test):
        return sum(1<<i for i,row in enumerate(rows) if test(row))
    groups=bits(lambda x:x[0]); timing=bits(lambda x:x[1]); speaking=bits(lambda x:x[2])
    known=bits(lambda x:x[3] is not None); good=bits(lambda x:x[3] is True)
    accepted=groups&timing&speaking
    hit=(accepted&good).bit_count()
    certified=(accepted&known).bit_count()
    offers=accepted.bit_count()
    return (Q(offers,count),Q(hit,certified) if certified else None,
            (Q(hit,count),Q(hit+offers-certified,count)),
            count-groups.bit_count(),count-timing.bit_count())

def check(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    a=(P,P,P,F,U)
    b=(P,P,P,N,N)
    check(summarize(a),(1,Q(3,4),(Q(3,5),Q(4,5)),0,0))
    check(summarize(b),(Q(3,5),1,(Q(3,5),Q(3,5)),0,0))
    check(summarize((L,T,P)),(Q(1,3),1,(Q(1,3),Q(1,3)),1,1))
    check(summarize((U,N)),(Q(1,2),None,(0,Q(1,2)),0,0))
    check(summarize(()),None)
    check(summarize((N,L,T)),(0,None,(0,0),1,1))
    n=0
    for rows in product((P,F,U,L,T,N),repeat=5):
        check(summarize(rows),independent(rows))
        n+=1
    check(n,7776)
    print("6 anchors; 7776 panels: row filter == independent bitmap intersections")
    print("offer coverage 1 vs 3/5; verified accuracy 3/4 vs 1; both certify 3/5 successes")
    print("source overlap and late proposals never count as admissible; paper claims only")

if __name__=="__main__":
    main()
