"""Conservative rebinning of static classroom paper strips."""
from fractions import Fraction as F
from itertools import product


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def edges_valid(edges):
    if len(edges) < 2 or any(b <= a for a,b in zip(edges, edges[1:])):
        raise ValueError("paper boundaries must increase strictly")


def check_inputs(source, masses, target):
    edges_valid(source)
    edges_valid(target)
    if len(source) != len(masses)+1 or any(m < 0 for m in masses):
        raise ValueError("invalid paper mass ledger")


def overlap_route(source, masses, target):
    check_inputs(source, masses, target)
    out = []
    for u,v in zip(target,target[1:]):
        value = F(0)
        for a,b,m in zip(source,source[1:],masses):
            overlap = max(0, min(b,v)-max(a,u))
            value += F(m) * F(overlap) / F(b-a)
        out.append(value)
    return tuple(out)


def prefix_route(source, masses, target):
    check_inputs(source, masses, target)

    def cumulative(t):
        prefix = F(0)
        for i,m in enumerate(masses):
            a,b = source[i:i+2]
            if t <= a:
                return prefix
            if t < b:
                return prefix + F(m)*F(t-a)/F(b-a)
            prefix += m
        return prefix

    totals = [cumulative(t) for t in target]
    return tuple(b-a for a,b in zip(totals,totals[1:]))


def main():
    original = (0,2,4,2,0,4)
    source = tuple(range(7))
    target = tuple(F(3*i,2) for i in range(5))
    fine_to_coarse = overlap_route(source, original, target)
    require(fine_to_coarse == (1,5,2,4), "paper values")
    require(prefix_route(source, original, target) == fine_to_coarse, "paper prefix")
    restored = prefix_route(target, fine_to_coarse, source)
    require(restored == (F(2,3),2,F(10,3),F(4,3),2,F(8,3)), "round trip")
    require(sum(restored) == sum(original) and restored != original, "not invertible")
    require(overlap_route(source, (1,0,5,2,0,4), target) == fine_to_coarse,
            "two source witnesses")
    require(overlap_route(source, original, (1,5)) == (8,), "crop")
    irregular = (0,1,F(5,2),3)
    masses = (4,3)
    expected = (2,F(7,2),F(3,2))
    require(overlap_route((0,2,3),masses,irregular) ==
            prefix_route((0,2,3),masses,irregular) == expected, "nonuniform width")
    require(overlap_route((-7,-5,-4),masses,tuple(q-7 for q in irregular)) ==
            expected, "common shift")
    require(prefix_route((0,4,6),masses,tuple(2*q for q in irregular)) ==
            expected, "common scale")
    for malformed in ((0,0,3),(0,3,2)):
        try:
            overlap_route((0,2,3),masses,malformed)
        except ValueError:
            continue
        raise RuntimeError("accepted bad target edge")
    checks = 0
    inner = tuple(F(i,2) for i in range(1,6))
    for bits in product((0,1), repeat=5):
        mesh = (0,) + tuple(t for t, chosen in zip(inner,bits) if chosen) + (3,)
        for values in product(range(4), repeat=3):
            out = overlap_route((0,1,2,3),values,mesh)
            require(out == prefix_route((0,1,2,3),values,mesh), ("prefix", values, mesh))
            require(sum(out) == sum(values), "conservation")
            require(all(min(values) <= m/(b-a) <= max(values)
                        for m,a,b in zip(out,mesh,mesh[1:])), "covered density bound")
            checks += 1
    print("PAPER coarse=1,5,2,4 total=12 roundtrip=2/3,2,10/3,4/3,2,8/3")
    print(f"PASS exact_rebin_checks={checks} independent_routes=2")


if __name__ == "__main__":
    main()
