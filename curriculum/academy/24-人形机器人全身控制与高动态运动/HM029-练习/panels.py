from itertools import product

PATHS = tuple((0,a,b,3) for a,b in product(range(4),repeat=2) if a <= b)


def check(ok,label):
    if not ok:
        raise ValueError(label)


def metrics(p):
    check(len(p) == 4 and p[0] == 0 and p[-1] == 3
          and all(type(x) is int for x in p)
          and list(p) == sorted(p), "paper alphabet and endpoints")
    gaps = tuple(y-x for x,y in zip(p,p[1:]))
    return abs(p[1]) + abs(p[2]-3), sum(d*d for d in gaps)


def reverse_model(a,b):
    result = {}
    for i,j,k in product(range(4),repeat=3):
        if i+j+k == 3:
            path = (0,i,i+j,3)
            result[path] = a*(i+k) + b*(i*i+j*j+k*k)
    return result


def main():
    n=0
    for a,b in product(range(7),range(4)):
        left = {p:sum(c*v for c,v in zip((a,b),metrics(p))) for p in PATHS}
        check(left == reverse_model(a,b), "all scores versus independent increments")
        n += 1
    winners = []
    for a in (1,2,3,4,5):
        costs = reverse_model(a,1)
        best = min(costs.values())
        winners.append(sum(cost == best for cost in costs.values()))
    check(winners == [1,3,2,3,1], "phase tie oracles")
    check(len(PATHS)==10, "candidate count")
    check(metrics((0,1,2,3)) == (2,3) and metrics((0,0,3,3)) == (0,9), "fixed paper paths")
    try:
        metrics((0,2,1,3))
    except ValueError:
        pass
    else:
        raise RuntimeError("invalid alphabet ordering accepted")
    print("whole-score table comparisons:",n)
    print("winner counts at weights 1 through 5:",*winners)
    print("path endpoints alone do not select one intent: OK")


if __name__ == "__main__":
    main()
