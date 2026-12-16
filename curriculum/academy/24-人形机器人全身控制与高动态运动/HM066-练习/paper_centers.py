"""Exact comparisons for static, weighted classroom paper marks."""
from fractions import Fraction as Q
from itertools import product


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def triples(rows):
    if not rows or any(w <= 0 for x, w in rows):
        raise ValueError("paper group must have positive weights")
    return sum(w for x,w in rows), sum(x*w for x,w in rows), sum(x*x*w for x,w in rows)


def mean_var(book):
    w,a,b = book
    mean = Q(a,w)
    return mean, Q(b,w)-mean*mean


def direct(rows):
    points = tuple(x for x,w in rows for _ in range(w))
    if not points:
        raise ValueError("empty paper book")
    n = len(points)
    center = Q(sum(points),n)
    return center, sum((x-center)**2 for x in points)/n


def analyze(groups):
    written = [triples(rows) for rows in groups.values()]
    totals = tuple(map(sum, zip(*written)))
    full = mean_var(totals)
    group_stats = {key: (Q(b[0],totals[0]),*mean_var(b))
                   for key,b in zip(groups,written)}
    within = sum(p*v for p,m,v in group_stats.values())
    between = sum(p*(m-full[0])**2 for p,m,v in group_stats.values())
    return full, within, between, group_stats


def split_change(old, new):
    if old.keys() != new.keys():
        raise ValueError("paper chapter keys must coincide")
    before, _, _, a = analyze(old)
    after, _, _, b = analyze(new)
    first_center = sum(a[g][0]*(b[g][1]-a[g][1]) for g in a)
    next_share = sum((b[g][0]-a[g][0])*b[g][1] for g in a)
    first_share = sum((b[g][0]-a[g][0])*a[g][1] for g in a)
    next_center = sum(b[g][0]*(b[g][1]-a[g][1]) for g in a)
    direct_change = after[0]-before[0]
    require(first_center+next_share == first_share+next_center == direct_change,
            "both read paths")
    return direct_change, (first_center+next_center)/2, (first_share+next_share)/2


def all_rows(groups):
    return tuple(row for group in groups.values() for row in group)


def main():
    old = {"L":((0,3),(2,3)), "R":((4,3),(8,3))}
    new = {"L":old["L"], "R":((4,6),(8,6))}
    both = {"L":old["L"], "R":((6,6),(10,6))}
    same_summary = {"L":((-1,3),(3,3)), "R":((5,3),(7,3))}
    require(analyze(old)[:3] == ((Q(7,2),Q(35,4)),Q(5,2),Q(25,4)), "old paper")
    require(analyze(new)[:3] == ((Q(13,3),Q(77,9)),3,Q(50,9)), "new paper")
    require(split_change(old,new) == (Q(5,6),0,Q(5,6)), "composition only")
    require(split_change(old,both) == (Q(13,6),Q(7,6),1), "both differences")
    require(analyze(same_summary)[0] == analyze(old)[0] and
            analyze(same_summary)[3] != analyze(old)[3], "summary not invertible")
    for invalid in ({"R":new["R"]}, {"L":(), "R":new["R"]}):
        try:
            split_change(old,invalid)
        except ValueError:
            continue
        raise RuntimeError("accepted unsupported chapter change")

    combos = tuple(product(range(-1,2),(1,2)))
    cases = 0
    for a,b,c,d in product(combos,repeat=4):
        groups = {"L":(a,b),"R":(c,d)}
        (m,v), within, between, info = analyze(groups)
        require((m,v) == direct(all_rows(groups)), "row-level direct")
        require(v == within+between, "variance identity")
        require(all(info[k][1:] == direct(g) for k,g in groups.items()), "local rows")
        shifted = {k:tuple((x+3,w) for x,w in g) for k,g in groups.items()}
        copied = {k:tuple((x,2*w) for x,w in g) for k,g in groups.items()}
        require(analyze(shifted)[0] == (m+3,v), "common origin")
        require(analyze(copied) == analyze(groups), "common weights")
        cases += 1
    print("PAPER old_center=7/2 new_center=13/3 delta=5/6 old_variance=35/4 new_variance=77/9")
    print("PAPER mixed_delta=13/6 symmetric_within=7/6 symmetric_composition=1")
    print(f"PASS paper_books={cases} independent_routes=2")


if __name__ == "__main__":
    main()
