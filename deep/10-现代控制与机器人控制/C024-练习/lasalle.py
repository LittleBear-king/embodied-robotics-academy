"""Synthetic autonomous flows; no robot or external dependencies."""
import math
import unittest


def pendulum(x, b=0.6):
    q, w = x
    return w, -math.sin(q) - b*w


def energy(x):
    q, w = x
    return 2*math.sin(q/2)**2 + w*w/2


def extra_mode(x):
    q, w, y, z = x
    return (*pendulum((q, w)), z, -y)


def add(x, k, h):
    return tuple(a + h*b for a, b in zip(x, k))


def rk4(f, x, h):
    k1 = f(x)
    k2 = f(add(x, k1, h/2))
    k3 = f(add(x, k2, h/2))
    k4 = f(add(x, k3, h))
    return tuple(a+h*(b+2*c+2*d+e)/6 for a,b,c,d,e in zip(x,k1,k2,k3,k4))


def replay(f, x, h, steps):
    initial, previous, max_rise, dissipated = energy(x[:2]), energy(x[:2]), 0., 0.
    for _ in range(steps):
        new = rk4(f, x, h)
        now = energy(new[:2])
        max_rise = max(max_rise, now-previous)
        dissipated += .3*h*(x[1]**2 + new[1]**2)
        x, previous = new, now
    return x, previous, max_rise, abs(initial-previous-dissipated)


class EvidenceTests(unittest.TestCase):
    def test_ordinary_zero_loss_exit(self):
        x = (0.8, 0.)
        self.assertEqual(pendulum(x)[0], 0.)
        self.assertLess(pendulum(x)[1], -.7)
        new = rk4(pendulum, x, .1)
        self.assertLess(new[1], -.06)
        self.assertLess(energy(new), energy(x))

    def test_compact_slice_and_convergence(self):
        for x in ((.8,0.), (-.8,0.), (.9,.4), (0.,-1.2)):
            self.assertLess(energy(x), 1.)
            end, value, rise, residual = replay(pendulum,x,.01,3600)
            self.assertLess(math.hypot(*end), 1e-4)
            self.assertLess(value, 1e-8)
            self.assertLess(rise, 1e-12)
            self.assertLess(residual, 2e-5)

    def test_resolution_and_independent_balance(self):
        x = (.9,.4)
        coarse = replay(pendulum,x,.1,100)
        fine = replay(pendulum,x,.05,200)
        ref = replay(pendulum,x,.0125,800)
        self.assertLess(math.dist(fine[0],ref[0]), math.dist(coarse[0],ref[0])/10)
        self.assertLess(fine[3], coarse[3]/3.5)

    def test_lossless_hidden_rotation(self):
        x=(.8,0.,.5,0.)
        end, _, _, _ = replay(extra_mode,x,.02,1800)
        self.assertLess(math.hypot(*end[:2]), 1e-4)
        self.assertAlmostEqual(math.hypot(*end[2:]), .5, places=7)
        witness=rk4(extra_mode,(0.,0.,.5,0.),.1)
        self.assertEqual(witness[:2],(0.,0.))
        self.assertLess(witness[3],-.04)

    def test_remove_damping_as_negative_control(self):
        no_damping=lambda x: pendulum(x,0.)
        x=(.8,0.)
        end, _, _, _=replay(no_damping,x,.02,500)
        self.assertAlmostEqual(energy(end),energy(x),places=8)
        self.assertGreater(math.hypot(*end),.4)

    def test_euler_can_invent_energy(self):
        x=(.8,0.)
        coarse=add(x,pendulum(x),.1)
        self.assertGreater(energy(coarse),energy(x)+.002)


def demo():
    x=(.9,.4)
    for h, steps in ((.1,100),(.05,200),(.0125,800),(.02,1800)):
        end, value, rise, residual=replay(pendulum,x,h,steps)
        print(f"h={h:7.4f} T={h*steps:4.0f} q={end[0]:+.8f} w={end[1]:+.8f} "
              f"V={value:.6g} max_up={rise:.2g} balance_error={residual:.8g}")
    end, *_=replay(extra_mode,(.8,0.,.5,0.),.02,1800)
    print(f"hidden mode: visible norm={math.hypot(*end[:2]):.6g} "
          f"hidden radius={math.hypot(*end[2:]):.9f}")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--demo"]:
        demo()
    else:
        unittest.main()
