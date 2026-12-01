import unittest
from math import log
from fixtures import HOLDOUT
from thermal import identify_equally_spaced, replay, step


class ThermalTest(unittest.TestCase):
    def fit(self):
        return identify_equally_spaced(20,26,29,20,4,2)

    def test_independent_calibration(self):
        r,tau,c = self.fit()
        self.assertEqual(r,3)
        self.assertAlmostEqual(tau,2/log(2),12)
        self.assertAlmostEqual(c,2/(3*log(2)),12)

    def test_holdout_changing_ambient_and_duration(self):
        r,tau,_ = self.fit()
        out = replay(HOLDOUT,20,r,tau)
        self.assertEqual([t for t,*_ in out],[2,4,6,10,12])
        for (_,prediction,_,residual),reference in zip(out,[23,30.5,27.25,27.0625,23.03125]):
            self.assertAlmostEqual(prediction,reference,12)
            self.assertAlmostEqual(residual,0,12)

    def test_equal_work_unequal_final_temperature(self):
        r,tau,_ = self.fit()
        a = step(step(20,20,6,2,r,tau),20,0,2,r,tau)
        b = step(step(20,20,0,2,r,tau),20,6,2,r,tau)
        self.assertAlmostEqual(a,24.5,12)
        self.assertAlmostEqual(b,29,12)

    def test_holdout_drift_does_not_reset_recursion(self):
        r,tau,_ = self.fit()
        y = replay(HOLDOUT.replace(",23\n",",24\n"),20,r,tau)
        self.assertAlmostEqual(y[0][-1],-1,12)
        self.assertAlmostEqual(y[1][-1],0,12)

    def test_insufficient_step_and_inconsistent(self):
        for args in [(20,20,20,20,4,2), (20,25,30,20,4,2), (19,26,29,20,4,2)]:
            with self.assertRaises(ValueError):
                identify_equally_spaced(*args)

    def test_gap_negative_nonfinite(self):
        r,tau,_=self.fit()
        with self.assertRaises(ValueError):
            replay(HOLDOUT.replace("2,4,","3,4,"),20,r,tau)
        with self.assertRaises(ValueError):
            step(20,20,-1,2,r,tau)
        with self.assertRaises(ValueError):
            step(float('nan'),20,1,2,r,tau)
