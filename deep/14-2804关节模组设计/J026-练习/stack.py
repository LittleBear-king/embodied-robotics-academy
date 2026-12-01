"""Synthetic signed backlash stack in micrometres; no production decisions."""
from itertools import product
from math import sqrt
from random import Random

NOMINAL = 90
WINDOW = (25, 125)
# Entries are (label, signed sensitivity, input center [um], half-range [um]).
COMMON = (("tooth_group", -1, 0, 18), ("projected_seat", 1, 0, 14),
          ("phase_proxy", -1, 0, 10), ("pin_projection", 1, 0, 12))
STATES = {"cold": COMMON + (("thermal_projection", 1, 8, 4),),
          "hot": COMMON + (("thermal_projection", 1, -29, 8),)}


def moments(rows, rho=0):
    if not -1 <= rho <= 1 or any(r < 0 for _, _, _, r in rows):
        raise ValueError("invalid correlation or half-range")
    mean = NOMINAL + sum(a*c for _, a, c, _ in rows)
    var = sum((a*r)**2/3 for _, a, _, r in rows)
    # Correlation refers to raw (not signed) input standardized errors 0 and 1.
    if rho:
        _, a, _, r = rows[0]
        _, b, _, s = rows[1]
        var += 2*a*b*r*s*rho/3
    return mean, sqrt(var)


def span(rows):
    values = [(a*(c-r), a*(c+r)) for _, a, c, r in rows]
    return (NOMINAL + sum(min(pair) for pair in values),
            NOMINAL + sum(max(pair) for pair in values))


def exhaust(rows):
    corners = [NOMINAL + sum(a*(c+s*r) for (_, a, c, r), s in zip(rows, signs))
               for signs in product((-1,1), repeat=len(rows))]
    return min(corners), max(corners)


def status(x):
    if x <= 0:
        return "nonpositive_geometry"
    if x < WINDOW[0]:
        return "small_clearance_proxy"
    if x > WINDOW[1]:
        return "large_play_proxy"
    return "inside_teaching_window"


def draw_pairs(count=20_000, seed=2626, dependence="independent"):
    if count < 1 or dependence not in {"independent", "positive", "negative"}:
        raise ValueError("invalid simulation configuration")
    rng = Random(seed)
    out = {k: [] for k in STATES}
    for _ in range(count):
        uv = [rng.uniform(-1,1) for _ in COMMON]
        if dependence != "independent":
            uv[1] = uv[0] if dependence == "positive" else -uv[0]
        base = NOMINAL + sum(a*(c+r*u) for (_, a, c, r), u in zip(COMMON, uv))
        # The same synthetic item is compared; temperature uncertainty draws are separate.
        for key, rows in STATES.items():
            _, a, c, r = rows[-1]
            out[key].append(base + a*(c+r*rng.uniform(-1,1)))
    return out


def local_angle_rad(g_um, effective_radius_mm):
    if g_um < 0 or effective_radius_mm <= 0:
        raise ValueError("angle proxy needs nonnegative gap and positive radius")
    # Arc length convention, not chord length or whole-actuator lost motion.
    return g_um / (1000 * effective_radius_mm)


def main():
    for state, rows in STATES.items():
        mu, sigma = moments(rows)
        lo, hi = span(rows)
        print(state, "min/max", (lo, hi), "mean/sigma", (mu, round(sigma,3)),
              "corner flags", status(lo), status(hi))
    for scenario in ("independent", "positive", "negative"):
        for state, xs in draw_pairs(dependence=scenario).items():
            classes = {status(x) for x in xs} | {"nonpositive_geometry"}
            print(scenario, state, {flag: sum(status(x) == flag for x in xs)
                                   for flag in sorted(classes)})


if __name__ == "__main__":
    main()
