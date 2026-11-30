"""Synthetic phase-current copper-loss arithmetic; no device or data access."""
from itertools import product
from math import cos, isclose, pi, sqrt
from statistics import mean


def rms2(samples):
    return mean(x*x for x in samples)


def watts(resistance, currents2):
    return sum(r*i2 for r, i2 in zip(resistance, currents2, strict=True))


N = 120
peak = 2
phases = [[peak*cos(2*pi*k/N - shift) for k in range(N)]
          for shift in (0, 2*pi/3, 4*pi/3)]
assert all(abs(sum(frame)) < 1e-12 for frame in zip(*phases))
p1 = watts([.2]*3, map(rms2, phases))
assert isclose(p1, 1.2) and isclose(3*.2*peak**2, 2*p1)
print("PASS 1 | 2 A phase peak → sqrt(2) A rms → 1.2 W, not 2.4 W")

# Third harmonic injected in phase into an artificial common-mode case. Not a wye/no-neutral current model.
harmonic = [a + cos(3*2*pi*k/N) for k, a in enumerate(phases[0])]
assert isclose(rms2(harmonic), 2.5) and isclose(mean(harmonic), 0, abs_tol=1e-15)
assert isclose(.2*rms2(harmonic), .5)
print("PASS 2 | independent branch harmonic adds RMS-squared; arithmetic mean misses all copper loss")

# Varying phase temperature and current: use current-squared-weighted resistance.
resistances = [.2, .26]
i2 = [1, 9]
actual = mean(r*x for r, x in zip(resistances, i2, strict=True))
wrong = mean(resistances)*mean(i2)
assert isclose(actual, 1.27) and isclose(wrong, 1.15)
bounds = [3 * r * i**2 for r, i in product((.19, .21), (1.35, 1.45))]
assert isclose(min(bounds), 1.038825) and isclose(max(bounds), 1.324575)
print("PASS 3 | paired loss 1.27 W, not 1.15 W; example bounds 1.038825…1.324575 W")

# Balanced identical winding branches, no neutral in Y, balanced fundamental in delta.
line_r = .4
r_wye = line_r/2
r_delta = line_r*1.5
line_i = 2
p_wye = 3*r_wye*line_i**2
p_delta = 3*r_delta*(line_i/sqrt(3))**2
assert isclose(p_wye, p_delta) and isclose(p_wye, 2.4)
assert isclose(r_delta/r_wye, 3)
print("PASS 4 | same terminal R and balanced line RMS predict 2.4 W via either topology; branch values differ")
