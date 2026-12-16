"""Abstract signed sample cards; no instruments, I/O, or line implementation."""
from fractions import Fraction as F
import numpy as np

samples = [(6, -2), (3, 3), (4, -4), (-1, 5), (0, 0)]
basis = .5*np.array([[1., 1.], [1., -1.]])
inverse = np.array([[1., 1.], [1., -1.]])


def check(ok, name):
    if not ok:
        raise RuntimeError(name)


text = []
for a, b in samples:
    expected = (F(a+b, 2), F(a-b, 2))
    view = np.array([a, b], dtype=float)
    cm, dm = basis @ view
    check((cm, dm) == expected, "fraction agreement")
    check(np.array_equal(inverse @ [cm, dm], view), "invertible pair")
    bad = basis @ [a, -b]
    check(tuple(bad) == (dm, cm), "one sign swap interchanges half sum/difference")
    check(tuple(basis @ [-a, -b]) == (-cm, -dm), "reverse whole section")
    check(tuple(basis @ [b, a]) == (cm, -dm), "channel exchange")
    text.append(f"terminals=({a},{b}) sum-half={expected[0]} diff-half={expected[1]} "
                f"flip-one=({F(a-b, 2)},{F(a+b, 2)})")

sym = basis @ np.diag([2., 2.]) @ inverse
asym = basis @ np.diag([3., 1.]) @ inverse
check(np.array_equal(sym, [[2., 0.], [0., 2.]]), "symmetric toy")
check(np.array_equal(asym, [[2., 1.], [1., 2.]]), "asymmetric toy")
check(np.array_equal(asym @ [0., 2.], [2., 4.]), "pure differential input mapped to both")
print("\n".join(text))
print("toy symmetric offdiagonal=0; toy asymmetric offdiagonal=1; pure difference (0,2)->(2,4)")
