"""Synthetic offline model-domain and denominator audit only."""
from dataclasses import dataclass, replace
from fractions import Fraction
import numpy as np

@dataclass(frozen=True)
class Row:
    tick: int
    angle: int
    mesh: str
    inertia: tuple[int, int, int, int]
    residual: int

BASE = Row(0, 20, "collision-v1", (3, 3, 5, 1), 0)
# inertia a,d,z,b represents the matrix with xy block [[a,b],[b,d]].
CLEAN = (BASE, replace(BASE, tick=1, angle=30),
         replace(BASE, tick=2, angle=45, residual=2))
CASES = {
    "valid_pass": CLEAN,
    "valid_task_fail": (BASE, replace(BASE, tick=1, residual=3), CLEAN[2]),
    "missing_mesh": (BASE, replace(CLEAN[1], mesh=""), CLEAN[2]),
    "wrong_mesh": (BASE, replace(CLEAN[1], mesh="visual-v1"), CLEAN[2]),
    "non_spd_inertia": (BASE, replace(CLEAN[1], inertia=(2, 2, 3, 3)), CLEAN[2]),
    "unphysical_spd": (BASE, replace(CLEAN[1], inertia=(1, 1, 4, 0)), CLEAN[2]),
    "domain_after_residual": (BASE, replace(CLEAN[1], residual=3), replace(CLEAN[2], angle=46)),
    "same_tick_multiple": (BASE, replace(CLEAN[1], mesh="", angle=46), CLEAN[2]),
}
EXPECTED = {
    "valid_pass": ("task_pass", None, (), 3),
    "valid_task_fail": ("task_fail", 1, ("residual",), 3),
    "missing_mesh": ("model_reject", 1, ("mesh_missing",), 1),
    "wrong_mesh": ("model_reject", 1, ("mesh_version",), 1),
    "non_spd_inertia": ("model_reject", 1, ("inertia_spd",), 1),
    "unphysical_spd": ("model_reject", 1, ("inertia_triangle",), 1),
    "domain_after_residual": ("model_reject", 2, ("angle_domain",), 2),
    "same_tick_multiple": ("model_reject", 1, ("angle_domain", "mesh_missing"), 1),
}

def check(cond, note):
    if not cond:
        raise RuntimeError(note)

def inertia_reason(values):
    a, d, z, b = map(Fraction, values)
    numerical = np.array([[a, b, 0], [b, d, 0], [0, 0, z]], dtype=float)
    eig = np.linalg.eigvalsh(numerical)
    spd = a > 0 and a*d-b*b > 0 and z > 0
    cov = ((d+z-a)/2, (a+z-d)/2, (a+d-z)/2)
    # First examine C = tr(I)/2 E - I by scalar principal minors.
    physical = all(x >= 0 for x in cov) and cov[0]*cov[1] >= b*b
    numeric_spd = eig[0] > 1e-9
    numeric_physical = (sum(eig)/2 - eig[-1]) >= -1e-9
    check((spd, physical) == (numeric_spd, numeric_physical), "independent inertia checks disagree")
    return "inertia_spd" if not spd else "inertia_triangle" if not physical else None

def audit(rows):
    if tuple(row.tick for row in rows) != (0, 1, 2):
        raise ValueError("fixture requires complete ordered ticks 0,1,2")
    first_residual = None
    for row in rows:
        reasons = []
        if abs(row.angle) > 45:
            reasons.append("angle_domain")
        if row.mesh != "collision-v1":
            reasons.append("mesh_missing" if row.mesh == "" else "mesh_version")
        inertia = inertia_reason(row.inertia)
        if inertia is not None:
            reasons.append(inertia)
        if reasons:
            return "model_reject", row.tick, tuple(reasons), row.tick
        if row.residual > 2 and first_residual is None:
            first_residual = row.tick
    if first_residual is not None:
        return "task_fail", first_residual, ("residual",), len(rows)
    return "task_pass", None, (), len(rows)

def main():
    report = {}
    for key, fixture in CASES.items():
        result = audit(fixture)
        check(result == EXPECTED[key], key)
        report[key] = result[0]
        status, t, why, prefix = result
        print(f"{key}: {status} tick={t} reasons={','.join(why) or '-'} valid_prefix={prefix}")
    for broken in ((BASE, CLEAN[2]), (BASE, CLEAN[2], CLEAN[1])):
        try:
            audit(broken)
        except ValueError:
            continue
        raise RuntimeError("input-invalid treated as a run")
    attempted = len(report)
    counts = {label: list(report.values()).count(label)
              for label in ("task_pass", "task_fail", "model_reject")}
    accepted = counts["task_pass"] + counts["task_fail"]
    print(f"attempted={attempted} accepted={accepted} model_reject={counts['model_reject']} conditional_pass={Fraction(counts['task_pass'], accepted)}")

if __name__ == "__main__":
    main()
