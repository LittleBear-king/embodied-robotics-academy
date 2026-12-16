def rank(n, p, q):
    if n < 1 or not 0 < p < q:
        raise ValueError("out of domain")
    whole, rest = divmod((n+1)*p, q)
    return whole + bool(rest)


def threshold(xs, p, q):
    k = rank(len(xs), p, q)
    return None if k > len(xs) else sorted(xs)[k-1]


def covered(xs, p, q, fault=None):
    total = 0
    for i, test in enumerate(xs):
        cal = xs[:i] + xs[i+1:]
        t = threshold(cal, p, q)
        if fault == "clamp" and t is None:
            t = max(cal)
        if fault == "floor":
            t = sorted(cal)[(len(cal)+1)*p//q-1]
        total += t is None or (test < t if fault == "strict" else test <= t)
    return total


def check(ok):
    if not ok:
        raise RuntimeError("fixture failed")


cal = [1,2,4,7]
scores = [1,7,9]
for p, q, expected in [(3,5,[0]),(4,5,[0,1]),(9,10,[0,1,2])]:
    t = threshold(cal,p,q)
    got = [i for i,s in enumerate(scores) if t is None or s <= t]
    check(got == expected)
    print(f"target={p}/{q} k={rank(len(cal),p,q)} set={','.join(map(str,got))}")
distinct = [1,2,4,7,9]
tied = [1,2,4,7,7]
good = [covered(distinct,4,5),covered(tied,4,5),covered(distinct,9,10),
        covered(distinct,7,10)]
bad = [covered(distinct,9,10,"clamp"),covered(tied,4,5,"strict"),
       covered(distinct,7,10,"floor"),int(9 <= threshold([1,2,3,4],4,5))]
check(good == [4,5,5,4] and bad == [4,3,3,0])
print("good="+",".join(map(str,good)))
print("bad_clamp_strict_floor_shift="+",".join(map(str,bad)))
try:
    threshold([],4,5)
except ValueError:
    print("empty=rejected")
else:
    raise RuntimeError("empty accepted")
