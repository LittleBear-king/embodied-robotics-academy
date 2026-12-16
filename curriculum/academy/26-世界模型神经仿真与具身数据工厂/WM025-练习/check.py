"""WM025 synthetic resource tokens only, no currency or external inputs."""
from fractions import Fraction as Q
from itertools import product

def report(events, fixed):
    # event = (attempt_cost, candidate_key, passed); duplicate review rows do not create attempts.
    spending = fixed + sum(x[0] for x in events)
    qualified = {key for _, key, ok in events if ok}
    return spending,len(events),len(qualified),Q(spending,len(qualified)) if qualified else None

def ledger(events, fixed):
    buckets={}
    tokens=[fixed]
    for cost,key,passed in events:
        tokens.append(cost)
        if key not in buckets:
            buckets[key]=False
        buckets[key]|=passed
    total=sum(tokens)
    denom=sum(buckets.values())
    return total,len(tokens)-1,denom,Q(total,denom) if denom else None

def require(x):
    if not x:
        raise RuntimeError("WM025 invariant failed")

def main():
    choices=list(product((1,3),("a","b"),(False,True)))
    compared=0
    for n in range(5):
        for e in product(choices,repeat=n):
            for f in (0,5):
                require(report(e,f)==ledger(e,f))
                compared+=1
    r=((2,"a",True),(3,"b",False),(4,"b",True),(1,"a",True))
    value=report(r,8)
    require(value==(18,4,2,Q(9)))
    uploads=["a","b","a","a","a","b"]
    require(Q(value[0],len(uploads))==3 and value[3]==9)
    require(report(((4,"z",False),),8)[3] is None)
    by_activity=(Q(8,3),Q(16,3))
    equal=(Q(4),Q(4))
    require(sum(by_activity)==sum(equal)==8 and by_activity!=equal)
    print("exact cost report cross-checks:",compared)
    print("fixed-inclusive cost / attempts / outputs / rate:",*value)
    print("shared fixed allocation activity vs equal:",by_activity,equal)
    print("false upload denominator:",Q(value[0],len(uploads)))

if __name__ == "__main__":
    main()
