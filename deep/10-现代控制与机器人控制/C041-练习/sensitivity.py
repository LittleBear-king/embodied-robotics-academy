"""Synthetic continuous unity-feedback transfer paths, standard library only."""
from math import isclose, log, sqrt
import unittest


def paths(w,k=3):
    s=1j*w
    p=1/(1+s)**2
    l=p*k
    S=1/(1+l)
    T=l/(1+l)
    return {"reference":T, "output_disturbance":S, "measurement_noise":-T,
            "input_disturbance":p*S,"noise_to_u":-k*S}


def pde_phasor(w,k=3,*,r=0,do=0,di=0,n=0):
    """Independent: eliminate u in z''+2z'+z=u+di, y=z+do."""
    z=(k*r-k*do-k*n+di)/(1-w*w+k+2j*w)
    y=z+do
    u=k*(r-y-n)
    return y,u


def log_integral(k,steps=20000,cap=400):
    h=cap/steps
    return h*sum(log(abs(paths((i+0.5)*h,k)["output_disturbance"])) for i in range(steps))


def first_order_s(w,k=3):
    return (1+1j*w)/(1+k+1j*w)


class Checks(unittest.TestCase):
    def complex_close(self,a,b):
        self.assertLess(abs(a-b),2e-12)

    def test_three_paths_at_extremes_and_midband(self):
        for w in (0,0.1,1,2,10,100):
            q=paths(w)
            self.complex_close(q["reference"]+q["output_disturbance"],1)
            self.complex_close(q["reference"]+q["measurement_noise"],0)
            self.complex_close(pde_phasor(w,r=1)[0],q["reference"])
            self.complex_close(pde_phasor(w,do=1)[0],q["output_disturbance"])
            self.complex_close(pde_phasor(w,n=1)[0],q["measurement_noise"])

    def test_disturbance_location_and_sensor_readback_not_interchangeable(self):
        w=2
        q=paths(w)
        self.complex_close(pde_phasor(w,di=1)[0],q["input_disturbance"])
        y,u=pde_phasor(w,n=1)
        self.complex_close(u,q["noise_to_u"])
        self.complex_close(y+1,q["output_disturbance"])
        self.assertFalse(isclose(abs(q["input_disturbance"]),abs(q["output_disturbance"])))

    def test_exact_amplification_and_complex_identity(self):
        q=paths(2)
        self.complex_close(q["output_disturbance"],1+.75j)
        self.complex_close(q["reference"],-.75j)
        self.assertAlmostEqual(abs(q["output_disturbance"]),1.25)
        self.assertAlmostEqual(abs(q["output_disturbance"])+abs(q["reference"]),2)
        self.assertLess(abs(paths(0)["output_disturbance"]),
                        abs(paths(0,1)["output_disturbance"]))
        self.assertGreater(abs(q["output_disturbance"]),
                           abs(paths(2,1)["output_disturbance"]))

    def test_boundary_and_tail(self):
        self.assertAlmostEqual(abs(paths(sqrt(2.5))["output_disturbance"]),1)
        self.assertGreater(abs(paths(5)["output_disturbance"]),1)
        self.assertLess(abs(paths(100)["reference"]),0.001)
        self.assertGreater(abs(paths(100)["noise_to_u"]),2.9)

    def test_finite_integral_and_relative_degree_counterexample(self):
        self.assertAlmostEqual(log_integral(3),-3/400,places=5)
        for w in (0,.1,1,10,100):
            self.assertLess(abs(first_order_s(w)),1)


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        for w in (0,1,sqrt(2.5),2,5,100):
            q=paths(w)
            print("w",w,"r",q["reference"],"do",q["output_disturbance"],"n",q["measurement_noise"],
                  "S+T",q["reference"]+q["output_disturbance"])
        print("finite signed log integral to 400", log_integral(3))
    else:
        unittest.main()
