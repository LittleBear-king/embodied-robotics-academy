from argparse import ArgumentParser
import csv
from pathlib import Path
import sys

NAMES = ("refL", "refR", "bodyL", "bodyR", "edgeL", "edgeR")
BASE = ((10,5), (90,5), (23,30), (77,30), (15,35), (85,35))

# Each pair is (signed tangent, signed normal) in the one synthetic view.
CASES = (
    ("unchanged", {}, "none"),
    ("view-shift", dict.fromkeys(NAMES, (4,2)), "view-only"),
    ("surface-drift", dict.fromkeys(NAMES[2:], (4,0)), "whole-drift"),
    ("left-lift", {"edgeL": (0,4)}, "local-edge"),
    ("combined", {"bodyL": (4,0), "bodyR": (4,0),
                  "edgeL": (4,4), "edgeR": (4,0)}, "mixed"),
    ("view-plus-lift", {**dict.fromkeys(NAMES, (4,2)), "edgeL": (4,6)}, "local-edge"),
    ("missing-edge", {"edgeL": None}, "unknown"),
    ("missing-reference", {"refL": None}, "unknown"),
    ("divergent-reference", {"refR": (1,0)}, "reference-conflict"),
    ("point-swap", {"bodyL": (54,0), "bodyR": (-54,0)}, "point-order-conflict"),
    ("edge-tangent", {"edgeL": (4,0)}, "other-pattern"),
    ("both-edges", {"edgeL": (0,4), "edgeR": (0,4)}, "other-pattern"),
    ("inward-edge", {"edgeL": (0,-4)}, "other-pattern"),
    ("small-shift", dict.fromkeys(NAMES[2:], (1,0)), "below-template"),
    ("small-edge", {"edgeL": (0,1)}, "below-template"),
)


def record(edits):
    pts = {}
    for name, (x,y) in zip(NAMES, BASE):
        change = edits.get(name, (0,0))
        pts[name] = None if change is None else (x+change[0], y+change[1])
    return pts


def sub(a, b):
    return tuple(x-y for x,y in zip(a,b))


def classify(after):
    if any(after[n] is None for n in ("refL", "refR")):
        return "unknown", None, None, None
    r1, r2 = (sub(after[n], p) for n,p in zip(NAMES[:2], BASE[:2]))
    if r1 != r2:
        return "reference-conflict", None, None, None
    if any(after[n] is None for n in NAMES[2:]):
        return "unknown", r1, None, None
    if after["bodyL"][0] >= after["bodyR"][0] or after["edgeL"][0] >= after["edgeR"][0]:
        return "point-order-conflict", r1, None, None
    b1,b2,e1,e2 = (sub(sub(after[n], p),r1) for n,p in zip(NAMES[2:], BASE[2:]))
    if b1 != b2 or b1[1] != 0:
        return "other-pattern", r1, None, None
    left,right = sub(e1,b1),sub(e2,b1)
    t = b1[0]
    # The exact fixed templates intentionally do not estimate noise.
    if left == right == (0,0):
        label = ("view-only" if r1 != (0,0) else "none") if t == 0 else (
            "whole-drift" if abs(t) >= 3 else "below-template")
    elif all(q[0] == 0 for q in (left,right)) and (
         (left[1] > 0 and right[1] == 0) or (right[1] > 0 and left[1] == 0)):
        label = ("local-edge" if t == 0 else "mixed") if (
            max(left[1],right[1]) >= 3 and (t == 0 or abs(t) >= 3)) else "below-template"
    else:
        label = "other-pattern"
    return label, r1, (t,0), (left,right)


def svg(records):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="680" height="380" viewBox="0 0 680 380">',
           '<rect width="680" height="380" fill="white"/>']
    for i, case in enumerate(("view-shift", "surface-drift", "left-lift",
                              "combined", "missing-edge", "divergent-reference")):
        dx,dy = 25+(i%3)*225, 15+(i//3)*185
        out.append(f'<text x="{dx}" y="{dy+14}">{case}</text>')
        for n,(x,y) in zip(NAMES, BASE):
            xx,yy = dx+2*x,dy+125-2*y
            out.append(f'<circle cx="{xx}" cy="{yy}" r="4" fill="none" stroke="#485667"/>')
            q = records[case][n]
            if q is None:
                out.append(f'<text x="{xx-4}" y="{yy+20}" fill="#ad281a">?</text>')
            else:
                a,b = dx+2*q[0],dy+125-2*q[1]
                col = "#0d578b" if n.startswith("ref") else "#ae4b15"
                out.append(f'<line x1="{xx}" y1="{yy}" x2="{a}" y2="{b}" stroke="{col}"/>')
                out.append(f'<circle cx="{a}" cy="{b}" r="2.5" fill="{col}"/>')
        out.append(f'<text x="{dx}" y="{dy+152}" font-size="12">open: before; filled: after</text>')
    return "\n".join(out+["</svg>", ""])


def main():
    args = ArgumentParser()
    args.add_argument("--new-dir", type=Path)
    dest = args.parse_args().new_dir
    records, summary, data = {}, [], []
    for case, edits, expected in CASES:
        pts = records[case] = record(edits)
        actual, ref, drift, edge = classify(pts)
        if expected != actual:
            raise RuntimeError((case, expected, actual))
        summary.append((case,actual,ref,drift,edge))
        for n,p in zip(NAMES,BASE):
            x,y = pts[n] if pts[n] is not None else ("unknown","unknown")
            data.append((case,n,*p,x,y,pts[n] is not None))
    gold = {
        "view-shift": ((4,2), (0,0), ((0,0),(0,0))),
        "surface-drift": ((0,0), (4,0), ((0,0),(0,0))),
        "left-lift": ((0,0), (0,0), ((0,4),(0,0))),
        "combined": ((0,0), (4,0), ((0,4),(0,0))),
        "view-plus-lift": ((4,2), (0,0), ((0,4),(0,0))),
        "missing-edge": ((0,0), None, None),
    }
    for case, expected in gold.items():
        if classify(records[case])[1:] != expected:
            raise RuntimeError(case)
    report = [("case","status","view_shift","body_shift","edge_relative_LR")]
    report += [tuple("unknown" if v is None else v for v in row) for row in summary]
    csv.writer(sys.stdout, lineterminator="\n").writerows(report)
    if dest is not None:
        dest.mkdir()
        for name, rows in (
            ("classified.csv", report),
            ("observations.csv", [("case","point","before_t","before_n",
                                  "after_t","after_n","after_visible")]+data),
        ):
            with (dest/name).open("x", encoding="utf-8", newline="") as f:
                csv.writer(f, lineterminator="\n").writerows(rows)
        with (dest/"views.svg").open("x", encoding="utf-8") as f:
            f.write(svg(records))


if __name__ == "__main__":
    main()
