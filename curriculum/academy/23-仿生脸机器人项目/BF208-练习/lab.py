"""Synthetic two-utterance phase resampling; exact math, standard library."""
from dataclasses import dataclass
from fractions import Fraction as Q


class Gap(ValueError):
    pass


@dataclass(frozen=True)
class Segment:
    utterance: str
    token: str
    start_ms: int
    end_ms: int
    samples: tuple
    event_ms: int

    def __post_init__(self):
        t = tuple(x[0] for x in self.samples)
        if not (self.start_ms < self.end_ms and
                self.start_ms <= self.event_ms < self.end_ms and
                len(t) >= 2 and t[0] == self.start_ms and t[-1] == self.end_ms and
                all(a < b for a, b in zip(t, t[1:]))):
            raise ValueError("invalid boundaries, event or timestamps")

    @property
    def duration_ms(self):
        return self.end_ms - self.start_ms

    def phase(self, t):
        if not self.start_ms <= t <= self.end_ms:
            raise ValueError("time outside segment")
        return Q(t - self.start_ms, self.duration_ms)

    def time_ms(self, phase):
        if not 0 <= phase <= 1:
            raise ValueError("phase outside normalized segment")
        return self.start_ms + self.duration_ms * phase

    def at(self, time_ms, max_gap_ms=80):
        for t, y in self.samples:
            if t == time_ms:
                return Q(y)
        for (a, va), (b, vb) in zip(self.samples, self.samples[1:]):
            if a < time_ms < b:
                if b - a > max_gap_ms:
                    raise Gap("interpolation crosses an unqualified gap")
                return Q(va) + (vb-va)*Q(time_ms-a, b-a)
        raise ValueError("extrapolation not allowed")


def make(name, token, start, duration, event_offset):
    values = (0, 2, 6, 6, 2)
    samples = tuple((start + duration * k // 4, y) for k, y in enumerate(values))
    return Segment(name, token, start, start + duration, samples, start + event_offset)


def resample(seg):
    return tuple((p, seg.time_ms(p), seg.at(seg.time_ms(p))) for p in (Q(k, 8) for k in range(9)))


def audit():
    cases = (
        make("fast", "ma", 100, 80, 40),
        make("fast", "ba", 180, 120, 45),
        make("slow", "ma", 500, 160, 80),
        make("slow", "ba", 660, 200, 45),
    )
    f1, f2, s1, s2 = cases
    assert f1.phase(f1.event_ms) == s1.phase(s1.event_ms) == Q(1, 2)
    assert f1.event_ms - f1.start_ms == 40 and s1.event_ms - s1.start_ms == 80
    assert f2.event_ms - f2.start_ms == s2.event_ms - s2.start_ms == 45
    assert f2.phase(f2.event_ms) == Q(3, 8) and s2.phase(s2.event_ms) == Q(9, 40)
    assert resample(s1)[1] == (Q(1, 8), 520, 1)
    assert s2.phase(s2.event_ms) not in {p for p, *_ in resample(s2)}
    assert all(s.time_ms(s.phase(s.event_ms)) == s.event_ms for s in cases)
    assert all(tuple(y for _, _, y in resample(s)) == (0, 1, 2, 4, 6, 6, 6, 4, 2)
               for s in cases)
    for fn, error in (
        (lambda: f1.at(99), ValueError),
        (lambda: f1.time_ms(Q(9, 8)), ValueError),
        (lambda: Segment("bad", "x", 0, 0, ((0, 2), (0, 2)), 0), ValueError),
        (lambda: Segment("bad", "x", 0, 10, ((0, 2), (0, 2), (10, 1)), 0), ValueError),
        (lambda: Segment("bad", "x", 0, 10, ((0, 2), (10, 2)), 10), ValueError),
        (lambda: Segment("lost", "ma", 500, 660, ((500, 0), (620, 6), (660, 2)), 580).at(520), Gap),
    ):
        try:
            fn()
        except error:
            pass
        else:
            raise AssertionError("invalid input accepted")
    return cases


if __name__ == "__main__":
    for s in audit():
        print(f"{s.utterance}/{s.token} duration_ms={s.duration_ms} "
              f"event_ms={s.event_ms} offset_ms={s.event_ms-s.start_ms} phase={s.phase(s.event_ms)}")
        for p, t, y in resample(s):
            print(f"  phi={p} source_ms={t} sample_value={y}")
    print("checks passed")
