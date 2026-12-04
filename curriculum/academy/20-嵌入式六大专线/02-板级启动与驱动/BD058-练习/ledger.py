"""Paper events only. No system clock, external log, or device I/O."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    scope: str
    role: str
    mark: int

    def __post_init__(self):
        if (not self.scope or self.role not in "ABVCR" or len(self.role) != 1
                or type(self.mark) is not int or self.mark < 0):
            raise ValueError("invalid paper event")


_NEXT = {None: {"A"}, "A": {"B"}, "B": {"V", "R"},
         "V": {"C", "R"}, "C": set(), "R": set()}


def review(scope, history, deadline, observed_until, complete):
    if (not scope or any(type(n) is not int or n < 0
                         for n in (deadline, observed_until))):
        raise ValueError("invalid paper bounds")
    if complete is not True:
        return "unproved"
    state, last = None, -1
    for event in history:
        if event.scope != scope:
            continue
        if (not last < event.mark <= observed_until
                or event.role not in _NEXT[state]):
            return "contradiction"
        state, last = event.role, event.mark
    if state == "C":
        return "accepted-in-window" if last <= deadline else "accepted-after-window"
    if state == "R":
        return "rejected"
    return "awaiting" if observed_until <= deadline else "timed-out-unproved"
