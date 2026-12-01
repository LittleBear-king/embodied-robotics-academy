"""Synthetic per-phase AC copper budget, not a motor winding solver."""
from dataclasses import dataclass
from fractions import Fraction as F
from math import pi, sqrt

FREQ = (0, 300, 3_000, 20_000, 40_000)
CURRENT = tuple(map(F, ("0", "3", "0.4", "0.65", "0.25")))
BASE = tuple(map(F, ("0.080", "0.045", "0.005")))  # slots, ends, contacts


@dataclass(frozen=True)
class Candidate:
    name: str
    # dimensionless excesses above matched local DC; order corresponds to FREQ.
    skin: tuple
    slot_prox: tuple
    end_prox: tuple
    group: tuple
    contact: tuple


def row(*v):
    return (F(0), *(F(str(x)) for x in v))


SOLID = Candidate("solid",
    row(.001, .045, .55, 1.1), row(.01, .16, 2.10, 4.1),
    row(.004, .07, .65, 1.5), row(0, 0, 0, 0), row(0, 0, 0, 0))
PLAIN = Candidate("plain_parallel",
    row(.0005, .012, .16, .32), row(.008, .10, 1.3, 2.6),
    row(.003, .08, .95, 2.0), row(.003, .09, 1.45, 3.2),
    row(0, .01, .08, .2))
XPOSE = Candidate("transposed_idealized",
    row(.0005, .012, .16, .32), row(.004, .06, .8, 1.5),
    row(.002, .04, .38, .85), row(.0003, .015, .18, .45),
    row(0, .01, .08, .2))


def depth(f, rho=1.724e-8, mu=4e-7*pi):
    if min(f, rho, mu) <= 0:
        raise ValueError("positive frequency and materials required")
    return sqrt(rho/(pi*f*mu))


def calculate(candidate, current=CURRENT, base=BASE):
    vectors = (candidate.skin, candidate.slot_prox, candidate.end_prox,
               candidate.group, candidate.contact)
    if (len(current) != len(FREQ) or len(base) != 3
        or any(x < 0 for x in current) or any(x <= 0 for x in base)
        or any(len(v) != len(FREQ) or v[0] != 0 or min(v) < 0 for v in vectors)):
        raise ValueError("use nonnegative matched bins and positive baseline")
    out = []
    for f, i, k, p, e, g, c in zip(FREQ, current, *vectors):
        slot = base[0]*(1 + k + p + g)
        end = base[1]*(1 + k + e)
        contact = base[2]*(1 + c)
        r = slot + end + contact
        out.append((f, r, i*i*slot, i*i*end, i*i*contact))
    total = sum(sum(line[2:]) for line in out)
    i2 = sum(i*i for i in current)
    return out, total, (total/i2 if i2 else None)


def naive_equal_branch_loss(i, a, b):
    if min(a, b) <= 0:
        raise ValueError("positive branch resistance")
    return i*i*(a+b)/4


def differential_loop_loss(va, vb, za, zb):
    # RMS phasors and passive series impedances; zero net port current.
    if min(za.real, zb.real) <= 0:
        raise ValueError("positive branch dissipative terms")
    loop_i = (va-vb)/(za+zb)
    return loop_i, abs(loop_i)**2*(za.real+zb.real)


def verify():
    for winding in (SOLID, PLAIN, XPOSE):
        (lines, p, equivalent) = calculate(winding)
        assert lines[0][1] == F(13, 100)
        assert p == sum(i*i*line[1] for i, line in zip(CURRENT, lines))
        assert equivalent * sum(i*i for i in CURRENT) == p
        assert calculate(winding, [F(0)]*5)[2] is None
        assert calculate(winding, [i*2 for i in CURRENT])[1] == p*4
    assert calculate(PLAIN)[0][3][1] > calculate(SOLID)[0][3][1]
    assert calculate(PLAIN)[1] > calculate(SOLID)[1] > calculate(XPOSE)[1]
    assert abs(depth(20_000)*2-depth(5_000)) < 1e-15
    assert naive_equal_branch_loss(F(1), F(1), F(1)) == F(1, 2)
    loop, loss = differential_loop_loss(.04, 0, .04+.03j, .04+.03j)
    assert abs(abs(loop)-.4) < 1e-14 and abs(loss-.0128) < 1e-14
    assert differential_loop_loss(.04, .04, .04+.03j, .04+.03j) == (0j, 0.)
    for invalid in ([-1,0,0,0,0], [1,2,3,4]):
        try:
            calculate(SOLID,invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid spectrum incorrectly accepted")
    # Separate example, penalty just in candidate's end-zone DC budget.
    heavier_end = (BASE[0], BASE[1]+F(".03"), BASE[2])
    assert calculate(XPOSE, base=heavier_end)[1] > calculate(SOLID)[1]


if __name__ == "__main__":
    verify()
    print("PASS: DC anchor, watt reconciliation, spectra, reversal and loop witness")
    print("depth in mm:", [(f, round(depth(f)*1000, 4)) for f in FREQ if f])
    for winding in (SOLID, PLAIN, XPOSE):
        lines, p, req = calculate(winding)
        print(winding.name, "R(f)", [round(float(line[1]), 6) for line in lines],
              "W", round(float(p), 6), "weighted R", round(float(req), 6))
        print("   bands W:", [round(float(sum(line[2:])),6) for line in lines])
    print("longer end counterpart W", float(calculate(XPOSE,
          base=(BASE[0], BASE[1]+F(".03"), BASE[2]))[1]))
