from itertools import product
import unittest
from model import dashboard,envelope,fixture

class Capacity(unittest.TestCase):
    def setUp(self):
        self.f=fixture()

    def test_reference(self):
        r=dashboard(self.f)
        self.assertEqual({k:(v["margin"],v["state"]) for k,v in r["rows"].items()},
                         {"cpu":([7,32],"fits-paper"),"memory":([-55,60],"undecided-paper"),
                          "storage":([-30,-10],"fails-paper"),"bus":(None,"unknown"),
                          "thermal":(None,"mis-scoped")})
        self.assertEqual(r["paper_verdict"],"fails-paper")
        self.assertEqual(r["board_gate"],"not-tested")

    def test_independent_endpoints(self):
        limits=[[a,b] for a in range(5) for b in range(a,5)]
        for s,d in product(limits,repeat=2):
            possible=[a-b for a in range(s[0],s[1]+1) for b in range(d[0],d[1]+1)]
            outcomes={x>=0 for x in possible}
            expected={frozenset([True]):"fits-paper",frozenset([False]):"fails-paper",
                      frozenset([True,False]):"undecided-paper"}[frozenset(outcomes)]
            self.assertEqual(envelope(s,d),([min(possible),max(possible)],expected))

    def test_gate_combinations(self):
        values=[([1,1],[2,2]),([0,2],[1,1]),([1,1],[1,1]),(None,[1,1])]
        seed=self.f["rows"][0]
        for i,j,k in product(range(len(values)),repeat=3):
            rows=[seed|dict(id=str(n),supply=values[v][0],demand=values[v][1])
                  for n,v in enumerate((i,j,k))]
            r=dashboard(self.f|dict(rows=rows))
            expected="fails-paper" if min(i,j,k)==0 else ("fits-paper" if i==j==k==2 else "undecided-paper")
            self.assertEqual((r["paper_verdict"],r["board_gate"]),(expected,"not-tested"))

    def test_scope_and_optional(self):
        seed=self.f["rows"][0]
        bad=self.f["rows"][2]|dict(required=False)
        r=dashboard(self.f|dict(rows=[seed,bad]))
        self.assertEqual(r["paper_verdict"],"fits-paper")
        self.assertEqual(dashboard(self.f|dict(rows=[seed|dict(context="wrong")]))["paper_verdict"],"undecided-paper")

    def test_zero_not_unknown(self):
        self.assertEqual(envelope([0,0],[0,0]),([0,0],"fits-paper"))
        self.assertEqual(envelope([0,0],None),(None,"unknown"))

    def test_bad_inputs(self):
        for vals in ([2,1],[-1,0],[False,1],[1]):
            with self.assertRaises(ValueError):
                envelope(vals,[1,1])
        with self.assertRaises(ValueError):
            dashboard(self.f|dict(rows=[self.f["rows"][0],self.f["rows"][0]]))
