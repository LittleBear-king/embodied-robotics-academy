from itertools import product
import unittest
from model import load,replay


class Checks(unittest.TestCase):
    def test_fixed(self):
        for f in load():
            with self.subTest(case=f["name"]):
                r=replay(f)
                self.assertEqual([r["end"],r["created"],[x[2] for x in r["trace"]]],f["expected"])
                self.assertTrue(all(row in r["registry"] for row in f.get("initial",[])))

    def test_paper_grid(self):
        demo=load()
        for start, seq in product(range(4),product(("plain","unknown","contended"),repeat=3)):
            initial=demo[[0,1,2,3][start]].get("initial",[])
            first=next((i for i,x in enumerate(seq) if x!="unknown"),None)
            read_at=lambda i: next((j for j in range(i,len(seq)) if seq[j]!="unknown"),None)
            will_hold=start==3
            n=first+1 if first is not None else 3
            if first is None:
                expected="exhausted"
            elif start==1:
                expected="matched"
            elif start==3:
                expected="blocked"
            elif seq[first]=="plain":
                expected="claimed"
            else:
                will_hold=True
                n2=read_at(first+1)
                n=n2+1 if n2 is not None else 3
                expected="blocked" if n2 is not None else "exhausted"
            r=replay(dict(initial=initial,tries=seq))
            self.assertEqual((r["end"],len(r["trace"]),r["created"]),(expected,n,int(expected=="claimed")))
            if will_hold:
                self.assertIn(["hall","caption","other",2,"id-02"],r["registry"])

    def test_no_stale_absence_as_permission(self):
        race=replay(load()[6])
        self.assertEqual([r[:3] for r in race["trace"]],[[0,"different","retry"],[2,"different","blocked"]])
        self.assertEqual(race["registry"],[["hall","caption","other",2,"id-02"]])


if __name__=="__main__":
    unittest.main()
