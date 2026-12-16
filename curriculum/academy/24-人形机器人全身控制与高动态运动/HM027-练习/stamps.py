from itertools import product

POSITIONS = (0, 1, 2, 4)
CAPS = (2, 3, 2, 2)


def need(ok, label):
    if not ok:
        raise ValueError(label)


def eliminate(total, score):
    need(type(total) is int and type(score) is int and total >= 0, "integer totals")
    out = set()
    for c,d in product(range(CAPS[2]+1),range(CAPS[3]+1)):
        b = score - 2*c - 4*d
        a = total - b - c - d
        if 0 <= a <= CAPS[0] and 0 <= b <= CAPS[1]:
            out.add((a,b,c,d))
    return out


def main():
    catalogue = tuple(product(*(range(cap+1) for cap in CAPS)))
    count = 0
    for total,score in product(range(11),range(17)):
        direct = {p for p in catalogue if sum(p) == total
                  and sum(x*y for x,y in zip(POSITIONS,p)) == score}
        need(direct == eliminate(total,score), "elimination versus enumerate all")
        count += 1
    cases = sorted(eliminate(5,9))
    need(cases == [(0,3,1,1),(1,1,2,1),(2,1,0,2)], "exact main set")
    need(min(cases,key=lambda p:(max(p),p)) == (1,1,2,1), "representative only")
    need(sum(max(p) == 2 for p in cases) == 2, "minimax tied")
    need(not eliminate(1,3) and eliminate(0,0) == {(0,0,0,0)}, "interior gap and zero")
    for bad in ((-1,0),(True,7)):
        try:
            eliminate(*bad)
        except ValueError:
            continue
        raise RuntimeError("invalid input accepted")
    print("independent request comparisons:", count)
    print("candidates for total 5 score 9:", cases)
    print("two minimax ties, unreachable interior request, and validation: OK")


if __name__ == "__main__":
    main()
