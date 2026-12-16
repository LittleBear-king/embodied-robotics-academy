from fractions import Fraction as F

EFFECT = {"line": F(1, 4), "frame": F(-1, 2)}

def bounds(mix, *, same_rule=True, invariant=True):
    if any(w < 0 for w in mix.values()) or sum(mix.values()) != 1:
        raise ValueError("invalid target weights")
    if not same_rule or not invariant:
        return None
    center = sum((w * EFFECT[k] for k, w in mix.items() if k in EFFECT), F(0))
    unknown = sum((w for k, w in mix.items() if k not in EFFECT), F(0))
    return center - unknown, center + unknown

cases = [
    ({"line": F(3, 4), "frame": F(1, 4)}, {}, (F(1, 16), F(1, 16))),
    ({"line": F(1, 4), "frame": F(3, 4)}, {}, (F(-5, 16), F(-5, 16))),
    ({"line": F(1, 5), "frame": F(3, 5), "fold": F(1, 5)}, {}, (F(-9, 20), F(-1, 20))),
    ({"line": F(1, 4), "frame": F(1, 4), "fold": F(1, 2)}, {}, (F(-9, 16), F(7, 16))),
    ({"line": F(1)}, {"invariant": False}, None),
    ({"line": F(1)}, {"same_rule": False}, None),
    ({"fold": F(1)}, {}, (F(-1), F(1))),
]
for i, (mix, opts, expected) in enumerate(cases, 1):
    result = bounds(mix, **opts)
    if result != expected:
        raise RuntimeError((i, result, expected))
    print(i, result)
try:
    bounds({"line": F(1, 2)})
except ValueError:
    print("invalid weights rejected")
else:
    raise RuntimeError("invalid composition accepted")
