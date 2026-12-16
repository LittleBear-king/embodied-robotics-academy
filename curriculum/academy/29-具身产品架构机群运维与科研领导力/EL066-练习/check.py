from fractions import Fraction as F

FRAME = {
    "plain": ((4, 6), (2, 3)),
    "dense": ((3, 7), (4, 5)),
    "archive": ((0, 1), (2, 3)),
}

def net(segment):
    row = FRAME.get(segment)
    if row is None:
        return None
    (glo, ghi), (clo, chi) = row
    return glo - chi, ghi - clo

def classify(pair):
    if pair is None:
        return "out-of-scope"
    lo, hi = pair
    if lo > 0:
        return "positive"
    if hi < 0:
        return "negative"
    return "not-established"

def compose(weights):
    if any(x < 0 for x in weights.values()) or sum(weights.values()) != 1:
        raise ValueError("bad weights")
    if any(net(k) is None for k, w in weights.items() if w):
        return None
    return tuple(sum(w * net(k)[i] for k, w in weights.items() if w) for i in range(2))

def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

check("plain", (net("plain"), classify(net("plain"))), ((1,4), "positive"))
check("dense", (net("dense"), classify(net("dense"))), ((-2,3), "not-established"))
check("archive", (net("archive"), classify(net("archive"))), ((-3,-1), "negative"))
check("unlisted", classify(net("other")), "out-of-scope")
check("equal", compose({k:F(1,3) for k in FRAME}), (F(-4,3),F(2)))
check("plain-heavy", compose({"plain":F(3,4),"dense":F(1,4)}), (F(1,4),F(15,4)))
check("zero-boundary", classify((0,1)), "not-established")
check("missing-positive-weight", compose({"plain":F(1,2),"other":F(1,2)}), None)
check("missing-zero-weight", compose({"plain":F(1),"other":F(0)}), (1,4))
try:
    compose({"plain":F(3,2), "dense":F(-1,2)})
except ValueError:
    print("negative weight rejected")
else:
    raise RuntimeError("negative weight accepted")
