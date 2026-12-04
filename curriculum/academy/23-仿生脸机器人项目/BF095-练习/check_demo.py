"""Hand-enumerated independent witness check with no generator imports."""
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

E = {
    "accepted":dict(state="PAPER_RELEASE",rotation_quarters=1,translation=[10,20],
                    slope="-1",raw_zero="1"),
    "other_slot":dict(state="IDENTITY_REJECT",field="slot"),
    "old_generation":dict(state="IDENTITY_REJECT",field="generation"),
    "seat_unknown":dict(state="SEATING_UNPROVEN"),
    "missing_holdout_point":dict(state="MISSING_POINT"),
    "short_anchor":dict(state="UNSUPPORTED_ANCHOR"),
    "mirror":dict(state="WITNESS_REJECT",witness="c",residual=[4,0]),
    "moved_nonfit_point":dict(state="WITNESS_REJECT",witness="w",residual=[0,1]),
    "reversed":dict(state="CALIBRATION_DIRECTION_REJECT",slope="1"),
    "fit_middle_deviation":dict(state="FIT_CONSISTENCY_REJECT"),
    "extrapolation":dict(state="ZERO_OUTSIDE_INTERIOR",candidate="3"),
    "missing_zero_observation":dict(state="NO_INDEPENDENT_ZERO_WITNESS",candidate="1"),
    "zero_observation_wrong":dict(state="ZERO_WITNESS_REJECT",observed=1),
}


def verify(report):
    if report["version"]!="BF095-paper-v1" or report["results"]!=E:
        raise ValueError("identity or manual result mismatch")
    ex=report["inputs"]["accepted"]
    ref=report["frame"]
    for k in "abcw":
        u,v=ex["points"][k]
        if [v-20,10-u]!=ref[k]:
            raise ValueError("inverse geometry mismatch")
    for cmd,y in ex["fit"]+ex["hold"]:
        if Q(y)!=1-Q(cmd):
            raise ValueError("independent calibration mismatch")
    print("BF095 PASS: 13 paper cards, inverse geometry and exact neutral witness")


if __name__=="__main__":
    path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json"
    verify(json.loads(path.read_text(encoding="utf-8")))
