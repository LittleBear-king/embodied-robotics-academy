from fractions import Fraction


def merge(intervals):
    out = []
    for a,b in sorted(intervals):
        if a >= b:
            raise ValueError("nonpositive interval")
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(b,out[-1][1]))
        else:
            out.append((a,b))
    return out


def length(intervals):
    return sum(b-a for a,b in merge(intervals))


def clip(eligible, events):
    return merge([(max(a,c), min(b,d)) for a,b in merge(eligible)
                  for c,d in merge(events) if max(a,c)<min(b,d)])


def ticks(intervals):
    return {t for a,b in intervals for t in range(a,b)}


def rate(cost, denominator):
    if denominator <= 0:
        return None
    return Fraction(cost, denominator)


def expect(label, got, expected):
    if got != expected:
        raise AssertionError(f"{label}: {got} != {expected}")
    print(f"{label}: {got}")


def run():
    ea, eb = [(0,8),(10,20)], [(0,20)]
    da, db = [(2,6),(5,11),(17,23)], [(4,6)]
    expect("A eligible, B eligible", (length(ea),length(eb)), (18,20))
    expect("A normalized clipped downtime", clip(ea,da), [(2,8),(10,11),(17,20)])
    down = [length(clip(e,d)) for e,d in [(ea,da),(eb,db)]]
    expect("both down lengths", down, [10,2])
    expect("independent integer tick oracle",
           [len(ticks(e)&ticks(d)) for e,d in [(ea,da),(eb,db)]], down)
    expect("commutation and duplicate replay", clip(ea,da[::-1]+da), clip(da,ea))
    expect("A active-one-worker hours",
           length(clip(ea,[(2,3),(4,5),(5,7),(18,19)])), 5)
    expect("A, B availability length", (length(ea)-down[0],length(eb)-down[1]), (8,18))
    expect("exposure and available pooled cost rates",
           (rate(56,38),rate(56,26)),(Fraction(28,19),Fraction(28,13)))
    expect("unit equal weight versus pooled exposure",
           ((rate(36,18)+rate(20,20))/2,rate(56,38)),
           (Fraction(3,2),Fraction(28,19)))
    ec = [(0,20)]
    low_down = length(clip(ec,[(11,14)]))
    high_down = length(clip(ec,[(11,21)]))
    expect("right-censor available bounds",
           (length(ec)-high_down,length(ec)-low_down),(11,17))
    expect("right-censor fixed-scope numerator rate bounds",
           (rate(9,length(ec)-low_down),rate(9,length(ec)-high_down)),
           (Fraction(9,17),Fraction(9,11)))
    expect("zero exposure is not zero rate", rate(0,0), None)


if __name__ == "__main__":
    run()
