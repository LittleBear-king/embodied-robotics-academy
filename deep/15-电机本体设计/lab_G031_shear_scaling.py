"""Synthetic cylindrical air-gap moment budget; no design rating or hardware."""
from dataclasses import dataclass
from math import tau, sin, cos, pi, isclose

MU_EXAMPLE = 4e-7*pi
R0, L0, S0 = .020, .030, 1200.


def uniform(r, l, s):
    if not (r > 0 and l > 0):
        raise ValueError("positive active radius and length required")
    area = tau*r*l
    volume = pi*r*r*l
    return (s*area*r, area, volume)


def sampled(r, l, bn, bt, n=360):
    if not (r > 0 and l > 0 and n >= 4):
        raise ValueError("invalid teaching grid")
    angles = [(j+.5)*tau/n for j in range(n)]
    return tau*r*r*l*sum(bn(x)*bt(x)/MU_EXAMPLE for x in angles)/n


@dataclass(frozen=True)
class Case:
    name: str
    r_factor: float
    l_factor: float
    s_factor: float


CASES = (
    Case("base",1,1,1),
    Case("radius twice",2,1,1),
    Case("stack twice",1,2,1),
    Case("uniform doubling",2,2,1),
    Case("same active cylinder volume",2,.25,1),
    Case("uniform doubled with half shear",2,2,.5),
    Case("uniform half with quarter shear",.5,.5,.25),
)


def evaluate(c):
    return uniform(R0*c.r_factor, L0*c.l_factor, S0*c.s_factor)


def verify():
    t, a, v = evaluate(CASES[0])
    assert isclose(t/v, 2*S0) and isclose(a, tau*R0*L0)
    for case, want in zip(CASES, (1,4,2,8,1,4,1/32)):
        assert isclose(evaluate(case)[0]/t, want)
    assert isclose(evaluate(CASES[4])[2], v)
    assert isclose(uniform(R0,L0,-S0)[0], -t)
    assert isclose(uniform(R0,L0,0)[0], 0)
    for n in (48, 192, 720):
        aligned = sampled(R0,L0,lambda x:.6*cos(2*x),lambda x:.02*cos(2*x),n)
        cancel = sampled(R0,L0,lambda x:.6*cos(2*x),lambda x:.02*sin(2*x),n)
        second = sampled(R0,L0,lambda x:.6*cos(2*x),lambda x:.02*cos(3*x),n)
        theory = tau*R0*R0*L0*(.6*.02/(2*MU_EXAMPLE))
        assert isclose(aligned,theory,rel_tol=1e-12)
        assert abs(cancel) < 1e-12 and abs(second) < 1e-12
    try:
        uniform(0, L0, S0)
    except ValueError:
        pass
    else:
        raise AssertionError("zero radius accepted")
    return t


if __name__ == "__main__":
    base = verify()
    print("PASS: area, moment, active volume, signed harmonic matching and scaling")
    for case in CASES:
        t, a, v = evaluate(case)
        print(case.name, "N m", f"{t:.8f}", "ratio", f"{t/base:.6f}",
              "active m^3", f"{v:.9f}")
    print("TEACHING ONLY: no motor specifications, ratings, or physical approval.")
