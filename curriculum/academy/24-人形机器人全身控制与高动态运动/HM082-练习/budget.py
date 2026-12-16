"""Synthetic offline power ledger. No devices, commands, or pack specifications."""
from fractions import Fraction as F
import numpy as np

ROWS = (
    (F(1, 2), (2, -2), (2, 2)),
    (F(1, 4), (-3, -1), (2, 2)),
    (F(1, 4), (3, 1), (2, 2)),
)
EXPECTED = (
    (F(0), F(5), F(3), F(2), F(4), F(3)),
    (F(-8), F(0), F(6), F(2), F(-1), F(6)),
    (F(8), F(10), F(0), F(0), F(11), F(2)),
)
ENERGY = (F(0), F(5), F(3), F(3, 2), F(9, 2), F(7, 2))

def check(condition, message):
    if not condition:
        raise RuntimeError(message)

def reference(rows):
    output = []
    for dt, torques, speeds in rows:
        p = [F(t*v) for t, v in zip(torques, speeds, strict=True)]
        demand = sum((F(5, 4)*x for x in p if x > 0), F(0))
        potential = sum((-F(3, 4)*x for x in p if x < 0), F(0))
        credited = min(potential, F(2))
        loss = (demand - sum(max(x, F(0)) for x in p)
                + sum(-min(x, F(0)) for x in p) - credited)
        output.append((sum(p), demand, potential, credited, demand + 1 - credited, loss))
    return output

def modern(rows):
    tau = np.asarray([item[1] for item in rows], dtype=float)
    speed = np.asarray([item[2] for item in rows], dtype=float)
    subtotal = np.einsum("ij,ij->i", tau, speed)
    per_axis = np.multiply(tau, speed)
    pos = np.maximum(per_axis, 0).sum(axis=1)
    neg = np.maximum(-per_axis, 0).sum(axis=1)
    demand = np.divide(pos, 0.8)
    potential = 0.75*neg
    credit = np.minimum(potential, 2.0)
    loss = demand-pos+neg-credit
    return np.column_stack((subtotal, demand, potential, credit, demand+1-credit, loss))

def main():
    numerical = modern(ROWS)
    exact = reference(ROWS)
    check(tuple(exact) == EXPECTED, "literal results")
    check(np.allclose(numerical, np.asarray(exact, dtype=float), atol=1e-12, rtol=0), "numerical rows")
    f_weights = tuple(row[0] for row in ROWS)
    f_energy = tuple(sum(w*x[i] for w, x in zip(f_weights, exact, strict=True)) for i in range(6))
    check(f_energy == ENERGY, "literal energy")
    check(np.allclose(np.asarray(f_weights, float) @ numerical, np.asarray(f_energy, float), atol=1e-12, rtol=0),
          "weighted numerical energy")
    for i, row in enumerate(exact):
        mech, _, _, _, bus, loss = row
        check(bus == mech+loss+1, "per-row energy identity")
        print(f"bin={i} signed_mech={mech} demand={row[1]} regen_raw={row[2]} "
              f"regen_credit={row[3]} bus={bus} conversion_and_spill={loss}")
    print("integrals=" + ",".join(map(str, f_energy)))
    print("checks=axis_sign_before_net,unequal_bin_duration,regen_cap,negative_bus,energy_identity")

if __name__ == "__main__":
    main()
