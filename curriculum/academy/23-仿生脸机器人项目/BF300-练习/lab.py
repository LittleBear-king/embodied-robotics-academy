"""Fictional release, no hardware, media, live service or external data."""
import argparse
import csv
import hashlib
import io
import json
from fractions import Fraction
from pathlib import Path

AXES = ("sync", "shape", "style")
LIMIT = dict(zip(AXES, (2, 1, 1)))
SPECS = (
    ("H01", "G1", "audio-gap", (0, 1, 0), (0, 1, 0)),
    ("H02", "G1", "audio-gap", (4, 0, 0), (2, 0, 0)),
    ("H03", "G2", "audio-gap", (-3, 1, 0), (-2, 1, 0)),
    ("H04", "G2", "audio-gap", (None, 0, 0), (None, 0, 0)),
    ("H05", "G3", "occlusion", (1, 2, 0), (1, 3, 0)),
    ("H06", "G3", "occlusion", (2, None, 0), (2, None, 0)),
    ("H07", "G4", "plain", (2, 1, 1), (None, 1, 1)),
    ("H08", "G4", "plain", (0, 0, 2), (0, 0, 2)),
    ("H09", "G5", "plain", (1, 1, 0), (1, 1, 0)),
)
SCOPE = {
    "origin": "synthetic-symbolic-only",
    "scope": "nine fictional holdout cases; no real people, audio, video or device",
    "thresholds": LIMIT,
    "splits": {"development": ["D1", "D2"], "holdout": ["G1", "G2", "G3", "G4", "G5"]},
    "next_hypothesis": {
        "version": "FUTURE-1, not evaluated",
        "design": "new unseen groups; freeze IDs before viewing; pair all planned cases",
        "primary": "at least two fewer known sync failures on common audio-gap cases",
        "guards": "absolute known sync count no lower; no baseline-known sync lost; no new known shape/style failures; invariant case identities",
        "unknown_rule": "missing or conflicting protocol/identity blocks conclusion",
    },
}


def render(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def csv_bytes(head, rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(head)
    writer.writerows(rows)
    return out.getvalue().encode()


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def status(axis, value):
    return "unknown" if value is None else ("pass" if abs(value) <= LIMIT[axis] else "fail")


def evaluate(specs, scope, expected=SPECS):
    ids = [(rid, group, kind) for rid, group, kind, _, _ in specs]
    declared = [(rid, group, kind) for rid, group, kind, _, _ in expected]
    if len(set(rid for rid, _, _ in ids)) != len(ids) or set(ids) != set(declared):
        raise ValueError("roster mismatch")
    splits = scope["splits"]
    dev, hold = map(set, (splits["development"], splits["holdout"]))
    if dev & hold or hold != {group for _, group, _ in ids}:
        raise ValueError("split mismatch")
    if scope["thresholds"] != LIMIT or scope["origin"] != SCOPE["origin"]:
        raise ValueError("protocol mismatch")
    records, gallery = [], []
    for rid, group, kind, a, b in sorted(specs):
        for lane, values in zip(("baseline", "candidate"), (a, b)):
            if len(values) != len(AXES) or any(value is not None and type(value) is not int for value in values):
                raise ValueError("evidence type mismatch")
            for axis, value in zip(AXES, values):
                state = status(axis, value)
                row = (rid, group, kind, lane, axis, value, state)
                records.append(row)
                if state != "pass":
                    reason = "missing-witness" if value is None else "outside-frozen-bound"
                    gallery.append((*row, reason, f"case:{rid}:{lane}:{axis}"))
    scores = []
    n = len(specs)
    for lane in ("baseline", "candidate"):
        for axis in AXES:
            states = [r[-1] for r in records if r[3:5] == (lane, axis)]
            p, f, u = [states.count(v) for v in ("pass", "fail", "unknown")]
            ratio = lambda a, b: str(Fraction(a, b)) if b else ""
            scores.append((lane, axis, n, p, f, u, ratio(p+f,n), ratio(p,p+f), ratio(p,n), ratio(p+u,n)))
    return records, gallery, scores


def build():
    records, gallery, scores = evaluate(SPECS, SCOPE)
    cols = ("case", "group", "condition", "lane", "axis", "value", "state")
    payloads = {
        "protocol.json": render(SCOPE),
        "scores.csv": csv_bytes(("lane", "axis", "planned", "pass", "fail", "unknown", "coverage", "conditional_pass", "pass_lower", "pass_upper"), scores),
        "replay.csv": csv_bytes(cols, records),
        "gallery.csv": csv_bytes((*cols, "reason", "locator"), gallery),
        "blind-input.csv": csv_bytes(("case", "group", "condition", "side", *AXES), (
            (rid, group, kind, side, *values)
            for i, (rid, group, kind, base, cand) in enumerate(SPECS)
            for side, values in zip(("X", "Y"), (base, cand) if i % 2 == 0 else (cand, base))
        )),
        "reveal.csv": csv_bytes(("case", "baseline_side", "candidate_side"),
                                ((rid, "YX"[i % 2 == 0], "XY"[i % 2 == 0])
                                 for i, (rid, *_rest) in enumerate(SPECS))),
    }
    payloads["SHA256SUMS"] = "".join(f"{digest(blob)}  {name}\n" for name, blob in sorted(payloads.items())).encode()
    return payloads


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir", type=Path)
    args = p.parse_args()
    payloads = build()
    if args.new_dir:
        args.new_dir.mkdir(exist_ok=False)
        for name, blob in payloads.items():
            (args.new_dir / name).write_bytes(blob)
    count = lambda name: payloads[name].count(b"\n") - 1
    print(f"BF300: {count('blind-input.csv') // 2} synthetic cases, {count('replay.csv')} axis rows, {count('gallery.csv')} failure/unknown entries; NOT CERTIFICATION")


if __name__ == "__main__":
    main()
