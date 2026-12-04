from itertools import combinations_with_replacement, product

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def used(issued, at, width, mode):
    if mode == "fixed":
        return sum(old // width == at // width for old in issued)
    return sum(at - width < old <= at for old in issued)

def run(arrivals, width, cap, mode, wait):
    issued = []
    result = []
    for at in arrivals:
        due = max(at, issued[-1]) if issued else at
        if not wait and used(issued, due, width, mode) >= cap:
            result.append(None)
            continue
        while used(issued, due, width, mode) >= cap:
            due += 1
        issued.append(due)
        result.append(due)
    return tuple(result)

def valid(times, width, cap, mode):
    if not times:
        return True
    if mode == "fixed":
        return all(sum(lo <= t < lo + width for t in times) <= cap
                   for lo in range(0, max(times) + 1, width))
    return all(sum(lo <= t < lo + width for t in times) <= cap
               for lo in range(-width + 1, max(times) + 1))

def oracle(arrivals, width, cap, mode, wait):
    if wait:
        hi = max(arrivals, default=0) + len(arrivals) * width
        return next(test for test in combinations_with_replacement(range(hi+1), len(arrivals))
                    if all(x >= y for x,y in zip(test,arrivals)) and valid(test,width,cap,mode))
    # Exhaust subsets; compare masks in arrival order for accept-first policy.
    masks = [mask for mask in product((False,True),repeat=len(arrivals))
             if valid(tuple(t for t,f in zip(arrivals,mask) if f),width,cap,mode)]
    return tuple(t if keep else None for t,keep in zip(arrivals,max(masks)))

def main():
    a = (3,3,4,4)
    f = run(a,4,2,"fixed",True)
    s = run(a,4,2,"slide",True)
    r = run(a,4,2,"slide",False)
    checks = (
        f == (3,3,4,4),
        s == (3,3,7,7),
        r == (3,3,None,None),
        valid(f,4,2,"fixed") and not valid(f,4,2,"slide"),
        valid(s,4,2,"slide") and valid(s,4,2,"fixed"),
        tuple(x-y for x,y in zip(s,a)) == (0,0,3,3),
        len([x for x in s if x <= 6]) == 2 and len([x for x in f if x <= 6]) == 4,
        run((3,3,7,7),4,2,"slide",True) == (3,3,7,7),
        run((),4,2,"fixed",True) == (),
        oracle(a,4,2,"slide",True) == s and oracle(a,4,2,"slide",False) == r,
    )
    need(all(checks),"fixed contrasts")
    n = 0
    for size, width, cap, mode, wait in product(range(5),range(1,4),range(1,4),("fixed","slide"),(False,True)):
        for arrivals in combinations_with_replacement(range(4),size):
            actual = run(arrivals,width,cap,mode,wait)
            need(actual == oracle(arrivals,width,cap,mode,wait), (arrivals,width,cap,mode,wait))
            n += 1
    print("same offered 4, fixed releases 3,3,4,4; slide waits to 3,3,7,7; slide rejects 2")
    print("fixed accepts 4 inside one straddling window; slide tail wait 3; missing not zero")
    print(f"10 fixed checks; {n} independent schedule comparisons; synthetic only")

if __name__ == "__main__":
    main()
