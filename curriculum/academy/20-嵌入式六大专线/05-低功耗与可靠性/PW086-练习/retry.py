"""Toy eligibility only. Never requests any real operation."""
from itertools import combinations, product

def greedy(flags,limit,distance,valid):
    if not valid:
        return ()
    picks=[]
    for t,flag in enumerate(flags):
        if flag=='Y' and len(picks)<limit and (not picks or t-picks[-1]>=distance):
            picks.append(t)
    return tuple(picks)

def oracle(flags,limit,distance,valid):
    if not valid:
        return ()
    eligible=tuple(t for t,s in enumerate(flags) if s=='Y')
    all_picks=(p for k in range(min(limit,len(eligible))+1)
               for p in combinations(eligible,k)
               if all(b-a>=distance for a,b in zip(p,p[1:])))
    return max(all_picks,key=lambda p:tuple(t in p for t in range(len(flags))))

def main():
    cases=[
        ('YYYYY',2,2,True,(0,2)),
        ('YYYYY',2,1,True,(0,1)),
        ('YYYYY',5,2,True,(0,2,4)),
        ('YYYYY',0,2,True,()),
        ('Y?NYY',3,2,True,(0,3)),
        ('Y?NYY',3,2,False,()),
        ('?NY',1,1,True,(2,)),
        ('',1,1,True,()),
    ]
    for flags,c,d,v,want in cases:
        if greedy(flags,c,d,v)!=want or oracle(flags,c,d,v)!=want:
            raise RuntimeError((flags,c,d,v))
    checks=0
    for n in range(7):
        for flags in product('YN?',repeat=n):
            for c,d,v in product(range(4),range(1,4),(False,True)):
                if greedy(flags,c,d,v)!=oracle(flags,c,d,v):
                    raise RuntimeError((flags,c,d,v))
                checks+=1
    print(f'anchors=8 checks={checks} no_io=true')
if __name__=='__main__':
    main()
