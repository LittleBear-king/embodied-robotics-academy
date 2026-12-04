"""Synthetic rectangular pulse, analytic first-order front end."""
from math import exp, expm1
import unittest

def replay(width, period, phase, tau, trigger, count):
    if any(type(n) is not int for n in (width,period,phase,tau,count)):
        raise ValueError("integer time grid")
    if width<=0 or period<=0 or not 0<=phase<period or tau<0 or count<1:
        raise ValueError("invalid timing")
    if type(trigger) not in (int,float) or not 0 < trigger <= 1:
        raise ValueError("invalid normalized trigger")
    times=tuple(phase+i*period for i in range(count))
    if tau:
        peak=-expm1(-width/tau)
        values=tuple(-expm1(-t/tau) if t<width else peak*exp(-(t-width)/tau)
                     for t in times)
    else:
        peak=1
        values=tuple(int(t<width) for t in times)
    return {"times":times,"samples":values,"analog_peak":peak,
            "sample_peak":max(values),"ideal_hits":sum(t<width for t in times),
            "trigger_hits":sum(v>=trigger for v in values)}

class Cases(unittest.TestCase):
    def test_narrow_and_boundary(self):
        self.assertEqual(replay(2,10,1,0,1,3)["ideal_hits"],1)
        self.assertEqual(replay(2,10,2,0,1,3)["ideal_hits"],0)
        self.assertEqual(replay(10,10,9,0,1,3)["ideal_hits"],1)
        self.assertEqual(replay(2,10,0,0,1,3)["trigger_hits"],1)
    def test_filtered_peak_and_trigger(self):
        a=replay(2,10,1,10,.5,3)
        self.assertAlmostEqual(a["analog_peak"],1-exp(-.2))
        self.assertEqual(a["ideal_hits"],1)
        self.assertEqual(a["trigger_hits"],0)
        b=replay(2,10,3,10,.1,3)
        self.assertEqual(b["ideal_hits"],0)
        self.assertGreater(b["trigger_hits"],0)
        self.assertLess(b["sample_peak"],b["analog_peak"])
    def test_shape_and_invalid(self):
        self.assertAlmostEqual(replay(2,10,2,10,.1,3)["sample_peak"],1-exp(-.2))
        for x in [(0,10,0,1,.5,2),(2,10,10,1,.5,3),(2,10,0,1,0,3),
                  (2,10,0,True,.5,3),(2,10,0,1,.5,0)]:
            with self.assertRaises(ValueError): replay(*x)
if __name__=="__main__":
    unittest.main()
