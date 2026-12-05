"""Z020 fixed fictional evidence cards, exact interval arithmetic, offline only."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def interval(a,b=None):
    return F(a),F(a if b is None else b)


def subtract(a,b):
    return a[0]-b[1],a[1]-b[0]


def multiply(a,b):
    corners=[x*y for x in a for y in b]
    return min(corners),max(corners)


def bound_status(residual,tolerance):
    lo,hi=residual
    if hi < -tolerance or lo > tolerance:
        return "outside"
    if lo >= -tolerance and hi <= tolerance:
        return "within"
    return "unresolved"


def evaluate(card):
    if card.get("digest")!="paper-bytes-v1":
        return {"reason":"bytes_unbound","estimate":None,"residual":None,"verdict":None}
    for key,expected in (("actor","pad-L"),("frame","fixture-X+"),("unit","count-v1"),
                         ("calibration","cal-V1"),("clock","grid-A"),("role","sealed-hold")):
        if card.get(key)!=expected:
            return {"reason":"mismatched_"+key,"estimate":None,"residual":None,"verdict":None}
    if card.get("independent") is not True or card.get("reference") is None:
        return {"reason":"reference_unqualified","estimate":None,"residual":None,"verdict":None}
    if card["ref_time"][0]>card["event"][0] or card["event"][1]>card["ref_time"][1]:
        return {"reason":"event_not_contained","estimate":None,"residual":None,"verdict":None}
    estimate=multiply(subtract(card["raw"],card["zero"]),card["gain"])
    residual=subtract(estimate,card["reference"])
    return {"reason":"eligible","estimate":list(map(str,estimate)),
            "residual":list(map(str,residual)),"verdict":bound_status(residual,F(1))}


def run():
    base=dict(digest="paper-bytes-v1", actor="pad-L",frame="fixture-X+",unit="count-v1",
              calibration="cal-V1",clock="grid-A",role="sealed-hold",independent=True,
              raw=interval(14),zero=interval(10),gain=interval(2),
              reference=interval("7.8","8.2"),event=(3,4),ref_time=(2,5))
    wider=dict(raw=interval("13.9","14.1"),zero=interval("9.9","10.1"),gain=interval("1.9","2.1"))
    overrides=dict(good={},wide=wider,signed=dict(wider,raw=interval("7.9","8.1"),reference=interval("-4.2","-3.8")),
                   outside=dict(raw=interval(16)),boundary=dict(reference=interval(7)),
                   actor_swap=dict(actor="pad-R"), frame_swap=dict(frame="fixture-X-"),
                   wrong_unit=dict(unit="force-v1"), cal_swap=dict(calibration="cal-V2"),
                   clock_swap=dict(clock="grid-B"), broken_bytes=dict(digest="different"),
                   wrong_role=dict(role="fitting"), shared_ref=dict(independent=False),
                   missing_ref=dict(reference=None), overlap_only=dict(ref_time=(4,5)))
    return {"schema":"Z020-teaching-v1","tolerance":"1","rows":{
        name:evaluate(dict(base,**patch)) for name,patch in overrides.items()}}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--new-dir",type=Path,required=True)
    output=ap.parse_args().new_dir
    output.mkdir()
    (output/"report.json").write_text(json.dumps(run(),indent=2,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
