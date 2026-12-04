"""Closed interval arithmetic on fictional paper-clock marks only."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Span:
    lo: int
    hi: int

    def __post_init__(self):
        if (type(self.lo) is not int or type(self.hi) is not int
                or not 0 <= self.lo <= self.hi):
            raise ValueError("expected ordered nonnegative integer marks")


def relation(needed, allowance):
    if needed.hi <= allowance.lo:
        return "covered"
    if needed.lo > allowance.hi:
        return "exceeds"
    return "undetermined"


def pair(need_key, needed, allowance_key, allowance):
    if (len(need_key) != 4 or need_key != allowance_key
            or not all(need_key) or needed is None or allowance is None):
        return "unpaired"
    return relation(needed, allowance)


def wait_window(release, eligible):
    """Caller has matched identity and one timebase; enforce eligible >= release."""
    if release is None or eligible is None or eligible.hi < release.lo:
        return None
    return Span(max(0, eligible.lo - release.hi),
                eligible.hi - release.lo)
