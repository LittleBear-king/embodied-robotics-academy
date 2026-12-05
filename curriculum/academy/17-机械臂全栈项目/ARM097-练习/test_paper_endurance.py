from fractions import Fraction as F
from itertools import product
import unittest
from paper_endurance import COHORT,FIX,WALL,km,landmark,ledger

class Review(unittest.TestCase):
    def test_named(self):
        self.assertEqual(ledger(60,WALL,FIX),
                         ({"run":41,"restore":9,"pause":6,"unknown":4},2,3,(F(41,54),F(45,54))))
        self.assertEqual(km(COHORT),[(2,5,1,0,F(4,5)),(3,4,0,1,F(4,5)),
                                     (4,3,1,1,F(8,15)),(6,1,0,1,F(8,15))])
        self.assertEqual(landmark(COHORT,4),(F(2,5),F(3,5)))
        self.assertEqual([sum(next(s for a,b,s in WALL if a<=i<b)==label for i in range(60))
                          for label in ("run","restore","pause","unknown")],[41,9,6,4])
    def test_risks_and_worlds(self):
        pool=tuple(product(range(1,5),("event","censor")))
        for rows in product(pool,repeat=3):
            for time,r,d,c,p in km(rows):
                self.assertEqual(r,sum(t>=time for t,k in rows))
                self.assertEqual(d,rows.count((time,"event")))
                self.assertEqual(c,rows.count((time,"censor")))
                expect=F(1)
                for s in {t for t,k in rows if t<=time and k=="event"}:
                    risk=sum(t>=s for t,k in rows)
                    expect*=1-F(rows.count((s,"event")),risk)
                self.assertEqual(p,expect)
            choices=[(t,) if k=="event" else range(t+1,7) for t,k in rows]
            for h in range(6):
                worlds=[sum(T>h for T in w) for w in product(*choices)]
                self.assertEqual(landmark(rows,h),(F(min(worlds),3),F(max(worlds),3)))
    def test_invalid(self):
        for seq,fix in ((WALL[1:],FIX),(WALL+(WALL[-1],),FIX),
                        (WALL,FIX[:-1]),(WALL,FIX+(FIX[0],)),
                        (WALL,(("one",8,(11,),11),FIX[1]))):
            with self.assertRaises(ValueError): ledger(60,seq,fix)
        for rows in ((),((0,"censor"),),((4,"unknown"),)):
            with self.assertRaises(ValueError): km(rows)
        self.assertIsNone(ledger(1,((0,1,"pause"),))[3])
