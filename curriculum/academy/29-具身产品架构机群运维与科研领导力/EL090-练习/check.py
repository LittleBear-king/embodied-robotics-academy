from fractions import Fraction as F

IDS = {"spring", "summer", "fall"}
CUR = {"spring": 2, "summer": 2, "fall": 1}
BASE = {"spring": 2, "summer": 1, "fall": 1}

def valid(values):
    return set(values) == IDS and all(v in (0, 1, 2) for v in values.values())

def judge(current, baseline, *, same_rubric=True):
    if not valid(current):
        return "product-open", ("research-open", None)
    product = "product-met" if min(current.values()) >= 1 else "product-missed"
    if not same_rubric or not valid(baseline):
        return product, ("research-open", None)
    gain = F(sum(current[k]-baseline[k] for k in IDS), len(IDS))
    return product, ("research-met" if gain >= F(1, 2) else "research-missed", gain)

cases = [
    (CUR, BASE, {}, ("product-met", ("research-missed", F(1, 3)))),
    (dict(CUR, fall=0), {"spring": 0, "summer": 1, "fall": 0}, {},
     ("product-missed", ("research-met", F(1)))),
    (CUR, {"spring": 0, "summer": 1, "fall": 0}, {},
     ("product-met", ("research-met", F(4, 3)))),
    (dict(CUR, fall=0), BASE, {}, ("product-missed", ("research-missed", F(0)))),
    (CUR, BASE, {"same_rubric": False}, ("product-met", ("research-open", None))),
    (CUR, {"spring": 2}, {}, ("product-met", ("research-open", None))),
    ({"spring": 2}, BASE, {}, ("product-open", ("research-open", None))),
    (dict(CUR, fall=3), BASE, {}, ("product-open", ("research-open", None))),
]
for idx, (cur, base, opts, expected) in enumerate(cases, 1):
    got = judge(cur, base, **opts)
    if got != expected:
        raise RuntimeError((idx, got, expected))
    print(idx, got)
