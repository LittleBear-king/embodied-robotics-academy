from itertools import permutations, product
import unittest

from model import load, replay

D = load()
E = D["events"]

class LedgerTests(unittest.TestCase):
    def test_baseline(self):
        for end, expected in [
            (0, (4,(),(),(),(),(),0,0)),
            (4, (1,("A","B"),(),(),("C",),(),1,0)),
            (8, (1,(),("A","B"),(),("C","D"),("B","A"),1,1)),
            (10, (4,(),(),("A","B"),("C","D"),("B","A"),1,1)),
            (13, (4,(),(),("A","B","E"),("C","D"),("B","A","E"),1,1)),
        ]:
            self.assertEqual(replay(4,E,end), expected)
            self.assertEqual(replay(4,E[::-1],end), expected)
        silent = [row for row in E if row[1] not in {"kick","notify"}]
        self.assertEqual(replay(4,silent,13), (4,(),(),("A","B","E"),("C","D"),("B","A","E"),0,0))

    def test_invalid(self):
        for rows in [
            [[0,"used","old",0]], [[0,"reclaim","A",0]], E+[[13,"offer","A",1]],
            E+[[13,"used","C",0]], E+[[13,"reclaim","A",0]],
            E+[[12,"notify","",0]], [[0,"offer","X",True]],
        ]:
            with self.assertRaises(ValueError):
                replay(4,rows,20)

    def test_capacity_grid(self):
        for cap, a, b, d, end in product(range(1,6),range(1,7),range(1,7),range(1,7),range(7)):
            rows = [[0,"offer","a",a],[1,"offer","b",b]]
            a_ok = a <= cap
            b_ok = b <= cap - (a if a_ok else 0)
            if a_ok:
                rows += [[2,"used","a",0],[4,"reclaim","a",0]]
            rows += [[3,"offer","d",d]]
            d_ok = d <= cap - (a if a_ok else 0) - (b if b_ok else 0)
            occupied = [cost for born, gone, yes, cost in (
                (0,4,a_ok,a), (1,7,b_ok,b), (3,7,d_ok,d)
            ) if yes and born < end <= gone]
            result = replay(cap,rows,end)
            self.assertEqual(result[0], cap-sum(occupied))
            self.assertEqual(result[4],tuple(name for name,born,yes in (
                ("a",0,a_ok),("b",1,b_ok),("d",3,d_ok)
            ) if born < end and not yes))

    def test_order(self):
        for prefix in permutations(E[:6]):
            self.assertEqual(replay(4,list(prefix)+E[6:],13),replay(4,E,13))

if __name__ == "__main__":
    unittest.main()
