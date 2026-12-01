"""Synthetic geometry only; not a tooth generator or manufacturing qualification."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Gear:
    teeth: int
    module: float
    pressure_deg: float

    def __post_init__(self):
        if type(self.teeth) is not int or self.teeth <= 0:
            raise ValueError("positive integer teeth required")
        if not math.isfinite(self.module) or self.module <= 0 or not 0 < self.pressure_deg < 90:
            raise ValueError("invalid nominal gear inputs")

    @property
    def angle(self):
        return math.radians(self.pressure_deg)

    @property
    def pitch(self):
        return self.module * self.teeth / 2

    @property
    def base(self):
        return self.pitch * math.cos(self.angle)

    @property
    def outside(self):
        return self.pitch + self.module  # independent nominal full-depth outer circle


def rack_margin(gear, *, height=1.0, kind="external", shift=0):
    if kind != "external" or shift != 0:
        raise ValueError("only unshifted external gear with ideal straight rack flank")
    if not math.isfinite(height) or height <= 0:
        raise ValueError("positive active rack height coefficient required")
    return gear.teeth * math.sin(gear.angle)**2 / 2 - height


def involute(base, t):
    if not math.isfinite(base) or not math.isfinite(t) or base <= 0 or t < 0:
        raise ValueError("one outward involute branch with base > 0 and t >= 0")
    return base * (math.cos(t)+t*math.sin(t)), base * (math.sin(t)-t*math.cos(t))


def operating_angle(a, b, center):
    if a.module != b.module or a.pressure_deg != b.pressure_deg:
        raise ValueError("requires common module and nominal pressure angle for this external pair")
    if not math.isfinite(center) or center <= a.base + b.base:
        raise ValueError("no nondegenerate external involute tangent geometry")
    return math.acos((a.base+b.base)/center)


if __name__ == "__main__":
    print("SYNTHETIC PREFILTER ONLY")
    for z, alpha in ((16, 20), (17, 20), (18, 20), (16, 25)):
        g = Gear(z, 1, alpha)
        print(f"z={z:2}, alpha={alpha}: pitch={g.pitch:.6f}, base={g.base:.6f}, rack_margin={rack_margin(g):+.6f}")
    a, b = Gear(20, 1, 20), Gear(40, 1, 20)
    print("external working angles at centers 30/31:",
          [round(math.degrees(operating_angle(a, b, center)), 6) for center in (30, 31)])
