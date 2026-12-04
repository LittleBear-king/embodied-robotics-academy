import itertools
import unittest
from model import load, replay


class Checks(unittest.TestCase):
    def test_fixed(self):
        for case in load():
            with self.subTest(case=case["name"]):
                out = replay(case["rows"])
                self.assertEqual([[t,*rest] for t, tag, *rest in out if tag=="tick"],case["ticks"])
                if "samples" in case:
                    self.assertEqual([r[2] for r in out if r[1]=="sample"],case["samples"])

    def test_virtual_schedules(self):
        for flags in itertools.product((0,1), repeat=10):
            rows = [[0,"wish",1,"shown"]]
            sample_times, wanted = [], []
            # Reference schedule: compute request history from qualified sample times.
            for t, flag in enumerate(flags):
                if flag:
                    rows.append([t,"sample",1,t,"hidden"])
                    sample_times.append(t)
                rows.append([t,"tick"])
                due = (wanted[-1]+len(wanted)) if wanted else 0
                covered = bool(set(sample_times).intersection(range(max(0,t-2),t+1)))
                if covered and len(wanted)<3 and t>=due:
                    wanted.append(t)
            self.assertEqual([r[0] for r in replay(rows) if r[1]=="tick" and r[3]=="ask"], wanted)

    def test_invalid(self):
        for rows in ([[1,"tick"],[0,"tick"]], [[0,"sample",1,1,"shown"]],
                     [[0,"wish",1,"shown"],[1,"wish",1,"hidden"]],
                     [[0,"wish",2,"shown"],[1,"wish",1,"shown"]]):
            with self.assertRaises(ValueError):
                replay(rows)


if __name__ == "__main__":
    unittest.main()
