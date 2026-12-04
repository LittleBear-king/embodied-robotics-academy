import argparse
from fractions import Fraction
from itertools import product

def check(ok, why):
    if not ok:
        raise RuntimeError(why)

def cost(base, candidate):
    if candidate.keys()!=base.keys():
        return None
    n=len(base)
    extra=Fraction(sum(candidate[k]-base[k] for k in base),n)
    return extra,max(candidate.values()),sum(v>77 for v in candidate.values())

def queue(arrivals, capacity, service):
    q=written=drop=peak_inner=peak_after=0
    for n in arrivals:
        accepted=min(n, capacity-q)
        q+=accepted
        drop+=n-accepted
        peak_inner=max(peak_inner,q)
        done=min(q,service)
        written+=done
        q-=done
        peak_after=max(peak_after,q)
    return written,drop,q,peak_inner,peak_after

def reference(arrivals, capacity, service):
    waiting=[]
    refused=[]
    written=[]
    inner=after=0
    for tick,batch in enumerate(arrivals):
        for item in range(batch):
            (waiting if len(waiting)<capacity else refused).append((tick,item))
        inner=max(inner,len(waiting))
        written+=waiting[:service]
        waiting=waiting[service:]
        after=max(after,len(waiting))
    return len(written),len(refused),len(waiting),inner,after

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    base=dict(zip("abcd",(60,65,70,75)))
    alpha=dict(zip("abcd",(61,66,71,76)))
    beta=dict(zip("abcd",(60,65,70,79)))
    short=dict(zip("abc",(59,64,69)))
    check(cost(base,alpha)==(1,76,0) and cost(base,beta)==(1,79,1),"business fixture")
    check(cost(base,short) is None,"incompatible comparison")
    check(sum(base.values())==270 and sum(alpha.values())==sum(beta.values())==274,"same workload sums")
    smooth,burst=(2,2,2,2),(8,0,0,0)
    check(queue(smooth,6,2)==(8,0,0,2,0),"smooth case")
    check(queue(burst,6,2)==(6,2,0,6,4),"burst case")
    grid=0
    for arrivals,capacity,service in product(product(range(4),repeat=3),range(5),range(3)):
        result=queue(arrivals,capacity,service)
        check(result==reference(arrivals,capacity,service),"reference mismatch")
        check(sum(result[:3])==sum(arrivals),"conservation failure")
        grid+=1
    check(grid==960,"coverage mismatch")
    print(f"contract=LO094-v1 mean_extra=1/1 deadline_max=76/79 late=0/1 mismatched=unknown "
          f"offered=8/8 written=8/6 dropped=0/2 residual=0/0 inner_peak=2/6 after_peak=0/4 grid={grid}")

if __name__=="__main__":
    main()

