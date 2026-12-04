"""Fictional indoor tabletop frame ledger: arithmetic only, no device."""
import json
ROWS=[
 ("module", "purchased", 2, 45, 50, "exercise sheet A"),
 ("plate", "structure", 1, 110, 120, "exercise sheet B"),
 ("spacer", "structure", 4, 5, 7, "exercise sheet C"),
 ("label", "unknown", 1, None, None, "not bounded"),
 ("insert", "unknown", 2, 1, 4, "placeholder bounds only"),
]
def audit(rows):
    seen=set()
    buckets={k:[0,0] for k in ("purchased","structure","unknown")}
    unresolved=[]
    for code,kind,qty,lo,hi,source in rows:
        if type(code) is not str or not code.strip() or code in seen: raise ValueError("bad or duplicate identity")
        if kind not in buckets or type(qty) is not int or qty<=0 or type(source) is not str or not source.strip():
            raise ValueError("bad category, count or provenance")
        seen.add(code)
        if lo is None or hi is None:
            if kind!="unknown" or lo is not None or hi is not None: raise ValueError("unsupported open bound")
            unresolved.append(code)
            continue
        if any(type(v) is not int or v<0 for v in (lo,hi)) or lo>hi: raise ValueError("bad interval")
        totals=buckets[kind]
        totals[0]+=qty*lo
        totals[1]+=qty*hi
    lo,hi=(sum(b[i] for b in buckets.values()) for i in (0,1))
    return dict(by_kind_g=buckets, bounded_subtotal_g=[lo,hi],
                total_g=[lo,None if unresolved else hi], unresolved=sorted(unresolved))
if __name__=="__main__": print(json.dumps(audit(ROWS),indent=2))
