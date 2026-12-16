from fractions import Fraction as F
from itertools import combinations


def require(condition, label):
    if not condition:
        raise ValueError(label)


def calculate(rows):
    require(len(rows) >= 2, "at least two rows")
    require(all(w > 0 for z, w in rows), "positive weights")
    W = sum(w for z, w in rows)
    M = sum(w*z for z, w in rows)
    Q = sum(w*z*z for z, w in rows)
    # Direct determinant versus independent pair-difference expansion.
    det = W*Q - M*M
    pairs = sum(w*v*(z-y)**2 for (z,w),(y,v) in combinations(rows,2))
    require(det == pairs, "independent determinant")
    return W, M, Q, det


def loss(rows, a, b):
    return sum(w*(a+b*z)**2 for z,w in rows)/2


def main():
    flat = [(F(0),F(w)) for w in (1,2,3,4)]
    lifted = flat[:-1] + [(F(1,10),F(4))]
    near = flat[:-1] + [(F(1,100),F(4))]
    base = calculate(flat)
    first = calculate(lifted)
    second = calculate(near)
    require(base == (10,0,0,0), "flat oracle")
    require(first == (10,F(2,5),F(1,25),F(6,25)), "lifted oracle")
    require(second[-1] == first[-1]/100, "square scaling")
    shifted = [(z+7,w) for z,w in lifted]
    require(calculate(shifted)[-1] == first[-1], "origin invariance")
    require(loss(shifted, F(3)-7*F(2), F(2)) == loss(lifted,F(3),F(2)), "coordinate equivalence")
    require(calculate(lifted[::-1]) == first, "order invariance")
    W,M,Q,det = first
    require(2*loss(lifted,-M/W,F(1)) == det/W, "centering oracle")
    require(loss(flat,F(0),F(5)) == 0, "nonzero null witness")
    require(calculate([(F(7), w) for _,w in flat])[-1] == 0, "nonzero flat coordinate")
    require(calculate(lifted+[(F(0),F(1))])[-1] > det, "more baseline weight")
    for invalid in ([(F(0),F(1))], [(F(0),F(1)),(F(1),F(0))]):
        try:
            calculate(invalid)
        except ValueError:
            continue
        raise RuntimeError("malformed rows unexpectedly accepted")
    print("flat determinant:", base[-1])
    print("lifted determinant:", first[-1])
    print("near determinant:", second[-1])
    print("centered curvature:", det/W)
    print("origin, order, null witness, independent expansion, validation: OK")


if __name__ == "__main__":
    main()
