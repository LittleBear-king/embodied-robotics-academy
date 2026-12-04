from itertools import product
import unittest
from model import load, replay


class Cases(unittest.TestCase):
    def test_fixed(self):
        for f in load():
            with self.subTest(case=f["name"]):
                r=replay(f)
                self.assertEqual([[v["catalog"],v["index"],d,a]
                                  for _,_,v,d,a,_ in r["trace"]],f["expected"])
                if "rejected" in f:
                    self.assertEqual([x[-1] for x in r["trace"]],f["rejected"])
                self.assertEqual(r["end"],f.get("end",f["expected"][-1][-1]))

    def test_independent_grid(self):
        states = ["ready","not-ready","unknown"]
        for combo in product(states,repeat=6):
            pairs = [combo[i:i+2] for i in (0,2,4)]
            first = next((i for i,p in enumerate(pairs) if p==("ready","ready")),None)
            batches = [[[k,"v2",i+1,0,v] for k,v in zip(("catalog","index"),p) if v!="unknown"]
                       for i,p in enumerate(pairs)]
            got = replay(dict(version="v2",probes=batches))
            self.assertEqual((got["end"],len(got["trace"])),
                             ("admit",first+1) if first is not None else ("exhausted",3))
            expected = {"ready":2, "not-ready":-10, "unknown":0}
            for pair, row in zip(pairs,got["trace"]):
                score = sum(expected[v] for v in pair)
                self.assertEqual(row[3],"different" if score<0 else "equal" if score==4 else "unknown")

    def test_virtual_time(self):
        r=replay(load()[2])
        self.assertEqual([(x[0],x[1]) for x in r["trace"]],[(1,0),(2,2),(3,5)])


if __name__ == "__main__":
    unittest.main()
