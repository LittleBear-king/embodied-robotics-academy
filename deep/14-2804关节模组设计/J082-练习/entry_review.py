"""Offline review of fictional first-power evidence. Never commands a supply."""
import json
from pathlib import Path

STAGES = ("identity","power_paper","idle_paper","preload_paper")
REQUIRE = {
    "identity": {"revision_match","approval_record_scope"},
    "power_paper": {"energy_budget","limit_definition","independent_isolation"},
    "idle_paper": {"zero_request","guard_log","fresh_samples"},
    "preload_paper": {"abort_review","load_path","supervision_record"}
}


def assess(events):
    i=0
    latched=False
    out=[]
    for row in events:
        gate=row["gate"]
        checks=row["evidence"]
        if latched:
            result, reason="locked","paper_refusal_persists"
        elif i==len(STAGES):
            result,reason="refused","paper_scope_exhausted"
            latched=True
        elif gate!=STAGES[i]:
            result,reason="refused","stage_order_mismatch"
            latched=True
        elif set(checks)!=REQUIRE[gate] or any(type(v) is not bool or not v for v in checks.values()):
            result,reason="refused","insufficient_evidence"
            latched=True
        else:
            result,reason="paper_evidence_matched","synthetic_check_only"
            i+=1
        out.append({"gate":gate,"result":result,"reason":reason,"execute_hardware":False})
    return {"record":out,"synthetic_sequence_complete":i==len(STAGES) and not latched,
            "real_power_approval":False}


def stored_energy_j(capacitance, volts, resistance, current_limit, duration):
    """Independent toy accounting: capacitor energy and idealized clamp dissipation separately."""
    from math import isfinite
    vals=(capacitance,volts,resistance,current_limit,duration)
    if any(type(x) not in (int,float) or not isfinite(x) or x<0 for x in vals):
        raise ValueError("all toy inputs must be finite nonnegative scalars")
    return capacitance*volts*volts/2, current_limit*current_limit*resistance*duration


if __name__=="__main__":
    rows=json.loads(Path(__file__).with_name("checks.json").read_text())
    for case,events in rows.items():
        print(case,json.dumps(assess(events),ensure_ascii=False,sort_keys=True))
