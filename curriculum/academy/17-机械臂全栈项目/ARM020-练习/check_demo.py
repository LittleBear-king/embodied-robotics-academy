import argparse
import json
from pathlib import Path


def check(value,reason):
    if not value:
        raise SystemExit(reason)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    r=json.loads(p.parse_args().report.read_text())
    baseline={k:"CONFIRMED" for k in ("datum","clamp","harness","clearance","cost")}
    baseline["strength"]="DEFERRED_PHYSICAL"
    cases={
        "paper":("paper",[],{}), "physical":("physical",["strength"],{"strength":"MISSING_OR_INAPPLICABLE"}),
        "cost_missing":("paper",[],{"cost":"MISSING_OR_INAPPLICABLE"}),
        "exact_duplicate":("paper",[],{}),
        "datum_missing":("paper",["datum"],{"datum":"MISSING_OR_INAPPLICABLE"}),
        "stale_harness":("paper",["harness"],{"harness":"MISSING_OR_INAPPLICABLE"}),
        "wrong_source":("paper",["clamp"],{"clamp":"MISSING_OR_INAPPLICABLE"}),
        "clamp_conflict":("paper",["clamp"],{"clamp":"CONFLICT"}),
        "harness_failed":("paper",["harness"],{"harness":"COUNTEREXAMPLE"}),
        "no_strength_substitution":("physical",["strength"],{"strength":"MISSING_OR_INAPPLICABLE"}),
    }
    expected={k:{"gate":g,"blocking":b,"status":baseline|s,
                 "result":"BLOCKED" if b else "PAPER_REVIEW_READY",
                 "real_release":"NOT_EVALUATED"} for k,(g,b,s) in cases.items()}
    check(r["cases"]==expected,"manual scenario mismatch")
    order=("datum","clamp","harness","clearance")
    actual={(bits,paper):(verdict,blocked) for bits,paper,verdict,blocked in r["grid"]}
    check(len(actual)==len(r["grid"])==64,"grid identity mismatch")
    ready=0
    for (bits,paper),(verdict,blocked) in actual.items():
        missing=sorted(name for i,name in enumerate(order) if not(bits >> i)&1)
        if not paper:
            missing.append("strength")
        check(missing==blocked and (verdict=="PAPER_REVIEW_READY")== (paper and bits in (15,31)),
              "grid decision mismatch")
        ready += verdict=="PAPER_REVIEW_READY"
    check(ready==2 and set(actual)=={(n,p) for n in range(32) for p in (False,True)},"grid coverage mismatch")
    check(r["evidence"]=="SYNTHETIC_ONLY" and r["hardware"]==r["purchases"]==r["prints"]=="NOT_RUN",
          "scope mismatch")
    print("ARM020: 10 synthetic review cards, 64 gate cases, no real release")


