"""Synthetic mechanical energy ledger; no interfaces to external devices."""
import math
import unittest


def energy(q, w, m=1.2, k=2.0):
    return (k*q*q+m*w*w)/2


def advance(q, w, u, h, m=1.2, k=2.0, d=.4):
    midpoint_w = (m*w+h*(u-k*q)/2)/(m+h*d/2+h*h*k/4)
    return q+h*midpoint_w, 2*midpoint_w-w


def ledger(schedule, x=(0.,0.), h=.01, d=.4, sign=1.):
    q,w=x
    e0=energy(q,w)
    supply=loss=gross=0.
    for n,u in schedule:
        for _ in range(n):
            qq,ww=advance(q,w,u,h,d=d)
            common=(w+ww)/2
            work=h*u*common
            supply+=sign*work
            gross+=abs(work)
            loss+=h*d*common**2
            q,w=qq,ww
            yield supply,loss,energy(q,w)-e0,gross,q,w


SCHEDULE=((90,1.),(110,-1.4),(120,0.),(80,.5))


class Checks(unittest.TestCase):
    def test_balance_and_prefix_inequality(self):
        for supply,loss,delta,gross,_,_ in ledger(SCHEDULE):
            self.assertGreaterEqual(loss,0)
            self.assertGreaterEqual(gross,abs(supply)-1e-14)
            self.assertLessEqual(delta,supply+1e-12)
            self.assertAlmostEqual(delta+loss,supply,places=12)

    def test_negative_return_of_preloaded_energy(self):
        rows=list(ledger(((30,-.3),),x=(0.,1.)))
        supply,loss,delta,_,_,_=rows[-1]
        self.assertLess(supply,0.)
        self.assertLess(delta,supply)
        self.assertGreater(loss,0.)
        self.assertGreaterEqual(supply,-energy(0.,1.))

    def test_wrong_flow_sign_is_detected(self):
        wrong=list(ledger(((90,1.),),sign=-1.))
        supply,loss,delta,_,_,_=wrong[-1]
        self.assertLess(supply,0.)
        self.assertGreater(delta,0.)
        self.assertGreater(delta-supply,.3)

    def test_lossless_storage_does_not_imply_convergence(self):
        rows=list(ledger(((2000,0.),),x=(1.,0.),d=0.))
        for supply,loss,delta,_,_,_ in rows:
            self.assertEqual((supply,loss),(0.,0.))
            self.assertAlmostEqual(delta,0.,places=12)
        self.assertGreater(math.hypot(*rows[-1][-2:]),.7)

    def test_loss_gap_is_not_absolute_throughput(self):
        supply,loss,delta,gross,_,_=list(ledger(SCHEDULE))[-1]
        self.assertGreater(gross,abs(supply))
        self.assertGreater(gross-supply,.19)
        self.assertGreater(abs(gross-delta-loss),.19)
        self.assertAlmostEqual(loss,supply-delta,places=12)

    def test_refining_step_for_same_physical_schedule(self):
        coarse=list(ledger(SCHEDULE))[-1][-2:]
        fine=list(ledger(tuple((n*2,u) for n,u in SCHEDULE),h=.005))[-1][-2:]
        reference=list(ledger(tuple((n*8,u) for n,u in SCHEDULE),h=.00125))[-1][-2:]
        self.assertLess(math.dist(fine,reference),math.dist(coarse,reference)/3.8)


def demo():
    rows=list(ledger(SCHEDULE))
    for n in (90,200,320,400):
        s,l,v,g,q,w=rows[n-1]
        print(f"k={n:3} t={n*.01:.2f} S={s:+.9f} D={l:.9f} deltaV={v:+.9f} "
              f"gross={g:.9f} residual={s-l-v:+.3g} q={q:+.6f} w={w:+.6f}")
    s,l,v,*_=list(ledger(((90,1.),),sign=-1))[-1]
    print(f"mis-signed measured port: inequality violation={v-s:.9f}, residual={s-l-v:+.9f}")


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        demo()
    else:
        unittest.main()
