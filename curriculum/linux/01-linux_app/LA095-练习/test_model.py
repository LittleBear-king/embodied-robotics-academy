import itertools
import unittest
from model import load, review


class LedgerTests(unittest.TestCase):
    def test_fixed(self):
        d = load()
        row = d["baseline"]
        a = review(d["contract"], row)
        b = review(d["contract"], row[:-1] + [[7, "release", "a"]])
        self.assertEqual(a["claimed"], b["claimed"])
        self.assertEqual((a["peak"], b["peak"]), (2,2))
        self.assertEqual((a["verdict"], a["pending"], a["failed"]), ("paper-balanced", [], []))
        self.assertEqual((b["verdict"], b["pending"], b["failed"]), ("reject", ["b"], ["4:unowned-release"]))

    def test_matrix(self):
        choices = tuple(itertools.product(("admit","refuse","release"), ("x","y")))
        for cap, seq in itertools.product((1,2), itertools.product(choices, repeat=5)):
            state = {"x":"N", "y":"N"}
            ops = {"admit": {"N":"W"}, "refuse": {"N":"F"}, "release": {"W":"D"}}
            hi, errors, done = 0, [], []
            for i, (op, key) in enumerate(seq):
                if state[key] not in ops[op]:
                    errors.append(f"{i}:" + ("unowned-release" if op == "release" else "duplicate-decision"))
                    continue
                if op == "admit" and list(state.values()).count("W") >= cap:
                    errors.append(f"{i}:capacity")
                    continue
                state[key] = ops[op][state[key]]
                hi = max(hi, list(state.values()).count("W"))
                if op == "release":
                    done.append(key)
            expected = {
                "verdict":"reject" if errors else "paper-balanced" if set(state.values()) <= {"D","F"} else "hold",
                "claimed":dict((op, sum(x == op for x,_ in seq)) for op in ops),
                "peak": hi, "pending": [k for k,v in state.items() if v == "W"],
                "released": done, "undecided": [k for k,v in state.items() if v == "N"],
                "failed": errors,
            }
            self.assertEqual(review({"round":7,"keys":["x","y"],"capacity":cap}, [[7,*step] for step in seq]), expected)

    def test_scope_and_prefix(self):
        d = load()
        c, base = d["contract"], d["baseline"]
        for wrong in ([6,"release","a"],[7,"release","other"],[7,"other","a"]):
            self.assertEqual(review(c, base+[wrong]), {"verdict":"wrong-scope"})
        r = review(c, base[:2])
        self.assertEqual((r["verdict"], r["undecided"], r["pending"]), ("hold", ["c"], ["a","b"]))
