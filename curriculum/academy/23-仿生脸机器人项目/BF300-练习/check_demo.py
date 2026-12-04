"""Independent raw-to-report checker. Does not import lab."""
import csv
import hashlib
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path


def require(value, label):
    if not value:
        raise ValueError(label)


def validate(path):
    names = {"blind-input.csv", "reveal.csv", "gallery.csv", "replay.csv", "protocol.json", "scores.csv"}
    require({p.name for p in path.iterdir()} == names | {"SHA256SUMS"}, "inventory")
    expected_sum = "".join(f"{hashlib.sha256((path / name).read_bytes()).hexdigest()}  {name}\n"
                           for name in sorted(names))
    require((path / "SHA256SUMS").read_text() == expected_sum, "digests")
    protocol = json.loads((path / "protocol.json").read_text())
    require(protocol["origin"] == "synthetic-symbolic-only", "origin")
    require(set(protocol["splits"]["development"]) == {"D1", "D2"} and
            set(protocol["splits"]["holdout"]) == {"G1", "G2", "G3", "G4", "G5"}, "split")
    accepted = {"sync": {"-2", "-1", "0", "1", "2"}, "shape": {"-1", "0", "1"}, "style": {"-1", "0", "1"}}
    require(protocol["thresholds"] == {"sync": 2, "shape": 1, "style": 1}, "protocol")

    def rows(name):
        with (path / (name + ".csv")).open(newline="") as stream:
            return list(csv.DictReader(stream))

    roster = {f"H{i:02}": (group, kind) for i, (group, kind) in enumerate((
        ("G1", "audio-gap"), ("G1", "audio-gap"), ("G2", "audio-gap"), ("G2", "audio-gap"),
        ("G3", "occlusion"), ("G3", "occlusion"), ("G4", "plain"), ("G4", "plain"), ("G5", "plain")), 1)}
    blind = rows("blind-input")
    require(len(blind) == 18 and {(r["case"], r["side"]) for r in blind} ==
            {(case, side) for case in roster for side in "XY"}, "blind identity")
    require(all((r["group"], r["condition"]) == roster[r["case"]] and "lane" not in r for r in blind), "blind scope")
    reveal = rows("reveal")
    require(len(reveal) == 9 and {r["case"] for r in reveal} == set(roster), "reveal identity")
    require(all({r["baseline_side"], r["candidate_side"]} == {"X", "Y"} for r in reveal), "reveal assignment")
    names_by_pair = {(r["case"], r[lane + "_side"]): lane for r in reveal for lane in ("baseline", "candidate")}
    raw = {}
    for r in blind:
        lane = names_by_pair[r["case"], r["side"]]
        for axis, good in accepted.items():
            value = r[axis]
            state = "unknown" if not value else ("pass" if value in good else "fail")
            raw[r["case"], lane, axis] = (r["group"], r["condition"], value, state)
    require(len(raw) == 54, "raw inventory")
    require(raw["H02", "baseline", "sync"][2:] == ("4", "fail") and
            raw["H02", "candidate", "sync"][2:] == ("2", "pass") and
            raw["H03", "baseline", "sync"][2:] == ("-3", "fail") and
            raw["H03", "candidate", "sync"][2:] == ("-2", "pass") and
            raw["H07", "baseline", "sync"][2:] == ("2", "pass") and
            raw["H07", "candidate", "sync"][2:] == ("", "unknown"), "sync witness")
    require(tuple(raw["H05", lane, "shape"][2] for lane in ("baseline", "candidate")) == ("2", "3"), "shape witness")

    def evidence(table):
        result = {(r["case"], r["lane"], r["axis"]): (r["group"], r["condition"], r["value"], r["state"]) for r in table}
        require(len(result) == len(table), "duplicate evidence")
        return result

    require(evidence(rows("replay")) == raw, "replay")
    gallery = rows("gallery")
    required_gallery = {k: v for k, v in raw.items() if v[3] != "pass"}
    require(len(required_gallery) == 11 and evidence(gallery) == required_gallery, "gallery")
    for r in gallery:
        require(r["reason"] == {"fail": "outside-frozen-bound", "unknown": "missing-witness"}[r["state"]]
                and r["locator"] == "case:"+":".join(r[k] for k in ("case", "lane", "axis")), "locator")

    scores = rows("scores")
    expected = {("baseline", "sync"): (6,2,1), ("candidate", "sync"): (7,0,2),
                ("baseline", "shape"): (7,1,1), ("candidate", "shape"): (7,1,1),
                ("baseline", "style"): (8,1,0), ("candidate", "style"): (8,1,0)}
    require(len(scores) == 6 and {(r["lane"], r["axis"]) for r in scores} == set(expected), "scores keys")
    for r in scores:
        key = (r["lane"], r["axis"])
        cnt = Counter(values[-1] for parts, values in raw.items() if parts[1:] == key)
        p,f,u = [cnt[s] for s in ("pass", "fail", "unknown")]
        require((p,f,u) == expected[key] == tuple(int(r[k]) for k in ("pass", "fail", "unknown")), "scores counts")
        require(r["planned"] == "9" and
                tuple(Fraction(r[k]) for k in ("coverage", "conditional_pass", "pass_lower", "pass_upper")) ==
                (Fraction(p+f,9), Fraction(p,p+f), Fraction(p,9), Fraction(p+u,9)), "scores ratios")
    return raw


if __name__ == "__main__":
    validate(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("demo"))
    print("Verified: roster, protocol, blind/reveal, 54 replay rows, 11 gallery entries and 6 aggregates.")
