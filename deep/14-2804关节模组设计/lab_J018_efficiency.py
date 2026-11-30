"""Synthetic boundary power and duty-cycle accounting, no hardware."""
from fractions import Fraction as F


def point(torque_on_load, omega, supply_power):
    mechanical = torque_on_load * omega  # positive from joint toward load
    loss = supply_power - mechanical    # steady-state box, both flow boundaries
    if loss < 0:
        raise ValueError("inputs contradict the stated steady-state passive boundary")
    if mechanical > 0 and supply_power > 0:
        return "drive", mechanical, loss, mechanical / supply_power
    if mechanical < 0 and supply_power < 0:
        return "regen", mechanical, loss, supply_power / mechanical
    return "hold" if omega == 0 else "no_ratio", mechanical, loss, None


hold = point(F(2, 5), F(0), F(2))
assert hold == ("hold", 0, 2, None)
drive = point(F(2, 5), F(10), F(5))
assert drive == ("drive", 4, 1, F(4, 5))
regen = point(F(-2, 5), F(10), F(-3))
assert regen == ("regen", -4, 1, F(3, 4))
dissipative = point(F(-2, 5), F(10), F(1))
assert dissipative == ("no_ratio", -4, 5, None)
print("PASS 1 | hold 2 W at zero output, drive 80%, regen 75%, not every braking point returns energy")

# Two valid motoring windows and a holding interval. Weight by energy, not efficiencies.
second_drive = point(F(1, 2), F(6), F(6))
windows = [(2, drive, F(5)), (1, second_drive, F(6)), (7, hold, F(2))]
out = sum(dt*values[1] for dt, values, p in windows)
e_in = sum(dt*p for dt, values, p in windows)
heat = sum(dt*values[2] for dt, values, p in windows)
assert (out, e_in, heat) == (11, 30, 19)
assert F(out,e_in) != (drive[3]+second_drive[3])/2
print("PASS 2 | the 10-second pattern yields 11 J out, 30 J in, 19 J heat; 11/30, not mean of point ratios")

# Demonstrate an interval that cannot establish positive motoring power.
tau = (F(39,100), F(41,100))
omega = (F(-1,100), F(1,100))
products = [t*w for t in tau for w in omega]
assert min(products) < 0 < max(products)
print("PASS 3 | near-zero speed has unclassified power direction; do not color it as efficient motoring")
try:
    point(F(4),F(10),F(5))
except ValueError:
    print("PASS 4 | contradictory steady power balance rejected")
else:
    raise AssertionError("kept impossible ratio")
