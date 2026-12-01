"""J081 offline fixture-evidence ledger. Not safety software or hardware control."""
from math import isfinite
from pathlib import Path
import json

CHANNELS = {"torque_nm":(1,.05),"speed_rads":(5,.2),"temp_c":(45,.5),"fixture_force_n":(8,.4)}
STAGES = ("monitor_only","protected_stop","refuse_unknown")


def outcome(row):
    required={"guard_record","recovery_attempt","seen_at_ms","now_ms","channels"}
    if set(row)!=required or type(row["recovery_attempt"]) is not bool:
        raise ValueError("malformed synthetic row")
    if type(row["guard_record"]) is not bool or not row["guard_record"]:
        return "refuse_unknown",["guard_record_missing"]
    t=row["now_ms"]-row["seen_at_ms"]
    if not isfinite(t) or t<0 or t>50:
        return "refuse_unknown",["measurement_stale_or_invalid"]
    measured=row["channels"]
    if set(measured)!=set(CHANNELS) or any(type(x) not in (int,float) or not isfinite(x) for x in measured.values()):
        return "refuse_unknown",["unknown_measurement"]
    violated=[]
    for name,(bound,e) in CHANNELS.items():
        x=measured[name]
        upper=(x if name=="temp_c" else abs(x))+e
        if upper >= bound:
            violated.append(name)
    return ("protected_stop",sorted(violated)) if violated else ("monitor_only",[])


def audit(rows):
    locked=False
    report=[]
    for index,row in enumerate(rows):
        stage,reason=outcome(row)
        if locked:
            if row["recovery_attempt"]:
                reason=["manual_release_not_provided"]
            else:
                reason=["prior_stop_or_unknown"]
            stage="protected_stop"
        elif stage!="monitor_only":
            locked=True
        report.append({"sample":index,"paper_state":stage,"why":reason,
                       "physical_permit":False})
    return report


if __name__ == "__main__":
    f=Path(__file__).with_name("samples.json")
    print(json.dumps(audit(json.loads(f.read_text(encoding="utf-8"))),ensure_ascii=False))
