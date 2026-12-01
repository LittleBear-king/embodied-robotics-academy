"""Synthetic prefilter only: no tooth profile, toolpath, or manufacture claim."""
from dataclasses import dataclass
from fractions import Fraction as F
from math import pi, sin


@dataclass(frozen=True)
class Layout:
    sun: int
    planet: int
    ring: int
    count: int
    module: F = F(1)

    def __post_init__(self):
        for value in (self.sun, self.planet, self.ring, self.count):
            if type(value) is not int or value <= 0:
                raise ValueError("positive integer counts required")
        if self.ring <= self.planet or self.count < 2 or F(self.module) <= 0:
            raise ValueError("invalid ring, planet count, or module")
        object.__setattr__(self, "module", F(self.module))

    @property
    def centers(self):
        return (self.module * F(self.sun + self.planet, 2),
                self.module * F(self.ring - self.planet, 2))

    @property
    def phase_steps(self):
        return F(self.sun + self.ring, self.count)

    @property
    def envelope(self):
        return self.module * (self.planet + 2)  # paper circles, not profiles

    @property
    def slack(self):
        # Uses sun-side center by convention, diagnostic only if centers differ.
        a, _ = self.centers
        return 2 * float(a) * sin(pi / self.count) - float(self.envelope)

    def planet_units(self, j):
        # Rotation relative to reference planet, counted in its tooth pitches.
        return F(j * (self.planet + self.sun), self.count)

    def extra_units(self, j):
        # Additional rotation beyond rigid polar copy, reduced modulo one pitch.
        return F(j * self.sun, self.count) % 1

    def flags(self):
        a, b = self.centers
        return a == b, self.phase_steps.denominator == 1, self.slack > 1e-10 * float(self.envelope)


if __name__ == "__main__":
    print("SYNTHETIC PREFILTER ONLY")
    for name, case in {
        "bad_center": Layout(20, 19, 60, 4),
        "bad_phase": Layout(20, 20, 60, 3),
        "crowded": Layout(20, 20, 60, 8),
        "five_slots": Layout(20, 20, 60, 5),
        "touching": Layout(26, 22, 70, 6),
        "indexed": Layout(16, 17, 50, 3),
    }.items():
        print(name, "center, phase, gap =", case.flags(), "phase steps =", case.phase_steps,
              "paper gap =", f"{case.slack:.6f}", "copy extra pitches =", case.extra_units(1))
