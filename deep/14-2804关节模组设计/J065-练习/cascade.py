"""Fictional normalized cascade only; not a controller or tuning aid."""
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Point:
    target: F
    reference: F
    position: F
    velocity: F

    @property
    def lag(self):
        return self.target - self.reference

    @property
    def track(self):
        return self.reference - self.position


def trace(targets, *, inner_retention, outer_gain, reference_step=None):
    if not (0 <= inner_retention < 1 and outer_gain > 0):
        raise ValueError("invalid fictional model")
    if reference_step is not None and reference_step <= 0:
        raise ValueError("invalid paper reference step")
    ref = pos = vel = F(0)
    result = []
    for target in targets:
        if reference_step is None:
            ref = target
        else:
            diff = min(reference_step, max(-reference_step, target-ref))
            ref += diff
        command = outer_gain*(ref-pos)
        pos, vel = pos+vel, inner_retention*vel + (1-inner_retention)*command
        result.append(Point(target, ref, pos, vel))
    return result


def outer_characteristic(z, inner_retention, outer_gain):
    a = inner_retention
    return (z-1)*(z-a)+(1-a)*outer_gain


if __name__ == "__main__":
    print("PAPER MODEL ONLY. No device commands.")
    for step in (None, F(1, 4)):
        rows = trace([F(1)]*6, inner_retention=F(1, 2), outer_gain=F(1, 4),
                     reference_step=step)
        print("reference increment condition", step)
        for i, row in enumerate(rows, 1):
            print(i, row, "lag", row.lag, "tracking", row.track)
