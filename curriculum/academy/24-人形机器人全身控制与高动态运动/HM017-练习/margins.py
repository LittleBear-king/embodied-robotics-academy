from itertools import product


def require(ok, message):
    if not ok:
        raise ValueError(message)


def choices(rows, cols):
    require(len(rows) == len(cols) == 2, "two margins each")
    require(all(type(x) is int and x >= 0 for x in rows + cols), "nonnegative integers")
    a, b = rows
    c, d = cols
    require(a + b == c + d, "inconsistent totals")
    lo, hi = max(0, c-b), min(a, c)
    return [(t, a-t, c-t, b-c+t) for t in range(lo, hi+1)]


def margins(p):
    a, b, c, d = p
    return (a+b,c+d),(a+c,b+d)


def main():
    buckets = {}
    # Enumerate four cells instead of parameterizing by the first cell.
    for p in product(range(7), repeat=4):
        if sum(p) <= 6:
            buckets.setdefault(margins(p), []).append(p)
    count = 0
    for total in range(7):
        for r, c in product(range(total+1), repeat=2):
            rows, cols = (r,total-r),(c,total-c)
            require(choices(rows,cols) == buckets[rows,cols], "independent enumeration")
            count += 1
    main_set = choices((3,3),(4,2))
    require(main_set == [(1,2,3,0),(2,1,2,1),(3,0,1,2)], "main oracle")
    require(choices((0,6),(4,2)) == [(0,0,4,2)], "boundary oracle")
    require({x[0]+x[3] for x in main_set} == {1,3,5}, "diagonal parity")
    require([x for x in main_set if x[0]+x[3] == 3] == [(2,1,2,1)], "resolved by extra sum")
    require(not [x for x in main_set if x[0]+x[3] == 2], "impossible extra sum")
    for rows, cols in (((3,3),(4,3)), ((-1,7),(4,2)), ((True,5),(4,2))):
        try:
            choices(rows,cols)
        except ValueError:
            continue
        raise RuntimeError("invalid input accepted")
    print("enumeration comparisons:",count)
    print("main candidates:",main_set)
    print("boundary, parity, additional evidence, invalid inputs: OK")


if __name__ == "__main__":
    main()
