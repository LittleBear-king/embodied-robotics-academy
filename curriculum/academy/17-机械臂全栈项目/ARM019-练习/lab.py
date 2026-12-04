import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def gap(hole, shaft):
    if hole is None or shaft is None:
        return None, "UNKNOWN"
    if not (0 < hole[0] <= hole[1] and 0 < shaft[0] <= shaft[1]):
        return None, "INVALID_INTERVAL"
    low, high = F(hole[0]-shaft[1]), F(hole[1]-shaft[0])
    state = "CLEARANCE_ONLY" if low > 0 else "INTERFERENCE_ONLY" if high < 0 else "SIGN_OR_TOUCH_AMBIGUOUS"
    return [str(low), str(high)], state


def tip(d, z, a, b, mode="box"):
    if d <= 0 or min(a,b) < 0:
        return None, "INVALID_GEOMETRY"
    if mode == "box":
        t = F(z, d)
        one_side = abs(1-t)*a + abs(t)*b
    elif mode == "equal":
        one_side = F(min(a,b))
    else:
        return None, "UNKNOWN_RELATION"
    return [str(-one_side), str(one_side), str(2*one_side)], "MODEL_ONLY"


def report():
    first, _ = gap([1000,1004],[998,999])
    second, _ = gap([1001,1007],[998,999])
    a, b = F(first[1])/2, F(second[1])/2
    return {
        "cases": {
            "first": gap([1000,1004],[998,999]),
            "second": gap([1001,1007],[998,999]),
            "touch_allowed": gap([1000,1002],[998,1000]),
            "mixed": gap([998,1002],[999,1000]),
            "interference": gap([991,993],[995,997]),
            "missing": gap(None,[998,999]),
            "invalid": gap([1004,1000],[998,999]),
            "front": tip(40,60,a,b),
            "middle": tip(40,20,a,b),
            "back": tip(40,-20,a,b),
            "station": tip(40,40,a,b),
            "common_translation": tip(40,60,a,b,"equal"),
            "unknown_relation": tip(40,60,a,b,"unspecified"),
            "collapsed": tip(0,60,a,b),
        },
        "grid": [[d,z,a,b,*tip(d,z,a,b)] for d in (2,3,5)
                 for z in range(-4,10) for a in range(4) for b in range(4)],
        "evidence":"SYNTHETIC_ONLY",
        "actual_assembly":"NOT_CHECKED",
        "omitted":["coaxiality","shape","axial_clearance","load_deflection","transmission","temperature","measurement"],
        "hardware":"NOT_RUN",
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--new-dir", type=Path, required=True)
    args = p.parse_args()
    r = report()
    args.new_dir.mkdir(exist_ok=False)
    (args.new_dir/"report.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
