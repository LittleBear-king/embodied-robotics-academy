import argparse
import itertools
import json
from fractions import Fraction as F
from pathlib import Path


def check(ok, text):
    if not ok:
        raise SystemExit(text)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("report", type=Path)
    r = json.loads(p.parse_args().report.read_text())
    cards = {
        "first":[["1","6"],"CLEARANCE_ONLY"], "second":[["2","9"],"CLEARANCE_ONLY"],
        "touch_allowed":[["0","4"],"SIGN_OR_TOUCH_AMBIGUOUS"],
        "mixed":[["-2","3"],"SIGN_OR_TOUCH_AMBIGUOUS"],
        "interference":[["-6","-2"],"INTERFERENCE_ONLY"],
        "missing":[None,"UNKNOWN"], "invalid":[None,"INVALID_INTERVAL"],
        "front":[["-33/4","33/4","33/2"],"MODEL_ONLY"],
        "middle":[["-15/4","15/4","15/2"],"MODEL_ONLY"],
        "back":[["-27/4","27/4","27/2"],"MODEL_ONLY"],
        "station":[["-9/2","9/2","9"],"MODEL_ONLY"],
        "common_translation":[["-3","3","6"],"MODEL_ONLY"],
        "unknown_relation":[None,"UNKNOWN_RELATION"], "collapsed":[None,"INVALID_GEOMETRY"],
    }
    check(r["cases"] == cards,"manual cases disagree")
    expected = {}
    for d,z,a,b in itertools.product((2,3,5),range(-4,10),range(4),range(4)):
        # Independently trace every signed integral support pair: the affine
        # extremes include the four rectangle corners so integer sampling is
        # exact here even though the underlying displacement is continuous.
        points = [F(y1)+F(z*(y2-y1),d) for y1,y2 in
                  itertools.product(range(-a,a+1),range(-b,b+1))]
        low, high = min(points), max(points)
        expected[d,z,a,b] = [[str(low),str(high),str(high-low)],"MODEL_ONLY"]
    rows = {(d,z,a,b):[out,status] for d,z,a,b,out,status in r["grid"]}
    check(len(r["grid"]) == len(expected) == 672 and rows == expected,"grid mismatch")
    check(r["evidence"] == "SYNTHETIC_ONLY" and r["hardware"] == "NOT_RUN"
          and r["actual_assembly"] == "NOT_CHECKED" and len(r["omitted"]) == 7,"scope mismatch")
    print("ARM019: 14 paper cards, 672 exact grid cells, synthetic only")
