"""Independent finite-grid checks and witnessed CSV check."""
import csv
import sys
import unittest
from pathlib import Path

from lab import Slot, run

EXPECTED = {
    "nominal": (32, "ok", "3"),
    "silent": (35, "silent", "2"),
    "late": (35, "late", "2"),
    "bad": (35, "invalid", "2"),
    "boundary": (35, "ok", "3"),
}


def verify_csv(path):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 15:
        raise ValueError("expected 15 fixed rows")
    for scene, (finish, middle, accepted) in EXPECTED.items():
        part = [r for r in rows if r["scene"] == scene]
        if [r["node"] for r in part] != ["chalk-A", "chalk-B", "chalk-C"]:
            raise ValueError("identity/order mismatch")
        if (int(part[-1]["release"]),part[1]["outcome"],
             str(sum(bool(r["adopted"]) for r in part))) != (finish,middle,accepted):
            raise ValueError("fixed replay mismatch")
        if [(r["release"], next_r["start"]) for r, next_r in zip(part, part[1:])] != [
            (part[0]["release"],part[0]["release"]), (part[1]["release"],part[1]["release"])]:
            raise ValueError("overlap or missing release")
    late = next(r for r in rows if r["scene"] == "late" and r["node"] == "chalk-B")
    if (late["cutoff"],late["last"],late["adopted"]) != ("25","26",""):
        raise ValueError("invented adoption")
    normal = [r for r in rows if r["scene"] == "nominal"]
    if [r["adopted"] for r in normal] != ["9","22","31"]:
        raise ValueError("expected known endpoints")


class Checks(unittest.TestCase):
    def test_frozen_export(self):
        verify_csv(Path(__file__).with_name("demo.csv"))

    def test_independent_grid(self):
        for delay in range(5):
            for budget in range(delay, 7):
                for duration in range(1, 5):
                    for start in [None, *range(9)]:
                        for valid in (False, True):
                            row, = run((Slot("n",3,delay,duration,budget,2,start,valid),))
                            allowed_starts = set(range(delay,budget-duration+1))
                            expected = start in allowed_starts and valid
                            self.assertEqual(row[7] == "ok",expected)
                            cutoff = 3 + budget
                            self.assertEqual(row[8], 3+start+duration if expected else cutoff)
                            self.assertEqual(row[9], row[8]+2)
                            self.assertEqual(row[10], row[8] if expected else None)

    def test_rejections(self):
        for s in (Slot("x",1,2,1,1,0,None),Slot("x",1,0,1,2,0,-1),
                  Slot("x",0,0,1,2,0,None), Slot("x",1,0,0,2,0,None)):
            with self.assertRaises(ValueError):
                run((s,))
        row, = run((Slot("x",2,3,4,9,1,2),))
        self.assertEqual((row[7],row[9],row[10]),("too-early",12,None))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        verify_csv(Path(sys.argv[1]))
        print("BF022 synthetic receipt: 15 rows")
    else:
        unittest.main()
