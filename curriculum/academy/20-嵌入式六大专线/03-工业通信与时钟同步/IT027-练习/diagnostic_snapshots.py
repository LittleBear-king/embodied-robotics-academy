"""Static teaching snapshots. No frames, devices, interfaces, or counter dynamics."""
from dataclasses import dataclass, replace
from typing import Optional


PROTOCOL = {"active", "passive", "bus_off"}
HOST_LABELS = {"warning", "stopped"}


@dataclass(frozen=True)
class Sample:
    node: str = "unit-a"
    controller: str = "controller-q"
    generation: str = "ctrl-amber"
    stream: str = "collector-violet"
    clock: str = "classroom"
    tick: int = 0
    seq: int = 0
    reported: str = ""
    tec: Optional[int] = None
    rec: Optional[int] = None
    scope: str = "not_comparable"
    notices: Optional[int] = None
    loss_since_previous: Optional[int] = 0
    attributed_event: str = ""
    independent_application: bool = False


def inspect(s):
    notes = []
    derived = None
    direct = s.reported if s.reported in PROTOCOL else None
    host = s.reported if s.reported in HOST_LABELS else None
    if s.reported and not (direct or host):
        notes.append("unknown_label")
    if s.scope == "atomic_abstract":
        values = (s.tec, s.rec)
        if any(x is not None and (type(x) is not int or x < 0) for x in values):
            notes.append("invalid_count")
        elif any(x is None for x in values):
            notes.append("missing_count")
        elif s.tec >= 256:
            derived = "bus_off"
        elif max(values) >= 128:
            derived = "passive"
        else:
            derived = "active"
    if direct and derived and direct != derived:
        state, basis = "conflict", "direct_vs_abstract"
    elif direct:
        state, basis = direct, "direct"
    elif derived and host != "stopped":
        state, basis = derived, "abstract"
    else:
        state, basis = "unknown", "none"
    return {
        "state": state, "basis": basis, "direct": direct, "derived": derived,
        "host": host, "notes": tuple(notes), "cause": "unknown",
        "event": s.attributed_event or None,
        "application": "separate_evidence" if s.independent_application else "unknown",
    }


def compare(a, b):
    out = {"basis": "comparable", "coverage": "unknown", "tec_net": None,
           "rec_net": None, "notices_added": None, "notice_scope": "unknown",
           "transition_history": "unknown"}
    for field, failure in (
        ("node", "wrong_node"), ("controller", "wrong_controller"),
        ("generation", "controller_generation_change"),
        ("stream", "collector_generation_change"), ("clock", "clock_change"),
    ):
        left, right = getattr(a, field), getattr(b, field)
        if not left or not right:
            out["basis"] = "identity_or_clock_missing"
            return out
        if left != right:
            out["basis"] = failure
            return out
    if b.tick <= a.tick or b.seq <= a.seq:
        out["basis"] = "overlap_or_order_error"
        return out
    if b.seq > a.seq + 1 or (b.loss_since_previous is not None and
                             b.loss_since_previous > 0):
        out["coverage"] = "known_gap"
    elif b.loss_since_previous == 0:
        out["coverage"] = "adjacent_reports"
    if a.scope == b.scope == "atomic_abstract":
        for field in ("tec", "rec"):
            x, y = getattr(a, field), getattr(b, field)
            if type(x) is type(y) is int and min(x, y) >= 0:
                out[field + "_net"] = y - x
    if type(a.notices) is type(b.notices) is int and min(a.notices, b.notices) >= 0:
        if b.notices >= a.notices:
            out["notices_added"] = b.notices - a.notices
            out["notice_scope"] = "stored_diagnostics_only"
        else:
            out["notice_scope"] = "counter_discontinuity"
    return out


def check():
    a = Sample(tec=30, rec=10, scope="atomic_abstract", notices=8)
    b = replace(a, tec=35, rec=7, notices=11, tick=10, seq=1)
    rows = [
        (a, "state", "active"),
        (replace(a, tec=127, rec=127), "state", "active"),
        (replace(a, tec=128, rec=127), "state", "passive"),
        (replace(a, tec=127, rec=128), "state", "passive"),
        (replace(a, tec=255, rec=0), "state", "passive"),
        (replace(a, tec=256, rec=0), "state", "bus_off"),
        (replace(a, tec=0, rec=256), "state", "passive"),
        (replace(a, tec=0, rec=256, reported="bus_off"), "state", "conflict"),
        (replace(a, tec=256, rec=256, reported="bus_off"), "basis", "direct"),
        (replace(a, tec=0, reported="bus_off", scope="limited"), "state", "bus_off"),
        (Sample(reported="bus_off"), "state", "bus_off"),
        (Sample(reported="warning"), "state", "unknown"),
        (replace(a, reported="warning"), "host", "warning"),
        (replace(a, reported="warning"), "state", "active"),
        (replace(a, reported="stopped"), "state", "unknown"),
        (replace(a, tec=None), "notes", ("missing_count",)),
        (replace(a, rec=-1), "notes", ("invalid_count",)),
        (replace(a, rec=True), "notes", ("invalid_count",)),
        (replace(a, scope="delayed"), "state", "unknown"),
        (Sample(reported="mystery"), "notes", ("unknown_label",)),
        (Sample(reported="bus_off"), "cause", "unknown"),
        (Sample(reported="bus_off", attributed_event="observed-controller-timeout"),
         "event", "observed-controller-timeout"),
        (Sample(reported="bus_off", attributed_event="observed-controller-timeout"),
         "cause", "unknown"),
        (Sample(reported="active"), "application", "unknown"),
        (Sample(reported="active", independent_application=True), "application", "separate_evidence"),
    ]
    pairs = [
        (b, "tec_net", 5),
        (b, "rec_net", -3),
        (b, "coverage", "adjacent_reports"),
        (b, "notices_added", 3),
        (b, "notice_scope", "stored_diagnostics_only"),
        (b, "transition_history", "unknown"),
        (replace(b, seq=3), "coverage", "known_gap"),
        (replace(b, seq=3), "tec_net", 5),
        (replace(b, loss_since_previous=1), "coverage", "known_gap"),
        (replace(b, loss_since_previous=None), "coverage", "unknown"),
        (replace(b, generation="fresh"), "basis", "controller_generation_change"),
        (replace(b, generation="fresh"), "tec_net", None),
        (replace(b, stream="fresh"), "basis", "collector_generation_change"),
        (replace(b, stream="fresh"), "notices_added", None),
        (replace(b, controller="other"), "basis", "wrong_controller"),
        (replace(b, node="other"), "basis", "wrong_node"),
        (replace(b, clock="other"), "basis", "clock_change"),
        (replace(b, clock=""), "basis", "identity_or_clock_missing"),
        (replace(b, tick=0), "basis", "overlap_or_order_error"),
        (replace(b, seq=0), "basis", "overlap_or_order_error"),
        (replace(b, notices=6), "notice_scope", "counter_discontinuity"),
        (replace(b, notices=None), "notices_added", None),
        (replace(b, tec=30), "tec_net", 0),
        (replace(b, tec=30), "transition_history", "unknown"),
        (replace(b, scope="limited"), "tec_net", None),
        (replace(b, scope="limited"), "notices_added", 3),
        (replace(b, rec=None), "tec_net", 5),
        (replace(b, rec=None), "rec_net", None),
    ]
    for s, field, expected in rows:
        assert inspect(s)[field] == expected, (s, field, inspect(s))
    for s, field, expected in pairs:
        assert compare(a, s)[field] == expected, (s, field, compare(a, s))
    checks = 0
    for tx in (0, 1, 126, 127, 128, 129, 254, 255, 256, 257):
        for rx in (0, 126, 127, 128, 129, 255, 256, 257):
            expected = (
                ("active" if rx < 128 else "passive") if tx < 128
                else ("passive" if tx < 256 else "bus_off")
            )
            assert inspect(replace(a, tec=tx, rec=rx))["state"] == expected
            checks += 1
    print(f"PASS: {len(rows) + len(pairs)} fixed checks and {checks} boundary pairs")


if __name__ == "__main__":
    check()
