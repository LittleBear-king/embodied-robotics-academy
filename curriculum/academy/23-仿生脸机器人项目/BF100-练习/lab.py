"""Synthetic defense cards; no devices, machine data, policy training or network."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path

MECHANICAL={"linkage":dict(scope="paper-motion-v1",holdout="held-session-1",
                           peak=2,cost=4),
            "gear":dict(scope="paper-motion-v1",holdout="held-session-1",
                        peak=1,cost=8)}
MODEL={"static":dict(scope="paper-motion-v1",holdout="held-session-1",peak=3,cost=2),
       "history":dict(scope="paper-motion-v1",holdout="held-session-1",peak=8,cost=1)}

def select(cards, limit):
    judgments={}
    eligible={}
    for name,c in cards.items():
        if (c["scope"],c["holdout"])!=("paper-motion-v1","held-session-1"):
            judgments[name]="EVIDENCE_UNKNOWN"
            continue
        peak,cost=c["peak"],c["cost"]
        if any(type(x) is not int or x<0 for x in (peak,cost)):
            judgments[name]="EVIDENCE_UNKNOWN"
            continue
        judgments[name]="ELIGIBLE" if peak<=limit else "BLOCKED_PEAK"
        if peak<=limit:
            eligible[name]=cost
    if "EVIDENCE_UNKNOWN" in judgments.values():
        return dict(state="UNRESOLVED",judgments=judgments,defended=[])
    if not eligible:
        return dict(state="NO_FEASIBLE",judgments=judgments,defended=[])
    cheapest=min(eligible.values())
    return dict(state="PAPER_DEFENDABLE",judgments=judgments,
                defended=sorted(k for k,v in eligible.items() if v==cheapest))


def metric(records):
    n=len(records)
    if not n or any(x is not None and (type(x) is not int or x<0) for x in records):
        return dict(state="INVALID_RECORD")
    observed=[x for x in records if x is not None]
    old=str(F(sum(observed),len(observed))) if observed else None
    if len(observed)!=n:
        return dict(state="INCOMPLETE",legacy_observed_mean=old,eligible=False,peak=None)
    peak=max(observed)
    return dict(state="COMPLETE",legacy_observed_mean=old,eligible=peak<=2,peak=peak)


def report():
    return dict(contract="BF100-paper-v1",hardware="NOT_RUN",cases={
        "mechanical_nominal":select(MECHANICAL,2),
        "mechanical_tight":select(MECHANICAL,1),
        "mechanical_infeasible":select(MECHANICAL,0),
        "mechanical_mixed_scope":select(dict(MECHANICAL,gear=dict(MECHANICAL["gear"],scope="wrong-version")),2),
        "mechanical_missing":select(dict(MECHANICAL,gear=dict(MECHANICAL["gear"],peak=None)),2),
        "mechanical_tie":select(dict(MECHANICAL,gear=dict(MECHANICAL["gear"],cost=4)),2),
        "model_nominal":select(MODEL,5),
        "model_history_improved":select(dict(MODEL,history=dict(MODEL["history"],peak=4)),5),
        "model_holdout_leak":select(dict(MODEL,history=dict(MODEL["history"],holdout="fit-session")),5),
        "metric_even":metric([1,1,1,1]),
        "metric_spike":metric([0,0,0,4]),
        "metric_missing":metric([0,0,None,0]),
        "metric_empty":metric([]),
    })


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
