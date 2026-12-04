"""Paper-only pairing card; no data collection, training, or devices."""
from collections import Counter
from pathlib import Path
import json
P=Path(__file__).resolve().parent
FIELDS={"id","identity","modalities","clock","lag"}
def audit(rows):
    seen=set()
    detail=[]
    for row in rows:
        if type(row) is not dict or set(row)!=FIELDS: raise ValueError("bad fields")
        k,i,m,c,t=(row[x] for x in ("id","identity","modalities","clock","lag"))
        if type(k) is not str or not k.strip() or k in seen: raise ValueError("bad id")
        seen.add(k)
        if i not in ("same","different","unknown") or m not in ("complete","missing","unknown") or c not in ("common","unknown"):
            raise ValueError("bad evidence")
        if (c=="common") != (t is not None): raise ValueError("unsupported timing claim")
        if t is not None and (type(t) is not list or len(t)!=2 or any(type(x) is not int for x in t) or t[0]>t[1]):
            raise ValueError("invalid closed interval")
        hard=[]; soft=[]
        if i=="different": hard.append("different_identity")
        elif i=="unknown": soft.append("unconfirmed_identity")
        if m=="missing": hard.append("required_modality_missing")
        elif m=="unknown": soft.append("unconfirmed_modality")
        if c=="unknown": soft.append("no_common_clock")
        elif t[1]<5 or t[0]>12: hard.append("timing_outside")
        elif not (5<=t[0]<=t[1]<=12): soft.append("timing_overlap_only")
        detail.append(dict(id=k,status="reject" if hard else "uncertain" if soft else "pairable",
                           hard=hard,soft=soft))
    counts=Counter(x["status"] for x in detail)
    return dict(planned=len(detail),counts={x:counts[x] for x in ("pairable","reject","uncertain")},cases=detail)
def load(): return json.loads((P/"fixture.json").read_text(encoding="utf-8"))
if __name__=="__main__": print(json.dumps(audit(load()),indent=2))
