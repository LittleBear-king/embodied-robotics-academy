"""U001: data-only, no device, network, simulator or third-party dependency."""
import argparse
import csv
import json
from pathlib import Path

FIELDS = "sample frame z_down_mm z_valid sample_ms receipt_ms u_mm".split()
DEFAULT = Path(__file__).with_name("fixture.csv")
def row_result(r, ground=240, frame="room-A", age_limit=80, target=(900,1100)):
    if type(ground) is not int or type(age_limit) is not int or age_limit < 0:
        raise ValueError("invalid calibration")
    if len(target)!=2 or not all(type(x) is int for x in target) or target[0]>target[1]:
        raise ValueError("invalid target")
    out = {"sample": r["sample"]}
    def unknown(reason):
        return dict(out, verdict="unknown", reason=reason)
    if r["frame"] != frame: return unknown("reference")
    if r["z_valid"] != "1": return unknown("validity")
    try:
        z, sample, receipt, u = (int(r[k]) for k in ("z_down_mm","sample_ms","receipt_ms","u_mm"))
    except (ValueError,TypeError): return unknown("format")
    if min(sample,receipt,u)<0: return unknown("format")
    if receipt<sample: return unknown("clock")
    if receipt-sample>age_limit: return unknown("stale")
    h = ground-z
    a,b=h-u,h+u; lo,hi=target
    if lo<=a and b<=hi: v="inside"
    elif b<lo or a>hi: v="outside"
    else: v="overlap"
    return dict(out, verdict=v, height_mm=h, bounds_mm=[a,b], age_ms=receipt-sample)

def run(path):
    with path.open(encoding="utf-8", newline="") as f:
        rd=csv.DictReader(f)
        if rd.fieldnames!=FIELDS: raise ValueError("header mismatch")
        records=list(rd)
    if not records: raise ValueError("no records")
    ids=set(); rows=[]
    for r in records:
        if (None in r or not all(isinstance(r[k],str) and r[k] for k in FIELDS)
                or r["sample"] in ids): raise ValueError("empty/extra/duplicate")
        ids.add(r["sample"]); rows.append(row_result(r))
    return rows

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", nargs="?",type=Path,default=DEFAULT)
    print(json.dumps(run(p.parse_args().file),indent=2,ensure_ascii=False))
