from itertools import product

# Abstract paper catalogue: column, boldness cost, integer reading slot range.
CARDS = ((0,4,0,2),(1,2,1,4),(2,0,2,5),(3,3,0,5))
TARGET = 3


def need(ok, label):
    if not ok:
        raise ValueError(label)


def box_min(card, alpha, beta):
    x, fixed, lo, hi = card
    need(lo <= hi and alpha >= 0 and beta >= 0, "ordered slot range and nonnegative weights")
    t = min(hi,max(lo,TARGET)) if beta else lo
    return fixed + alpha*(x-2)**2 + beta*(t-TARGET)**2, x, t


def brute(card,alpha,beta):
    x, fixed, lo, hi = card
    return min((fixed + alpha*(x-2)**2 + beta*(t-TARGET)**2,x,t) for t in range(lo,hi+1))


def main():
    checks = 0
    for card,a,b in product(CARDS,range(5),range(5)):
        need(box_min(card,a,b) == brute(card,a,b), "projection versus independent enumeration")
        checks += 1
    need(min(box_min(c,1,1) for c in CARDS) == (0,2,3), "unique baseline")
    # Temporarily remove the free column to expose tradeoff and tie.
    subset = (CARDS[0],CARDS[3])
    need(min(box_min(c,0,0) for c in subset) == (3,3,0), "zero-weight rules")
    need(box_min((2,0,1,1),1,1) == (4,2,1), "single-slot window")
    need(box_min((2,0,0,2),1,1) == (1,2,2), "legal endpoint")
    candidates = [(0,0,0,2),(3,2,0,5)]
    need(box_min(candidates[0],0,2)[0] == box_min(candidates[1],0,2)[0] == 2, "explicit tie")
    try:
        box_min((0,0,3,2),1,1)
    except ValueError:
        pass
    else:
        raise RuntimeError("empty window silently accepted")
    print("independent projection comparisons:", checks)
    print("baseline cost, column, slot:", *min(box_min(c,1,1) for c in CARDS))
    print("ties, zero weights, boundary and invalid window: OK")


if __name__ == "__main__":
    main()
