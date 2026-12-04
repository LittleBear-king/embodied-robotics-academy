"""Offline integer samples only. No simulator, device or network."""
from dataclasses import dataclass, replace
import json
import sys
import unittest
from itertools import product, permutations

VERSION = "paper-duck-outcome-v1"
ENDS = {"target", "fall", "external_cut", "reset"}
FLAGS = {
    "target": (True, False),
    "fall": (True, False),
    "external_cut": (False, True),
}
@dataclass(frozen=True)
class Sample:
    episode: str
    step: int
    t_ms: int
    progress_mm: int
    clearance_mm: int
    end: str = "continue"
    terminated: bool = False
    truncated: bool = False
    version: str = VERSION

def row(ep, step, x, h, end="continue"):
    t, tr = FLAGS.get(end, (False, False))
    return Sample(ep, step, step * 20, x, h, end, t, tr)

def classify(ep, samples, n=4):
    """Integrity, experiment outcome and behavioral witness are separate."""
    indexed = {}
    for s in samples:
        if s.episode != ep or s.version != VERSION:
            return "unknown_identity"
        if type(s.step) is not int or not 0 <= s.step < n:
            return "unknown_slot"
        if s.step in indexed:
            return "unknown_duplicate"
        if any(type(x) is not int for x in (s.t_ms,s.progress_mm,s.clearance_mm)):
            return "unknown_quantity"
        if s.t_ms != s.step*20 or s.clearance_mm < 0:
            return "unknown_quantity"
        if type(s.terminated) is not bool or type(s.truncated) is not bool:
            return "unknown_flags"
        if s.end not in ENDS | {"continue"}:
            return "unknown_flags"
        if (s.terminated, s.truncated) != FLAGS.get(s.end,(False,False)):
            return "unknown_flags"
        indexed[s.step] = s
    if not indexed:
        return "unknown_gap"
    last = max(indexed)
    if len(indexed) != last + 1:
        return "unknown_gap"
    seq = [indexed[i] for i in range(last+1)]
    if any(s.end != "continue" for s in seq[:-1]) or seq[-1].end == "reset":
        return "unknown_boundary"
    x0 = seq[0].progress_mm
    tail = seq[-1]
    if any(s.clearance_mm < 40 for s in seq[:-1]):
        return "unknown_boundary"
    if tail.end == "target":
        if (len(seq) >= 2 and min(s.progress_mm-x0 for s in seq[-2:]) >= 60
                and min(s.clearance_mm for s in seq[-2:]) >= 40):
            return "success"
        return "unknown_witness"
    if tail.end == "fall":
        return "failure" if tail.clearance_mm < 40 else "unknown_witness"
    if tail.end == "external_cut":
        return "cut" if tail.clearance_mm >= 40 else "unknown_witness"
    return "unknown_gap"

NORMAL = [row("N",i,x,h,end) for i,(x,h,end) in enumerate(
    ((0,80,"continue"),(20,77,"continue"),(60,72,"continue"),(65,70,"target")))]
FALL = [row("F",i,x,h,end) for i,(x,h,end) in enumerate(
    ((0,80,"continue"),(50,59,"continue"),(73,33,"fall")))]
CUT = [row("C",i,x,h,end) for i,(x,h,end) in enumerate(
    ((0,80,"continue"),(20,62,"external_cut")))]
BROKEN = [replace(s,episode="G") for s in NORMAL if s.step != 1]

def report():
    results = {ep:classify(ep,x) for ep,x in
              (("N",NORMAL),("F",FALL),("C",CUT),("G",BROKEN))}
    return dict(contract=VERSION, units={"position":"mm","time":"ms"},
                outcomes=results, planned=4, resolved_task=2,
                resolved_success_fraction="1/2",
                all_planned_success_bounds=["1/4","3/4"])

class Verify(unittest.TestCase):
    def test_four_outcomes(self):
        self.assertEqual(report()["outcomes"],
                         {"N":"success","F":"failure","C":"cut","G":"unknown_gap"})
    def test_arrival_not_sequence(self):
        for rows in permutations(NORMAL):
            self.assertEqual(classify("N",rows),"success")
    def test_integrity_rejected(self):
        for sample in (replace(NORMAL[-1], episode="Z"),
                       replace(NORMAL[-1], version="v2"),
                       replace(NORMAL[-1], t_ms=59),
                       replace(NORMAL[-1], terminated=1),
                       replace(NORMAL[-1], truncated=True),
                       replace(NORMAL[-1], clearance_mm=True)):
            self.assertTrue(classify("N",NORMAL[:-1]+[sample]).startswith("unknown"))
        self.assertEqual(classify("N",NORMAL+[NORMAL[-1]]),"unknown_duplicate")
        self.assertEqual(classify("N",NORMAL[:-1]+[row("N",3,80,90,"reset")]),
                         "unknown_boundary")
    def test_witness_grid_independent(self):
        cases = 0
        for x2,x3,h3 in product(range(58,63),range(58,63),range(38,43)):
            data=NORMAL[:2]+[row("N",2,x2,70),row("N",3,x3,h3,"target")]
            expected=(x2 in (60,61,62) and x3 in (60,61,62) and h3 in (40,41,42))
            self.assertEqual(classify("N",data)=="success",expected)
            cases += 1
        self.assertEqual(cases,125)
    def test_no_compensating_progress(self):
        changed=FALL[:-1]+[row("F",2,200,33,"fall")]
        self.assertEqual(classify("F",changed),"failure")
        self.assertEqual(classify("F",FALL[:-1]+[row("F",2,73,40,"fall")]),
                         "unknown_witness")
    def test_no_early_fall_ignored(self):
        rows=NORMAL[:1]+[row("N",1,12,39)]+NORMAL[2:]
        self.assertEqual(classify("N",rows),"unknown_boundary")
        self.assertEqual(classify("N",NORMAL[:-1]),"unknown_gap")
        self.assertEqual(classify("C",CUT[:-1]+[row("C",1,20,39,"external_cut")]),
                         "unknown_witness")

if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main(verbosity=2)
