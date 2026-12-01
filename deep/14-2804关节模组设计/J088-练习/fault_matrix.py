"""J088 synthetic symptom ledger; no physical stimulus or root-cause claim."""
from pathlib import Path
import csv
import io
import math


def number(x):
    if x=="":
        return None
    v=float(x)
    if not math.isfinite(v):
        raise ValueError("nonfinite channel")
    return v


def parse(text):
    seen={}
    for row in csv.DictReader(io.StringIO(text)):
        name=row["case"]
        if not name or name in seen or row["synced"] not in ("true","false"):
            raise ValueError("bad case, duplicate or wrong sync status")
        vals={k:number(row[k]) for k in ("rail_v","voltage_onset_ms","drive_reset_ms",
                     "vibration_rms","reference_rms","comm_errors")}
        seen[name]=review(vals,row["synced"]=="true")
    if not seen:
        raise ValueError("empty fixtures")
    return seen


def review(vals, synced):
    labels, unresolved=[],[]
    rail, onset, reset, vibration, ref, errors=(vals[k] for k in (
        "rail_v","voltage_onset_ms","drive_reset_ms","vibration_rms","reference_rms","comm_errors"))
    if any(x is not None and x<0 for x in vals.values()):
        raise ValueError("scope requires nonnegative magnitudes and timestamps")
    if vibration is None or ref is None:
        unresolved.append("mechanical_channel_missing")
    elif vibration-ref>.5:
        labels.append("vibration_excess")
    if rail is None:
        unresolved.append("rail_not_measured")
    elif rail<10:
        if (not synced) or onset is None or reset is None:
            unresolved.append("rail_reset_order_unproved")
        elif reset-onset>2:
            labels.append("rail_drop_precedes_reset")
        else:
            unresolved.append("rail_reset_order_unproved")
    if errors is None:
        unresolved.append("communication_channel_missing")
    elif not errors.is_integer():
        raise ValueError("error counter must be integral")
    elif errors>5:
        labels.append("communication_anomaly")
    verdict = "multiple_signatures" if len(labels)>1 else ("single_signature" if labels else "no_paper_signature")
    return {"labels":labels,"unresolved":unresolved,"verdict":verdict,
            "root_cause_proved":False,"real_test":False}


if __name__=="__main__":
    print(parse(Path(__file__).with_name("symptoms.csv").read_text()))
