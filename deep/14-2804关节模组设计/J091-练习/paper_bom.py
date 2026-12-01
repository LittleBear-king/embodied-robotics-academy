"""J091 entirely fictional BOM: no procurement or physical release."""
from decimal import Decimal as D
from pathlib import Path
import json

SCOPE={"drive","housing","bearing"}
STATES={"approved","candidate","rejected"}
DOMAINS={"fit","thermal","electrical","firmware","test","repair"}


def review(bundle):
    if set(bundle)!={"parts"} or not bundle["parts"]:
        raise ValueError("expected nonempty paper BOM")
    by_id,by_slot={},{s:[] for s in SCOPE}
    for r in bundle["parts"]:
        if set(r)!={"slot","item","status","count","unit_cost","impacts"}:
            raise ValueError("bad paper BOM row")
        s,i,st,n,c,d=(r[k] for k in ("slot","item","status","count","unit_cost","impacts"))
        if not isinstance(i,str) or not i or i in by_id or s not in SCOPE or st not in STATES:
            raise ValueError("scope, identity or state conflict")
        if type(n) is not int or n<=0 or not d or len(set(d))!=len(d) or set(d)-DOMAINS:
            raise ValueError("invalid count or missing impact domain")
        if c is not None:
            if not isinstance(c,str):
                raise ValueError("paper cost should use exact decimal strings")
            c=D(c)
            if not c.is_finite() or c<0:
                raise ValueError("bad paper cost")
        by_id[i]=(s,st,n,c,sorted(d))
        by_slot[s].append(i)

    approved,alternatives,refused={},{},{}
    for s,ids in sorted(by_slot.items()):
        accepted=[i for i in ids if by_id[i][1]=="approved"]
        if len(accepted)!=1:
            raise ValueError("each required slot needs one paper baseline")
        base=accepted[0]
        _,_,n,c,_=by_id[base]
        if c is None:
            raise ValueError("approved paper baseline lacks cost")
        approved[s]={"id":base,"line_cost":str(n*c)}
        for i in sorted(ids):
            _,state,n_alt,c_alt,impacts=by_id[i]
            if state=="candidate":
                if n_alt!=n:
                    raise ValueError("candidate quantity not comparable")
                delta=None if c_alt is None else str(n_alt*c_alt-n*c)
                alternatives[i]={"slot":s,"paper_delta":delta,"review_needed":impacts}
            if state=="rejected":
                refused[i]={"slot":s,"excluded_from_baseline":True,"retained_impacts":impacts}
    total=sum(D(a["line_cost"]) for a in approved.values())
    return {"paper_currency":"invented_credits","paper_approved":approved,
            "paper_baseline_total":str(total),"candidates":alternatives,"rejected":refused,
            "purchase_approved":False,"physical_substitution_approved":False}


if __name__=="__main__":
    fixture=json.loads(Path(__file__).with_name("paper_bom.json").read_text())
    print(json.dumps(review(fixture),sort_keys=True,ensure_ascii=False))
