import json
from fractions import Fraction as F
from itertools import permutations

P = 3


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pow2(e):
    return F(2**e) if e >= 0 else F(1, 2**(-e))


def quant(x):
    x = F(x)
    if not x:
        return x
    sign = -1 if x < 0 else 1
    a = abs(x)
    e = 0
    while a < pow2(e):
        e -= 1
    while a >= pow2(e+1):
        e += 1
    step = pow2(e+1-P)
    m = round(a/step)
    return sign*m*step


def independent_grid(x):
    if not x:
        return F()
    a = abs(x)
    _, _, y = min((abs(a-m*pow2(e-2)), m % 2, m*pow2(e-2))
                  for e in range(-16,17) for m in range(4,8))
    return -y if x < 0 else y


def accumulate(values):
    out = F()
    for value in values:
        out = quant(out + quant(value))
    return out


def main():
    witnesses = [
        (F(1,10), F(3,32)), (F(9,8), F(1)),
        (F(13,8), F(3,2)), (F(15,8), F(2)),
        (F(-9,8), F(-1)), (F(1,8), F(1,8)), (F(0), F(0)),
    ]
    for x, wanted in witnesses:
        require(quant(x) == independent_grid(x) == wanted, "hand witness")
    for n in range(-127,128):
        x = F(n,64)
        q = quant(x)
        require(q == independent_grid(x), "nearest grid")
        require(quant(q) == q and quant(-x) == -q, "idempotence and sign")
        require(abs(q-x) <= abs(x)/8, "unit bound")
    terms = (F(1), F(1,8), F(-1))
    values = set(accumulate(order) for order in permutations(terms))
    require(values == {F(0), F(1,8)} and sum(terms) == F(1,8), "order witness")
    require(accumulate(terms) == F(0), "large first")
    require(accumulate((terms[0],terms[2],terms[1])) == F(1,8), "cancel first")
    x, y = F(17,16), F(1)
    require(quant(quant(x)-quant(y)) == F(0) and x-y == F(1,16),
            "input errors dominate")
    print(json.dumps({"checked": 255, "permutations": 6,
                      "witnesses": [[str(x), str(q)] for x,q in witnesses],
                      "sum_values": [str(v) for v in sorted(values)],
                      "exact_difference": str(x-y)}, sort_keys=True))


if __name__ == "__main__":
    main()
