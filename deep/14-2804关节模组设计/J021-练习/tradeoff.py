"""Paper-only fixture; every capability and requirement below is synthetic."""
from fractions import Fraction as F

FIELDS = ("efficiency", "reverse_start", "width", "backlash")


def row(*values):
    return dict(zip(FIELDS, map(F, values), strict=True))


CHOICES = {
    "direct": row(".82", ".05", "55", ".15"),
    "belt": row(".88", ".08", "44", ".36"),
    "gear": row(".74", ".23", "31", ".75"),
}
CASES = {
    "adaptive": row(".80", ".10", "45", ".50"),
    "compact": row(".70", ".30", "35", ".80"),
    "transparent": row(".80", ".07", "65", ".20"),
    "conflicting": row(".80", ".10", "40", ".20"),
}


def check(candidate, req):
    decisions = {}
    for key in FIELDS:
        v = candidate.get(key)
        if v is None:
            decisions[key] = "unknown"
            continue
        ok = v >= req[key] if key == "efficiency" else v <= req[key]
        decisions[key] = "pass" if ok else "fail"
    return decisions


def viable(req, candidates=CHOICES):
    return tuple(k for k, v in candidates.items()
                 if all(x == "pass" for x in check(v, req).values()))


def dominates(a, b):
    if any(a.get(k) is None or b.get(k) is None for k in FIELDS):
        return False
    return all(x == "pass" for x in check(a, b).values()) and any(a[k] != b[k] for k in FIELDS)


def frontier(candidates):
    complete = {n: d for n, d in candidates.items() if all(d.get(k) is not None for k in FIELDS)}
    return tuple(k for k, a in complete.items() if not any(dominates(b, a) for b in complete.values()))


def energy(j_out, eta):
    if j_out <= 0 or not 0 < eta <= 1:
        raise ValueError("strictly positive drive energy and 0 < eta <= 1 required")
    return j_out / eta


def reflected(inertia, ratio):
    if inertia < 0 or ratio <= 0:
        raise ValueError("invalid inertia or speed ratio")
    return inertia * ratio ** 2


if __name__ == "__main__":
    print("SYNTHETIC ONLY")
    for name, req in CASES.items():
        print(name, viable(req) or "no proven feasible choice")
    print("Pareto frontier:", frontier(CHOICES))
    for name, v in CHOICES.items():
        print(name, "drive input energy (J)", energy(F(4), v["efficiency"]))
