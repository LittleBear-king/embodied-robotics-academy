"""J085 paper thermal evidence review. No real rating, sensors, actuation or parameters."""
import csv
import io
import math
from pathlib import Path

FIELDS=("ambient_c","start_s","end_s","torque_nm","case_t0_c","case_t1_c",
        "inner_t0_c","inner_t1_c")


def read(text):
    groups={}
    for row in csv.DictReader(io.StringIO(text)):
        vals={k:float(row[k]) if row[k] else None for k in FIELDS}
        if any(not math.isfinite(x) for x in vals.values() if x is not None):
            raise ValueError("nonfinite observation")
        if row["complete"] not in ("true","false") or row["cooling"] not in ("still","forced"):
            raise ValueError("unknown paper scope")
        groups.setdefault(row["case"],[]).append((row["cooling"],row["complete"]=="true",vals))
    return {k:evaluate(rows) for k,rows in groups.items()}


def evaluate(rows):
    first=rows[0][2]
    output={"cooling":rows[0][0],"ambient_c":first["ambient_c"],"nominal_torque_nm":first["torque_nm"],
            "physical_rating":False,"release_approval":False}
    if any(x is None for _,_,row in rows for x in row.values()):
        return {**output,"status":"unknown_missing_channels"}
    t_last=None
    sample_peak_case=sample_peak_inner=-math.inf
    slope_peak_case=slope_peak_inner=total=0
    for cooling,complete,row in rows:
        if (cooling!=output["cooling"] or row["ambient_c"]!=output["ambient_c"]
                or row["torque_nm"]!=output["nominal_torque_nm"]):
            raise ValueError("mixed thermal scope")
        t0,t1=row["start_s"],row["end_s"]
        a,b=row["case_t0_c"],row["case_t1_c"]
        p,q=row["inner_t0_c"],row["inner_t1_c"]
        if t1<=t0 or (t_last is not None and t_last!=(t0,a,p)):
            raise ValueError("time or sampled temperature discontinuity")
        t_last=(t1,b,q)
        if not complete:
            return {**output,"status":"censored_no_duration_claim"}
        dt=t1-t0
        total+=dt
        sample_peak_case=max(sample_peak_case,a,b)
        sample_peak_inner=max(sample_peak_inner,p,q)
        slope_peak_case=max(slope_peak_case,abs(b-a)/dt)
        slope_peak_inner=max(slope_peak_inner,abs(q-p)/dt)
    if sample_peak_case+.4>=40 or sample_peak_inner+.7>=50:
        state="paper_limit_not_resolved"
    elif total<4 or len(rows)<2 or max(slope_peak_case,slope_peak_inner)>.05:
        state="paper_not_plateau"
    else:
        state="paper_window_qualified"
    return {**output,"status":state,"case_upper_c":sample_peak_case+.4,
            "inner_upper_c":sample_peak_inner+.7,"duration_s":total,
            "case_slope_peak":slope_peak_case,"inner_slope_peak":slope_peak_inner}


if __name__=="__main__":
    for name,row in read(Path(__file__).with_name("thermal_windows.csv").read_text()).items():
        print(name,row)
