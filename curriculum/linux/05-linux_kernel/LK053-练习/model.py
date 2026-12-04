"""Synthetic shared-line claims. No IRQ handler or register access."""
import json
from pathlib import Path

def nat(x):
    return type(x) is int and x>=0

def label(x):
    return isinstance(x,str) and bool(x.strip())

def classify(line, invocation, interval, plan, rows, scope_complete):
    left,right=interval
    if not (label(line) and label(invocation) and nat(left) and nat(right) and left<=right
            and type(scope_complete) is bool):
        raise ValueError("plan")
    members={}
    for owner,gen in plan:
        if not label(owner) or not nat(gen) or owner in members:
            raise ValueError("member")
        members[owner]=gen
    if not members:
        raise ValueError("empty members")
    valid={o:[] for o in members}
    reasons={x:0 for x in ("other_invocation","other_owner","old_generation","outside_window","unverified")}
    for rl,ri,o,g,t,quality,claim in rows:
        if not (all(label(a) for a in (rl,ri,o)) and nat(g) and nat(t)
                and quality in ("trusted","unknown") and (claim is None or type(claim) is bool)):
            raise ValueError("row")
        if (rl,ri)!=(line,invocation):
            reasons["other_invocation"]+=1
        elif o not in members:
            reasons["other_owner"]+=1
        elif g!=members[o]:
            reasons["old_generation"]+=1
        elif not left<=t<=right:
            reasons["outside_window"]+=1
        elif quality!="trusted" or claim is None:
            reasons["unverified"]+=1
        else:
            valid[o].append(claim)
    out={}
    for o in sorted(members):
        v=valid[o]
        out[o]={"state":"unknown" if not v else "ambiguous" if len(v)>1 else "owned" if v[0] else "not_owned",
                "eligible_rows":len(v)}
    yes=sum(v["state"]=="owned" for v in out.values())
    no=sum(v["state"]=="not_owned" for v in out.values())
    n=len(members)
    return {"owners":out,"excluded_rows":reasons,"scope_complete":scope_complete,
            "claimed_bounds_among_planned":[yes,n-no],
            "whole_line":"at_least_one_confirmed" if yes else
                  "none_confirmed_for_complete_scope" if scope_complete and no==n else "unresolved"}

def report():
    cards=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    return {name:classify(**c) for name,c in cards.items()}

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
