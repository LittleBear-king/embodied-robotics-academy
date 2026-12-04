import unittest
from itertools import product
from model import evaluate,fixture

class TestLoop(unittest.TestCase):
    def test_fixed(self):
        f=fixture()
        a=evaluate(**dict(f,end=11))
        self.assertEqual(a["missing"],["ready-debt","original-terminal","freeze"])
        self.assertEqual(a["adoption"],"unproved")
        b=evaluate(**f)
        self.assertEqual((b["verdict"],b["served"],b["ticks"],b["adoption"],b["foreign"]),
                         ("reject",{"cold":2,"hot":10},2,"late",1))
        rows=[r[:] for r in f["events"]]
        rows[8][0]=6
        self.assertEqual(evaluate(**dict(f,events=sorted(rows)))["verdict"],"accept")
        with self.assertRaises(ValueError):
            evaluate(**dict(f,events=f["events"][::-1]))

    def test_grid(self):
        for when,obs,deadline,bits in product((4,5,6,7),range(11),range(10),range(8)):
            rows=[[0,"r","ready","cold"],[1,"r","submit","job"],[2,"r","timer",3],
                  [3,"r","cancel","job"],[when,"r","serve","cold"],
                  [8,"r","complete","job"],[9,"r","freeze",None]]
            rows=[r for i,r in enumerate(rows) if not (i in (2,3,5) and (bits & (1 << (2,3,5).index(i))))]
            got=evaluate("r",deadline,obs,rows)
            late=when<obs and when>4
            full=obs>=10 and bits==0
            self.assertEqual(got["verdict"],"reject" if late else "accept" if full else "hold")
            self.assertEqual(got["adoption"],"unproved" if obs<=8 or bits&4 else "in-window" if deadline>8 else "late")

    def test_other_cases(self):
        self.assertEqual(evaluate("r",4,8,[[1,"r","serve","cold"]])["issues"],["service-without-ready"])
        self.assertEqual(evaluate("r",4,8,[[1,"r","freeze",None],[2,"r","timer",1]])["issues"],["post-freeze"])
        self.assertEqual(evaluate("r",4,8,[[0,"r","ready","a"],[1,"r","ready","a"],[4,"r","serve","a"]])["served"],{"a":4})
