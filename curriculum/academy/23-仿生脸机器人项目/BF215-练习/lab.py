"""Synthetic playback-position replay; standard library; no media/devices."""
from dataclasses import dataclass, replace
from fractions import Fraction

SPAN = 480


@dataclass(frozen=True)
class Tick:
    ms: int
    generation: int
    kind: str
    value: int | None = None


class Replay:
    def __init__(self):
        self.generation = 0
        self.last_tick = None
        self.last_presented = None

    def step(self, event):
        if event.kind == "select":
            if event.value is not None or event.generation <= self.generation:
                raise ValueError("invalid generation change")
            self.generation = event.generation
            self.last_tick, self.last_presented = event.ms, None
            return "selected_waiting", None, False
        if event.generation != self.generation or self.generation == 0:
            return "foreign_generation_ignored", None, False
        if self.last_tick is not None and event.ms <= self.last_tick:
            return "stale_event_ignored", None, False
        if event.kind in ("arrive", "buffer"):
            if type(event.value) is not int or not 0 <= event.value <= SPAN:
                raise ValueError("invalid diagnostic count")
            self.last_tick = event.ms
            return "diagnostic_only", None, False
        if event.kind not in ("play", "paused", "underrun", "resume"):
            raise ValueError("invalid observation kind")
        p = event.value
        if p is None:
            self.last_tick = event.ms
            return "position_unknown", None, False
        if type(p) is not int or not 0 <= p < SPAN:
            raise ValueError("invalid media position")
        if self.last_presented is not None and p < self.last_presented:
            raise ValueError("position regressed without new generation")
        if event.kind in ("paused", "underrun") and self.last_presented not in (None, p):
            raise ValueError("frozen observation advanced")
        self.last_tick = event.ms
        self.last_presented = p
        phase = Fraction(p, SPAN)
        if event.kind in ("paused", "underrun"):
            return f"{event.kind}_hold", phase, False
        return "use_presented_position", phase, True


TRACE = (
    Tick(90, 1, "select"),
    Tick(95, 1, "arrive", 160),
    Tick(100, 1, "play", 0),
    Tick(110, 1, "play", 160),
    Tick(150, 1, "paused", 160),
    Tick(160, 1, "arrive", 480),
    Tick(175, 1, "buffer", 320),
    Tick(190, 1, "resume"),
    Tick(195, 0, "play", 400),
    Tick(200, 1, "resume", 160),
    Tick(210, 1, "play", 320),
    Tick(230, 1, "underrun", 320),
    Tick(250, 1, "buffer", 160),
    Tick(260, 1, "resume"),
    Tick(285, 1, "resume", 400),
    Tick(280, 1, "play", 350),
    Tick(300, 2, "select"),
    Tick(310, 1, "resume", 450),
    Tick(315, 2, "resume"),
    Tick(320, 2, "play", 32),
)


def replay(events):
    model = Replay()
    return tuple((event, *model.step(event)) for event in events)


def audit():
    rows = replay(TRACE)
    at = {event.ms: (status, phase, emit) for event, status, phase, emit in rows}
    assert at[110] == at[200] == ("use_presented_position", Fraction(1, 3), True)
    assert at[150] == ("paused_hold", Fraction(1, 3), False)
    assert at[230] == ("underrun_hold", Fraction(2, 3), False)
    assert at[285] == ("use_presented_position", Fraction(5, 6), True)
    assert at[320] == ("use_presented_position", Fraction(1, 15), True)
    for t in (190, 260, 315):
        assert at[t] == ("position_unknown", None, False)
    for t in (95, 160, 175, 250):
        assert at[t] == ("diagnostic_only", None, False)
    for t in (195, 310):
        assert at[t] == ("foreign_generation_ignored", None, False)
    assert at[280] == ("stale_event_ignored", None, False)
    def actions(rows):
        return tuple((e.generation, phase) for e, _, phase, emit in rows if emit)
    stretched = tuple(replace(e, ms=e.ms*11 + 17) for e in TRACE)
    different_queue = tuple(replace(e, value=0) if e.kind in ("arrive", "buffer") else e for e in TRACE)
    assert actions(rows) == actions(replay(stretched)) == actions(replay(different_queue))
    for bad in (Tick(151, 1, "play", 80), Tick(151, 1, "paused", 161),
                Tick(151, 1, "resume", 480), Tick(151, 1, "enqueue", 160),
                Tick(151, 1, "select")):
        try:
            replay(TRACE[:5] + (bad,))
        except ValueError:
            continue
        raise AssertionError("invalid state transition accepted")
    return rows


if __name__ == "__main__":
    print("SYNTHETIC PLAYER PRESENTATION REPORTS ONLY")
    print("report_ms\tgen\tkind\tvalue\tstatus\tphase\tnew_target")
    for e, status, phase, emit in audit():
        print(e.ms, e.generation, e.kind, e.value, status, phase, emit, sep="\t")
    print("checks passed")
