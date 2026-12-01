"""Synthetic batch-change hearing; no real release decision."""
from fractions import Fraction

BASE = {"A": (90,100), "B": (1,10)}
CHANGED = {"A": (19,20), "B": (20,100)}

def rate(counts):
    good, seen = counts
    if type(good) is not int or type(seen) is not int or not 0 <= good <= seen:
        raise ValueError("invalid counts")
    return None if not seen else Fraction(good, seen)

def pooled(rows):
    for row in rows.values():
        rate(row)
    return rate((sum(n for n,d in rows.values()), sum(d for n,d in rows.values())))

def compare(old, new, required, same_contract):
    if not same_contract:
        return {"state":"measurement_contract_changed", "delta":{}, "release":False}
    delta, unknown = {}, []
    for key in required:
        lhs, rhs = (rate(row.get(key, (0,0))) for row in (old,new))
        if lhs is None or rhs is None:
            unknown.append(key)
        else:
            delta[key] = rhs - lhs
    return {"state":"insufficient" if unknown else "descriptive_only",
            "delta":delta,"unknown":unknown,"release":False}

def main():
    assert pooled(BASE)==Fraction(91,110) and pooled(CHANGED)==Fraction(13,40)
    print("PASS aggregate rate declines")
    r=compare(BASE,CHANGED,"AB",True)
    assert r["delta"]=={"A":Fraction(1,20),"B":Fraction(1,10)}
    assert all(d>0 for d in r["delta"].values()) and pooled(BASE)>pooled(CHANGED)
    print("PASS both strata improve while pooled proportion falls")
    assert (10*r["delta"]["A"] + r["delta"]["B"])/11 == Fraction(3,55)
    print("PASS fixed old-mix weighted descriptive difference")
    assert compare(BASE,CHANGED,"ABC",True)["unknown"]==["C"]
    assert compare(BASE,dict(CHANGED,B=(0,0)),"AB",True)["unknown"]==["B"]
    print("PASS unobserved C / zero denominator is not a zero yield")
    assert compare(BASE,CHANGED,"AB",False)["state"]=="measurement_contract_changed"
    print("PASS changed measurement contract refuses comparison")
    assert not r["release"] and r["state"]=="descriptive_only"
    try:
        rate((7,6))
    except ValueError:
        print("PASS impossible aggregate input rejected; no release")
    else:
        raise AssertionError("out of range input accepted")

if __name__=="__main__":
    main()
