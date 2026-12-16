from collections import Counter, defaultdict
from itertools import combinations_with_replacement, product


def check(name, got, wanted):
    if got != wanted:
        raise ValueError(f"{name}: {got!r} != {wanted!r}")


def literal(lo, hi, blue, yellow):
    for a, b in blue+yellow:
        if a > b:
            raise ValueError("reversed paper interval")
    count = tuple((sum(a <= k < b for a,b in blue), sum(a <= k < b for a,b in yellow))
                  for k in range(lo, hi))
    return tuple((u > 0)+2*(v > 0) for u,v in count), count


def scan(lo, hi, blue, yellow):
    marks = defaultdict(lambda: [0, 0])
    marks[lo]
    marks[hi]
    for i, rows in enumerate((blue, yellow)):
        for a,b in rows:
            if b < a:
                raise ValueError("reversed paper interval")
            l,r = max(lo,a), min(hi,b)
            if l < r:
                marks[l][i] += 1
                marks[r][i] -= 1
    u = v = 0
    states = []
    coords = sorted(marks)
    for x, nx in zip(coords, coords[1:]):
        m,n = marks[x]
        u += m
        v += n
        states.extend(((1 if u else 0)+(2 if v else 0),)*(nx-x))
    return tuple(states)


def maximal(seq, lo):
    result = []
    for offset, state in enumerate(seq):
        k = lo+offset
        if result and result[-1][2] == state:
            a, _, _ = result[-1]
            result[-1] = (a,k+1,state)
        else:
            result.append((k,k+1,state))
    return tuple(result)


def failures(runs):
    singles = tuple(i for i, (_,_,state) in enumerate(runs) if state in (1,2))
    result = []
    for i,j in zip(singles, singles[1:]):
        if runs[i][2] != runs[j][2]:
            mid = tuple(s for _,_,s in runs[i+1:j])
            if 0 in mid or 3 not in mid:
                result.append((runs[i][1], runs[j][0]))
    return tuple(result)


def main():
    blue, yellow = ((0,4),(6,9)), ((3,7),(9,11))
    main_seq, _ = literal(0,11,blue,yellow)
    check("literal named sequence", main_seq, (1,1,1,3,2,2,3,1,1,2,2))
    check("independent scanned main sequence", scan(0,11,blue,yellow), main_seq)
    check("main status counts", Counter(main_seq), {1:5,2:4,3:2})
    check("sole failed conversion", failures(maximal(main_seq,0)), ((9,9),))
    check("confirmed double-color grids", tuple(i for i,k in enumerate(main_seq) if k==3), (3,6))
    perturbed, layers = literal(0,11,blue+((2,4),),yellow)
    check("extra same-color strip does not change states", perturbed, main_seq)
    check("extra strip raises layers", layers[3], (2,1))
    check("same-coordinate normal behavior", scan(0,5,((0,3),(3,5)),((3,4),)), (1,1,1,3,1))
    check("touch has neither blank nor double", scan(0,5,((0,3),),((3,5),)), (1,1,1,2,2))
    check("gap case", scan(0,5,((0,3),),((4,5),)), (1,1,1,0,2))
    check("true one-grid overlap", scan(0,5,((0,3),),((2,5),)), (1,1,3,2,2))
    check("windows are distinct", (main_seq[3:7].count(3), main_seq[7:11].count(3)), (2,0))
    for bad_solver in (literal, scan):
        try:
            bad_solver(0,5,((3,2),),())
        except ValueError as e:
            check("exact rejection", str(e), "reversed paper interval")
        else:
            raise ValueError("reversed paper interval was not rejected")
    options = tuple(combinations_with_replacement(range(-1,6), 2))
    for b,y in product(options, repeat=2):
        check("independent singleton grid", scan(0,5,(b,),(y,)), literal(0,5,(b,),(y,))[0])
    subset = ((-1,1),(0,0),(0,3),(2,5),(3,5),(5,5))
    for b1,b2,y in product(subset, repeat=3):
        check("independent repeated-layer grid", scan(0,5,(b1,b2),(y,)),
              literal(0,5,(b1,b2),(y,))[0])
    print("HM041 offline paper bookmark interval PASS")
    print(f"single-strip pairs={len(options)**2}; multi-strip cases={len(subset)**3}")
    print("main double grids=3,6; sole direct color boundary=9; exact rejects PASS")


if __name__ == "__main__":
    main()
