"""Z019: fixed synthetic trajectories and an offline eligibility/replay contract."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def qualified(origins, state, reached, decision, scored_before=False, digest_ok=True):
    if not digest_ok:
        return "contract_mismatch"
    if scored_before:
        return "already_seen"
    if "fit" in origins or "tune" in origins:
        return "shared_fit_or_tune_origin"
    if state not in {"reset","observable_prefix"}:
        return "state_unqualified"
    if reached > decision:
        return "future_support"
    return "eligible"


def slope(rows):
    return F(sum(x*y for x,y in rows),sum(x*x for x,_ in rows))


def metrics(theta, xs, ys):
    err=[y-theta*x for x,y in zip(xs,ys)]
    return len(err),sum(map(abs,err)),max(map(abs,err)),sum(err)


def run():
    a=[(1,2),(2,4)]
    b=[(2,4),(1,2)]
    theta=slope(a+b)
    cards = [
        ("D","cold",{"hold-D"},"reset",4,4,False,True,(1,2),(3,6)),
        ("E","warm",{"hold-E"},"observable_prefix",5,5,False,True,(1,2,3),(2,4,6)),
        ("D-copy","cold",{"fit","hold-D"},"reset",4,4,False,True,(1,2),(3,6)),
        ("C-reused","warm",{"tune"},"reset",4,4,True,True,(1,2),(2,4)),
        ("suffix","cold",{"hold-X"},"carried_unknown",4,4,False,True,(1,2),(3,6)),
        ("two-sided","cold",{"hold-Y"},"reset",6,5,False,True,(1,2),(3,6)),
        ("changed-transform","warm",{"hold-Z"},"reset",5,5,False,False,(1,2),(2,4)),
        ("fit-derived-window","warm",{"fit","hold-Q"},"observable_prefix",5,5,False,True,(1,2),(2,4)),
    ]
    threshold=F(1)
    rows={}
    totals=[]
    for cid,group,origins,state,reached,decision,seen,digest,xs,ys in cards:
        reason=qualified(origins,state,reached,decision,seen,digest)
        if reason!="eligible":
            rows[cid]=dict(reason=reason,n=None,mae=None,maximum=None,mean_signed=None,verdict=None)
            continue
        n,l1,maximum,signed=metrics(theta,xs,ys)
        mae=F(l1,n)
        rows[cid]=dict(reason=reason,n=n,mae=str(mae),maximum=str(maximum),
                       mean_signed=str(F(signed,n)),verdict="pass" if maximum<=threshold else "fail")
        totals.append((n,l1,mae))
    result=dict(theta=str(theta),threshold=str(threshold),fit_rows=4,rows=rows,
                row_mae=str(F(sum(x[1] for x in totals),sum(x[0] for x in totals))),
                trace_mae=str(sum(x[2] for x in totals)/len(totals)),
                census=dict(eligible=len(totals),rejected=len(rows)-len(totals)))
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),indent=2,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
