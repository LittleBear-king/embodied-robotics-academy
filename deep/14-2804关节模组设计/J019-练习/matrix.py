"""Offline, fictional selection exercise. Nothing here characterizes hardware."""
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction as F


class Check(Enum):
    PASS = "通过"
    FAIL = "失败"
    UNKNOWN = "未决"


@dataclass(frozen=True)
class Evidence:
    low: F
    high: F
    plane: str
    condition: str

    def __post_init__(self):
        if not 0 <= self.low <= self.high:
            raise ValueError("invalid nonnegative interval")


@dataclass(frozen=True)
class Gate:
    limit: F
    plane: str
    condition: str


REQUIREMENTS = {
    "run": Gate(F("0.30"), "joint", "walk-hot"),
    "speed": Gate(F("9"), "joint", "walk-hot:loaded"),
    "hold": Gate(F("0.18"), "joint", "hold-hot:20s"),
}


def gate(req, e):
    if e is None or (req.plane, req.condition) != (e.plane, e.condition):
        return Check.UNKNOWN
    if e.low >= req.limit:
        return Check.PASS
    if e.high < req.limit:
        return Check.FAIL
    return Check.UNKNOWN


def assess(candidate):
    rows = {key: gate(req, candidate.get(key)) for key, req in REQUIREMENTS.items()}
    states = rows.values()
    overall = (Check.FAIL if Check.FAIL in states else
               Check.UNKNOWN if Check.UNKNOWN in states else Check.PASS)
    return overall, rows


def project(low, high, ratio, eta_low, eta_high, *, quadrant="drive"):
    if quadrant != "drive":
        raise ValueError("same-plane driving projection only; no hold or braking")
    if not 0 <= low <= high or ratio <= 0 or not 0 < eta_low <= eta_high <= 1:
        raise ValueError("invalid projection")
    return low * ratio * eta_low, high * ratio * eta_high


def ev(low, high, condition, plane="joint"):
    return Evidence(F(low), F(high), plane, condition)


# Bounds supplied as fictional already-qualified intervals, except where marked
# missing or incompatible. A/B are different mock windings, C is remote drive.
EXAMPLE = {
    "A": {"run": ev(".31", ".36", "walk-hot"),
          "speed": ev("9.1", "9.8", "walk-hot:loaded")},
    "B": {"run": ev(".35", ".40", "walk-cold"),
          "speed": ev("9.0", "9.6", "walk-hot:loaded"),
          "hold": ev(".19", ".21", "hold-hot:20s")},
    "C": {"run": ev(".30", ".33", "walk-hot"),
          "speed": ev("7.7", "8.6", "walk-hot:loaded")},
}


if __name__ == "__main__":
    for candidate, evidence in EXAMPLE.items():
        outcome, rows = assess(evidence)
        print(candidate, outcome.value, ", ".join(f"{k}={v.value}" for k, v in rows.items()))
    print("虚构独立投影示例（正向电动）:", tuple(map(str, project(F(".08"), F(".10"), 5, F(".7"), F(".8")))))
