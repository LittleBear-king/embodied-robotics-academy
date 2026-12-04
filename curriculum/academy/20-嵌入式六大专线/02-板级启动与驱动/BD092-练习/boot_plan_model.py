"""Closed synthetic event audit only; no boot, hardware or external I/O."""
from dataclasses import dataclass
from itertools import combinations

PHASES = ("prepare","register","handoff")
CUTOFF = 4

@dataclass(frozen=True)
class Event:
    run: str
    phase: str
    tick: int

@dataclass(frozen=True)
class Audit:
    result: str
    missing: tuple
    late: tuple

def inspect(run, records, covered):
    if type(run) is not str or not run or type(records) is not tuple or type(covered) is not bool:
        raise ValueError("nonconforming synthetic record set")
    times = {}
    for event in records:
        if (type(event) is not Event or event.run != run or event.phase not in PHASES
                or type(event.tick) is not int or not 0 <= event.tick <= 5
                or event.phase in times):
            raise ValueError("mixed run, bad timestamp or repeated milestone")
        times[event.phase] = event.tick
    known = tuple(phase for phase in PHASES if phase in times)
    missing = tuple(phase for phase in PHASES if phase not in times)
    late = tuple(phase for phase in known if times[phase] > CUTOFF)
    if any(times[left] >= times[right] for left,right in combinations(known,2)):
        state = "order_violation"
    elif late:
        state = "observed_late"
    elif missing:
        state = "not_established_in_window" if covered else "unresolved"
    else:
        state = "synthetic_chain"
    return Audit(state,missing,late)
