"""Synthetic rectangular segments: mA, us, uF, milliohm, uV."""
from fractions import Fraction as F
import unittest

def replay(c, esr, ceiling, segments):
    if any(type(x) is not int or x < 0 for x in (c,esr,ceiling)) or c == 0:
        raise ValueError("invalid model")
    if not segments: return "NO_WINDOW", (), None
    q = 0
    points = []
    for duration, load, supply in segments:
        if any(type(x) is not int or x < 0 for x in (duration,load,supply)) or not duration:
            raise ValueError("invalid segment")
        i = load-supply
        start = F(q*1000,c)+i*esr
        q += i*duration
        end = F(q*1000,c)+i*esr
        points.append((start,end))
    max_drop=max(0,max(max(pair) for pair in points))
    settled = (q == 0 and segments[-1][1]==segments[-1][2])
    return ("DROP_OVER" if max_drop > ceiling else
            "RECOVERED" if settled else "RECOVERY_UNPROVEN", tuple(points), max_drop)

class Tests(unittest.TestCase):
    def test_normal(self):
        wave=[(100,100,0),(100,100,150),(100,100,150),(30,100,100)]
        want=((2000,102000),(99000,49000),(49000,-1000),(0,0))
        self.assertEqual(replay(100,20,102000,wave),("RECOVERED",want,102000))
        self.assertEqual(replay(100,20,101999,wave)[0],"DROP_OVER")
        self.assertEqual(replay(100,20,102001,wave)[0],"RECOVERED")
    def test_short_and_incomplete(self):
        self.assertEqual(replay(100,20,5000,[(1,100,0),(1,0,0)]),
                         ("RECOVERY_UNPROVEN",((2000,3000),(1000,1000)),3000))
        self.assertEqual(replay(100,20,5000,[(1,100,0),(1,100,200)])[0],
                         "RECOVERY_UNPROVEN")
        self.assertEqual(replay(100,20,5000,[]),("NO_WINDOW",(),None))
    def test_exact_and_invalid(self):
        self.assertEqual(replay(3,0,334,[(1,1,0)])[2],F(1000,3))
        for args in [(0,0,0,[(1,1,0)]),(100,0,0,[(0,1,0)]),
                     (100,0,0,[(True,1,0)]),(100,0,0,[(1,-1,0)])]:
            with self.assertRaises(ValueError): replay(*args)

if __name__=="__main__":
    unittest.main()
