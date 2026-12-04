"""Synthetic, offline domain qualification. All entries use integer ms/mV."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Sample:
    t: int
    enable: bool
    mv: int | None
    uncertainty: int
    reset_released: bool
    peer_ok: bool

def classify(samples, low=1700, high=1900, dwell=3, maxgap=1):
    if low >= high or dwell < 0 or maxgap <= 0:
        raise ValueError("configuration")
    start = prev = None
    for s in samples:
        if s.uncertainty < 0 or (prev is not None and s.t <= prev):
            raise ValueError("invalid uncertainty or time order")
        if prev is not None and s.t - prev > maxgap:
            start = None
        prev = s.t
        if not s.enable or s.mv is None:
            reason = "disabled" if not s.enable else "unobserved"
            start = None
        elif s.mv - s.uncertainty < low or s.mv + s.uncertainty > high:
            reason = ("outside" if s.mv + s.uncertainty < low or
                      s.mv - s.uncertainty > high else "uncertain")
            start = None
        else:
            if start is None:
                start = s.t
            reason = ("settling" if s.t-start < dwell else
                      "reset" if not s.reset_released else
                      "peer" if not s.peer_ok else "eligible")
        yield s.t, reason

if __name__ == "__main__":
    sample = [
        Sample(t, True, mv, 10, t >= 5, t >= 6)
        for t, mv in enumerate([None,1705,1800,1800,1800,1800,1800])]
    for t,r in classify(sample):
        print(t,r)
