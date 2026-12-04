from itertools import product
import unittest
from model import load, replay


class Checks(unittest.TestCase):
    def test_examples(self):
        for fixture in load():
            with self.subTest(case=fixture["name"]):
                r = replay(fixture)
                self.assertEqual([r["end"],[x["result"] for x in r["trace"]],
                                  r["writes"],list(r["trace"][-1]["after"])],fixture["expected"])

    def test_schedule_grid(self):
        colors = ["blue","green","amber"]
        events = [[], *[[[tag,v]] for tag in ("wish","view") for v in colors],
                  *[[["view",a],["wish",w]] for w,a in product(colors,repeat=2)]]
        for base in product(colors, repeat=2):
            for first, second in product(events,repeat=2):
                rounds = [first,second,[]]
                idx = next(i for i,batch in enumerate(rounds) if not batch)
                used = sum(rounds[:idx], [])
                w = ([base[0]] + [v for k,v in used if k=="wish"])[-1]
                a = ([base[1]] + [v for k,v in used if k=="view"])[-1]
                wi = 1 + sum(k=="wish" for k,_ in used)
                ai = 1 + sum(k=="view" for k,_ in used)
                expected = [] if w==a else [[idx+1,w,wi,ai]]
                got = replay(dict(initial=base,rounds=rounds))
                self.assertEqual(got["writes"],expected)
                self.assertEqual(len(got["trace"]),idx+1)
                self.assertEqual(got["trace"][-1]["after"],(wi,w,ai+(w!=a),w))

    def test_one_sided_guards(self):
        fixtures = {c["name"]:c for c in load()}
        self.assertEqual(replay(fixtures["target-only"],("view",))["writes"],[[1,"blue",1,1]])
        self.assertEqual(replay(fixtures["view-only"],("wish",))["writes"],[[1,"blue",1,1]])
        self.assertEqual(replay(fixtures["stale-quiet"],())["end"],"equal")
        self.assertEqual(replay(fixtures["both-back"],())["writes"],[[1,"blue",1,1]])


if __name__ == "__main__":
    unittest.main()
