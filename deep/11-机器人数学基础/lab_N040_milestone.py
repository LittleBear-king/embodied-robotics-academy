"""Deterministic offline synthetic milestone; no I/O except printed receipt."""
from math import exp, expm1, log, isclose

T = log(2)
GOAL = 0.01125

def scale(q):
    return 0.020*q + 0.005*q*q

def exact_state(t):
    return -expm1(-t)

def velocity(t):
    q = exact_state(t)
    return (0.020 + 0.010*q)*(1-q)

def bisect(f, a, b, n=48):
    assert f(a) <= 0 < f(b)
    for _ in range(n):
        m = (a+b)/2
        if f(m) <= 0:
            a = m
        else:
            b = m
    return a, b

def euler(t, n):
    q = 0.0
    h = t/n
    for _ in range(n):
        q += h*(1-q)
    return q

def trapezoid(fn, t, n):
    h = t/n
    return h*(0.5*(fn(0)+fn(t))+sum(fn(i*h) for i in range(1,n)))

def run():
    # Independently expanded displacement and derivative in w = e^-t.
    expanded = lambda t: 0.025 - 0.030*exp(-t) + 0.005*exp(-2*t)
    derivative = lambda t: 0.030*exp(-t) - 0.010*exp(-2*t)
    assert scale(0) == 0 and isclose(scale(1), 0.025)
    assert isclose(scale(0.5), GOAL) and isclose(velocity(T), 0.0125)
    for t in [0.0, 0.1, 0.2, T, 1.0]:
        assert isclose(scale(exact_state(t)), expanded(t), abs_tol=1e-15)
        assert isclose(velocity(t), derivative(t), abs_tol=1e-15)
    print("PASS analytic hand checkpoints and independent expanded form")
    a,b = bisect(lambda t: scale(exact_state(t))-GOAL, 0, 1)
    assert b-a <= 2**-48 and a-2e-15 <= T <= b+2e-15
    lo, hi = 0.030*exp(-1)-0.010*exp(-2), 0.020
    assert lo > 0 and all(lo-1e-15 <= velocity(i/100) <= hi for i in range(101))
    print(f"PASS unique bracket [{a:.15f}, {b:.15f}], v in [{lo:.8f}, {hi:.8f}]")
    ns = [16, 32, 64, 128, 256]
    ee = [scale(euler(T,n))-GOAL for n in ns]
    qtime = 1.0
    qref = expanded(qtime)-expanded(0)
    qe = [qref-trapezoid(velocity,qtime,n) for n in ns]
    ratios_e = [a/b for a,b in zip(ee,ee[1:])]
    ratios_q = [a/b for a,b in zip(qe,qe[1:])]
    # v'' = 0.03w - 0.04w^2 changes sign, so this interval has no
    # one-sign local quadrature error theorem; only measured net sign is used.
    assert all(a>b>0 for a,b in zip(ee,ee[1:]))
    assert all(abs(a)>abs(b)>0 for a,b in zip(qe,qe[1:]))
    assert abs(ratios_e[-1]-2)<0.02 and abs(ratios_q[-1]-4)<0.002
    print("PASS independent order witnesses", ratios_e, ratios_q)
    for n in ns:
        h=T/n
        assert isclose(euler(T,n),1-(1-h)**n,abs_tol=2e-15)
        assert abs(qref-trapezoid(velocity,qtime,n)) <= qtime*(qtime/n)**2*0.01/12
    print("PASS Euler recurrence oracle and composite trapezoid bound")
    for dt in [0.02, 0.01, 0.005]:
        actual = scale(exact_state(T+dt))-GOAL
        assert abs(actual-0.0125*dt) <= 0.01*dt*dt
    print("PASS first-order local scale with stated radius and bound")
    wrong = 0.020*(1-exact_state(T))
    assert isclose(wrong,0.010) and not isclose(wrong,velocity(T))
    wrong_integral = trapezoid(lambda t: 0.020*(1-exact_state(t)),T,2048)
    assert abs(wrong_integral-GOAL)>0.001
    def reverse_v(t):
        return 1.0 if t<1 else -1.0
    # Midpoints on exact [0,1], [1,2] sub-intervals; no boundary sample.
    vals = [reverse_v(0.5),reverse_v(1.5)]
    assert sum(vals)==0 and sum(map(abs,vals))==2
    print("PASS wrong scale does not converge and reversal separates drift from distance")
if __name__ == "__main__":
    run()

