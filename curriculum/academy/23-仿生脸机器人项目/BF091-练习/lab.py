"""A fictional signature table, not a plant model or real diagnostic."""
import argparse
import itertools
import json
from pathlib import Path

CHANNELS = ("route", "link", "skin", "neck")
SIGNATURES = {
    "reference": ("aligned", "continuous", "coupled", "moves"),
    "axis_mismatch": ("crossed", "continuous", "coupled", "moves"),
    "loose_connection": ("aligned", "intermittent", "coupled", "moves"),
    "corner_detachment": ("aligned", "continuous", "decoupled", "moves"),
    "neck_obstruction": ("aligned", "continuous", "coupled", "still"),
}


def classify(values):
    matches = [name for name, sig in SIGNATURES.items()
               if all(v is None or v == s for v, s in zip(values, sig))]
    observed = sum(v is not None for v in values)
    if not matches:
        result = "OUTSIDE_LIBRARY"
    elif len(matches) > 1:
        result = "AMBIGUOUS"
    elif observed != len(CHANNELS):
        result = "PARTIAL_UNIQUE"
    elif matches == ["reference"]:
        result = "REFERENCE_MATCH"
    else:
        result = "SIGNATURE_MATCH"
    return dict(result=result,matches=matches,observed=observed)


def packet(name, values, roles=None, epochs=None):
    roles = roles or ["observation"] * 4
    epochs = epochs or [7] * 4
    effective = [v if r=="observation" and g==7 else None
                 for v,r,g in zip(values,roles,epochs)]
    return dict(case=name, raw=values, roles=roles, epochs=epochs,
                effective=effective, **classify(effective))


def report():
    cases = [packet(k,list(v)) for k,v in SIGNATURES.items()]
    cases += [
        packet("missing_route", [None,"continuous","coupled","moves"]),
        packet("echo_route", ["crossed","continuous","coupled","moves"],
               ["receipt","observation","observation","observation"]),
        packet("old_link", ["aligned","intermittent","coupled","moves"], epochs=[7,6,7,7]),
        packet("all_missing", [None]*4),
        packet("combined", ["crossed","continuous","decoupled","moves"]),
        packet("unique_partial", ["crossed",None,"coupled","moves"]),
        packet("wrong_value", ["aligned","undefined","coupled","moves"]),
        packet("false_static_neck", ["aligned","continuous","coupled","still"],
               ["observation","observation","observation","receipt"]),
    ]
    grid = []
    for mask in itertools.product((False,True),repeat=4):
        counts = {}
        for sig in SIGNATURES.values():
            result = classify([v if keep else None for keep,v in zip(mask,sig)])["result"]
            counts[result] = counts.get(result,0)+1
        grid.append(dict(mask=list(mask), counts=counts))
    return dict(kind="BF091-paper-v1", channels=CHANNELS, signatures=SIGNATURES,
                cases=cases, masks=grid)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--new-dir",type=Path)
    a=ap.parse_args()
    payload=json.dumps(report(),sort_keys=True,indent=2)+"\n"
    if a.new_dir is None:
        print(payload,end="")
    else:
        a.new_dir.mkdir()
        (a.new_dir/"report.json").write_text(payload,encoding="utf-8")
