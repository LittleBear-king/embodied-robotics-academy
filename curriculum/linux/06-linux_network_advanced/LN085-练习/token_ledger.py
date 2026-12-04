from fractions import Fraction as F
from itertools import combinations_with_replacement, product

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def ceil(x):
    return -(-x.numerator // x.denominator)

def settle(jobs, cap, initial, rate, wait):
    now, tokens, lost = 0, F(initial), F(0)
    out = []
    for arrival, cost in jobs:
        at = max(arrival, now)
        # Time advances even for a refused request.
        raw = tokens + rate*(at-now)
        lost += max(F(0), raw-cap)
        tokens, now = min(F(cap),raw), at
        if cost > cap or (tokens < cost and not wait):
            out.append((None, now, tokens, lost))
            continue
        if tokens < cost:
            extra = ceil((cost-tokens)/rate)
            raw = tokens + rate*extra
            lost += max(F(0), raw-cap)
            tokens = min(F(cap), raw)
            now += extra
        tokens -= cost
        out.append((now, now, tokens, lost))
    return tuple(out)

def independent(jobs, cap, initial, rate, wait):
    denominator = rate.denominator
    max_count = cap*denominator
    count, overflow, tick = initial*denominator, 0, 0
    out = []
    for arrival,cost in jobs:
        payable = cost*denominator
        queueable = wait and cost <= cap
        while tick < arrival or (queueable and count < payable):
            tick += 1
            for _ in range(rate.numerator):
                if count < max_count:
                    count += 1
                else:
                    overflow += 1
        ok = count >= payable
        if ok:
            count -= payable
        out.append((tick if ok else None, tick, F(count,denominator), F(overflow,denominator)))
    return tuple(out)

def times(ledger):
    return tuple(s[0] for s in ledger)

def conservation(jobs, ledger, rate, initial):
    charged = 0
    for (_,cost),(issued,tick,remaining,overflow) in zip(jobs,ledger):
        charged += cost if issued is not None else 0
        need(initial + tick*rate == charged + remaining + overflow, (jobs,ledger,tick))

def main():
    jobs = ((0,1),(0,1),(1,1),(1,1))
    rate = F(1,2)
    full,empty,drop = (settle(jobs,2,initial,rate,wait) for initial,wait in ((2,True),(0,True),(2,False)))
    checks = (
        times(full) == (0,0,2,4),
        times(empty) == (2,4,6,8),
        times(drop) == (0,0,None,None) and drop[-1][2:] == (F(1,2),0),
        tuple(t-a for (a,_),t in zip(jobs,times(full))) == (0,0,1,3),
        tuple(t-a for (a,_),t in zip(jobs,times(empty))) == (2,4,5,7),
        times(settle(((0,3),(0,1)),2,2,rate,True)) == (None,0),
        times(settle(((5,1),)*3,2,2,rate,True)) == (5,5,7),
        settle(((5,1),),2,2,rate,True)[0][3] == F(5,2),
        settle(((1,1),(1,1)),1,0,F(2,3),True) ==
        ((2,2,F(0),F(1,3)),(4,4,F(0),F(2,3))),
        settle((),2,2,rate,True) == (),
    )
    need(all(checks), "fixed contrasts")
    for history, initial in ((full,2),(empty,0),(drop,2)):
        conservation(jobs,history,rate,initial)
    n = 0
    for cap,rate,wait,size in product(range(4),(F(1,2),F(2,3),F(1)),(False,True),range(3)):
        for initial, arrivals, costs in product(range(cap+1),combinations_with_replacement(range(4),size),
                                                product(range(1,5),repeat=size)):
            items = tuple(zip(arrivals,costs))
            got = settle(items,cap,initial,rate,wait)
            need(got == independent(items,cap,initial,rate,wait), (items,cap,initial,rate,wait))
            conservation(items,got,rate,initial)
            n += 1
    print("same rate 1/2 and cap 2, full vs empty: release 0,0,2,4 / 2,4,6,8; tail wait 3/7")
    print("instant refuse preserves half credit; oversized never waits; idle spill accounted")
    print(f"10 fixed checks; {n} independent scaled-tick and conservation comparisons; synthetic only")

if __name__ == "__main__":
    main()
