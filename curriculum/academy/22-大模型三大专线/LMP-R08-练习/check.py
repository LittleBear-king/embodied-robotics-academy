from fractions import Fraction

SCALE = {"ms": 1_000, "us": 1, "s": 1_000_000}

def candidates(value, unit, q, cap):
    d = value * SCALE[unit]
    if not (1 <= d <= 10_000_000 and 0 <= q <= 1000 and 0 <= cap <= 100):
        raise ValueError("fixture domain")
    mid = Fraction(q)
    half = Fraction(1, 2)
    def keep(n):
        distance = abs(Fraction(n * 1_000_000, d) - mid)
        return distance < half or (distance == half and q % 2 == 0)
    return [n for n in range(cap + 1) if keep(n)]

def show(label, values):
    print(label + "=" + (",".join(map(str, values)) or "-"))

a = candidates(2, "s", 2, 20)
b = candidates(2_000, "ms", 3, 20)
pooled = {i + j for i in a for j in b}
show("even", a)
show("odd", b)
show("impossible", candidates(500, "ms", 1, 20))
show("zero", candidates(2, "s", 0, 20))
show("pool", sorted(pooled))
show("narrow", sorted(pooled & set(candidates(4, "s", 3, 20))))
show("bad_total", sorted(pooled & set(candidates(4, "s", 5, 20))))
print("unit_equivalent=" + ("yes" if a == candidates(2_000_000, "us", 2, 20) else "no"))
try:
    candidates(11, "s", 2, 20)
except ValueError:
    print("unsafe_rejected=yes")
else:
    raise RuntimeError("unchecked duration")
