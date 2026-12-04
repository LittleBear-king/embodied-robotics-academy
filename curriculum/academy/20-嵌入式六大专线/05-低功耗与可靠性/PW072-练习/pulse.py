"""Paper-only thermal recurrence. No measurements or devices."""
from fractions import Fraction as Q
from itertools import product

def evolve(a, x, targets):
    out = [Q(x)]
    for u in targets:
        out.append(a*out[-1]+(1-a)*u)
    return tuple(out)

def expanded(a, x, targets):
    return tuple(a**k*x+sum((1-a)*a**(k-1-j)*targets[j] for j in range(k))
                 for k in range(len(targets)+1))

def cycle_start(a, targets):
    zero_return=evolve(a,0,targets)[-1]
    return zero_return/(1-a**len(targets))

def cycle_reference(a, targets):
    end0=expanded(a,0,targets)[-1]
    end1=expanded(a,1,targets)[-1]
    return -end0/(end1-end0-1)

def need(flag, case):
    if not flag:
        raise RuntimeError(case)

def main():
    h=Q(1,2)
    tests=(
        (h,3,(),(3,)),
        (h,0,(4,),(0,2)),
        (h,0,(4,4,4),(0,2,3,Q(7,2))),
        (h,4,(0,0),(4,2,1)),
        (h,0,(4,0,0,0),(0,2,1,Q(1,2),Q(1,4))),
        (h,0,(1,1,1,1),(0,Q(1,2),Q(3,4),Q(7,8),Q(15,16))),
        (Q(3,4),4,(4,0),(4,4,3)),
    )
    for a,x,targets,answer in tests:
        need(evolve(a,x,targets)==expanded(a,x,targets)==answer,("anchor",targets))
    n=0
    periodic=0
    for a in (Q(1,4),h,Q(3,4)):
        for size in range(6):
            for targets in product(range(4),repeat=size):
                for x in range(3):
                    answer=evolve(a,x,targets)
                    need(answer==expanded(a,x,targets),("grid",a,x,targets))
                    for cut in range(size+1):
                        need(evolve(a,answer[cut],targets[cut:])==answer[cut:],("split",cut))
                    need(min((x,)+targets)<=min(answer)<=max(answer)<=max((x,)+targets),
                         ("convexity",a,x,targets))
                    n+=1
                if targets:
                    start=cycle_start(a,targets)
                    need(start==cycle_reference(a,targets),("cycle",targets))
                    need(evolve(a,start,targets)[-1]==start,("fixed",a,targets))
                    periodic+=1
    witness=cycle_start(h,(4,0))
    need(witness==Q(4,3) and max(evolve(h,witness,(4,0)))==Q(8,3),"hand cycle")
    print(f"anchors={len(tests)+1} traces={n} cycles={periodic} hardware=not-run")
    print("same target sum=4; peaks 2 vs 15/16; repeated (4,0) peak=8/3")
if __name__ == "__main__":
    main()
