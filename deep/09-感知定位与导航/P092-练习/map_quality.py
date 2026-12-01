"""Compare finite synthetic occupancy snapshots, not an online mapper."""
from dataclasses import dataclass
from fractions import Fraction
import sys
import unittest


ZONE = ("A",)*5+("B",)*5+("C",)*2
REF = (1,0,0,0,None,1,1,0,0,None,1,0)


@dataclass(frozen=True)
class Frame:
    identity: str
    tick: int
    revision: str
    estimate: tuple[int | None,...]
    clear: frozenset[int] = frozenset()
    direct_dynamic: frozenset[int] = frozenset()


F0 = Frame("f0",0,"same-grid",(1,1,None,1,1,0,1,0,None,None,None,None),
           direct_dynamic=frozenset({3}))
F1 = Frame("f1",1,"same-grid",(1,1,None,0,1,0,1,0,None,None,None,None),
           frozenset({1,3}))
F2 = Frame("f2",2,"same-grid",F1.estimate,frozenset({1,3}))


def metrics(frame):
    if (frame.revision != "same-grid" or len(frame.estimate) != len(REF)
        or any(v not in (None,0,1) for v in frame.estimate)):
        raise ValueError("wrong grid contract")
    rows = {}
    for zone in sorted(set(ZONE)):
        ids = [i for i,z in enumerate(ZONE) if z == zone]
        known = [i for i in ids if REF[i] is not None]
        pairs = [i for i in known if frame.estimate[i] is not None]
        tp, fp, tn, fn = (sum((REF[i],frame.estimate[i]) == p for i in pairs)
                          for p in ((1,1),(0,1),(0,0),(1,0)))
        rows[zone] = (len(known), len(pairs), (tp,fp,tn,fn),
                      Fraction(len(pairs),len(known)) if known else None,
                      Fraction(tp+tn,len(pairs)) if pairs else None,
                      sum(REF[i] is None and frame.estimate[i] is not None for i in ids))
    return rows


def history(frames):
    frames = tuple(frames)
    if (not frames or len({f.identity for f in frames}) != len(frames)
        or any(a.tick >= b.tick for a,b in zip(frames,frames[1:]))
        or any(f.revision != "same-grid" or (f.clear | f.direct_dynamic)-set(range(len(REF)))
               or f.clear & f.direct_dynamic for f in frames)):
        raise ValueError("incompatible independent teaching records")
    for f in frames:
        metrics(f)
    exposures = tuple((f.identity,i) for f in frames for i in sorted(f.direct_dynamic)
                      if REF[i]==0 and f.estimate[i]==1)
    last_two = frames[-2:]
    persistent = tuple(i for i,val in enumerate(REF) if val == 0 and len(last_two)==2
                       and all(i in f.clear and f.estimate[i]==1 for f in last_two))
    return exposures, persistent


class Test(unittest.TestCase):
    def test_independent_zonal_counts(self):
        self.assertEqual(metrics(F2), {
          "A":(4,3,(1,1,1,0),Fraction(3,4),Fraction(2,3),1),
          "B":(4,3,(1,0,1,1),Fraction(3,4),Fraction(2,3),0),
          "C":(2,0,(0,0,0,0),Fraction(0),None,0)})

    def test_equal_accuracy_hides_false_positive_vs_negative(self):
        a,b = metrics(F2)["A"],metrics(F2)["B"]
        self.assertEqual((a[3],a[4]),(b[3],b[4]))
        self.assertNotEqual(a[2],b[2])

    def test_transient_and_persistent_have_separate_evidence(self):
        self.assertEqual(history((F0,F1,F2)),((("f0",3),),(1,)))
        self.assertEqual(history((F0,F2)),((("f0",3),),()))

    def test_no_duplicates_or_other_grid(self):
        from dataclasses import replace
        for invalid in ((F0,F0,F2),(F1,F0),(replace(F2,revision="old"),)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                history(invalid)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for zone,row in metrics(F2).items():
            print(zone,row)
        print("dynamic_exposures, persistent_ghost_candidates", history((F0,F1,F2)))
    else:
        raise SystemExit("usage: map_quality.py [--test]")
