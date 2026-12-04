import json
from fractions import Fraction
from pathlib import Path

def protect(pool, claims):
    if pool is None or any(x[1] is None or x[2] is None for x in claims):
        return "missing", (), None
    if pool < 0 or len({x[0] for x in claims}) != len(claims) or any(min(x[1:]) < 0 for x in claims):
        return "invalid", (), None
    claims = {name:min(used,stated) for name,used,stated in claims}
    total = sum(claims.values())
    ratio = Fraction(pool,total) if total > pool else Fraction(1)
    parts = {name:cap*ratio for name,cap in claims.items()}
    return ("scaled" if total>pool else "covered"),tuple((k,str(parts[k])) for k in sorted(parts)),str(pool-sum(parts.values()))

def delta(a,b):
    if a[:5] != b[:5]:
        return "incompatible", None
    if a[5] >= b[5]:
        return "bad-stage",None
    if a[6] > b[6]:
        return "regressed",None
    return "delta", b[6]-a[6]

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    data=fixture()
    for name,v in data["budgets"].items():
        print(name,*protect(*v))
    for name,v in data["counters"].items():
        print(name,*delta(*v))
