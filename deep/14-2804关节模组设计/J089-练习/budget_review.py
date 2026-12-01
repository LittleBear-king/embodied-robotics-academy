"""J089 paper additive error budgets and outcome denominators."""
import json
from decimal import Decimal as D
from fractions import Fraction
from pathlib import Path


def pair(r):
    vals=[r[k] for k in ("baseline","candidate","baseline_half","candidate_half","base_cal_half","new_cal_half")]
    if any(x is None for x in vals) or not r["base_cal"] or not r["new_cal"]:
        return {"state":"unknown_bounds_or_identity"}
    a,b,u,v,g,h=map(D,vals)
    if not all(x.is_finite() for x in (a,b,u,v,g,h)) or min(u,v,g,h)<0:
        raise ValueError("invalid budget")
    same=r["base_cal"]==r["new_cal"]
    if same and g!=h:
        raise ValueError("inconsistent claimed shared additive source")
    half=u+v+(0 if same else g+h)
    delta=b-a
    low,high=delta-half,delta+half
    state="positive_bound" if low>0 else ("negative_bound" if high<0 else "direction_unresolved")
    return {"state":state,"delta":str(delta),"low":str(low),"high":str(high),"shared_cancelled":same}


def count(r):
    n,k,l=(r[key] for key in ("entered","failed","observed_no_failure"))
    if n is None:
        return {"state":"unknown_denominator"}
    if any(type(x) is not int or x<0 for x in (n,k,l)) or k+l>n:
        raise ValueError("count conservation violated")
    if n==0:
        return {"state":"no_exposure"}
    missing=n-k-l
    return {"state":"all_outcomes_known" if missing==0 else "incomplete_outcomes",
            "entered":n,"observed":k+l,"missing":missing,
            "sample_bounds":[str(Fraction(k,n)),str(Fraction(k+missing,n))]}


def bundle(d):
    def group(rows, fn):
        out={}
        for row in rows:
            name=row["id"]
            if not name or name in out:
                raise ValueError("unknown or duplicate identity")
            out[name]=fn(row)
        if not out:
            raise ValueError("empty study")
        return out
    return {"pairs":group(d["pairs"],pair),"counts":group(d["counts"],count),
            "hardware_qualified":False,"population_rate_estimated":False}


if __name__=="__main__":
    sample=json.loads(Path(__file__).with_name("budget.json").read_text(encoding="utf-8"))
    print(json.dumps(bundle(sample),ensure_ascii=False,sort_keys=True))
