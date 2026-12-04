"""BF207: deterministic synthetic mouth targets; no devices or input files."""
from dataclasses import dataclass

Pose = tuple[int, int, int]  # gap, rounding, expression offset (toy units)
NEUTRAL: Pose = (3, 2, 0)
CLOSED: Pose = (0, 2, 0)
ZERO: Pose = (0, 0, 0)


@dataclass(frozen=True)
class Event:
    kind: str
    start: int
    stop: int
    known: int
    generation: int = 1


def approach(value, target):
    return tuple(x + max(-1, min(1, y - x)) for x, y in zip(value, target))


def target(event, t, *, generation):
    if event is None or event.generation != generation or t < event.known:
        return "unknown", None
    if event.stop <= event.start:
        raise ValueError("nonpositive segment")
    if not event.start <= t < event.stop:
        return "unknown", None
    if event.kind in ("pause", "end"):
        return event.kind, NEUTRAL
    if event.kind == "breath":
        return "breath", (NEUTRAL[0] + 2, NEUTRAL[1], NEUTRAL[2])
    if event.kind == "closure":
        return "closure", CLOSED
    raise ValueError("unknown event kind")


def render(event, before, *, generation=1):
    pose = before
    for t in range(0, 81, 10):
        reason, goal = target(event, t, generation=generation)
        pose = pose if goal is None else approach(pose, goal)
        yield t, reason, pose


def audit():
    cases = {
        "pause": (Event("pause", 10, 60, 0), (6, 4, 1), 1),
        "breath": (Event("breath", 10, 60, 10), (3, 2, 0), 1),
        "end": (Event("end", 10, 90, 10), (6, 4, 1), 1),
        "closure": (Event("closure", 10, 60, 0), (3, 2, 0), 1),
        "missing": (None, (6, 4, 1), 1),
        "late": (Event("breath", 10, 60, 70), (6, 4, 1), 1),
        "stale": (Event("breath", 10, 60, 0), (6, 4, 1), 2),
    }
    traces = {name: tuple(render(event, pose, generation=g))
              for name, (event, pose, g) in cases.items()}
    at30 = {k: v[3][1:] for k, v in traces.items()}
    assert at30 == {"pause": ("pause", NEUTRAL), "breath": ("breath", (5, 2, 0)),
                    "end": ("end", NEUTRAL), "closure": ("closure", CLOSED),
                    "missing": ("unknown", (6, 4, 1)), "late": ("unknown", (6, 4, 1)),
                    "stale": ("unknown", (6, 4, 1))}
    assert traces["pause"][6][1] == "unknown" and traces["end"][6][1] == "end"
    assert all(p != ZERO for trace in traces.values() for _, _, p in trace)
    assert all(max(abs(a-b) for a,b in zip(x[2], y[2])) <= 1
               for trace in traces.values() for x, y in zip(trace, trace[1:]))
    for bad in (Event("typo", 10, 60, 0), Event("pause", 60, 60, 0)):
        try:
            target(bad, 20, generation=1)
        except ValueError:
            pass
        else:
            raise AssertionError("malformed event accepted")
    return traces


if __name__ == "__main__":
    for name, trace in audit().items():
        print(name, " ".join(f"{t}:{reason}:{pose}" for t, reason, pose in trace))
    print("checks passed")
