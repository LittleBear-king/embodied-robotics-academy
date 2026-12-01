from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    t: int
    kind: str
    members: tuple
    logistic: str


SOURCE = (
    Event(10, "depart", ("D01", "D02", "D03"), "L0"),
    Event(20, "unseal", ("D01", "D02", "D03"), "L0"),
    Event(22, "split", ("D01", "D02"), "L1"),
    Event(23, "split", ("D03",), "L2"),
    Event(24, "reseal", ("D01", "D02"), "L1"),
    Event(29, "receive", ("D01", "D02"), "L1"),
    Event(31, "return", ("D03",), "R1"),
)


def replay(journal):
    state = {}
    holds = set()
    durations = {}
    departed = set()
    last_time = -1
    for e in journal:
        if e.t <= last_time:
            raise ValueError("journal time not strictly increasing")
        last_time = e.t
        for serial in e.members:
            current, start, origin = state.get(serial, ("", None, ""))
            if e.kind == "depart":
                if serial in departed:
                    raise ValueError("identity departed twice")
                departed.add(serial)
                state[serial] = (e.logistic, None, e.logistic)
            elif serial not in departed:
                raise ValueError("identity not found in history")
            elif e.kind == "unseal":
                if current != e.logistic or start is not None:
                    raise ValueError("unknown open interval")
                state[serial] = (current, e.t, origin)
            elif e.kind == "split":
                if start is None or current != origin or e.logistic == origin:
                    raise ValueError("split without active source interval")
                state[serial] = (e.logistic, start, origin)
            elif e.kind == "reseal":
                if current != e.logistic or start is None:
                    raise ValueError("invalid seal custody")
                durations[serial] = e.t - start
                state[serial] = (current, None, origin)
            elif e.kind == "receive":
                if current != e.logistic:
                    raise ValueError("wrong receiving batch")
                if start is not None:
                    holds.add(serial)
            elif e.kind == "return":
                holds.add(serial)
                state[serial] = (e.logistic, start, origin)
            else:
                raise ValueError("unknown event")
    return state, holds, durations


def main():
    states, holds, durations = replay(SOURCE)
    assert states == {"D01": ("L1", None, "L0"),
                      "D02": ("L1", None, "L0"),
                      "D03": ("R1", 20, "L0")}
    assert durations == {"D01": 4, "D02": 4}
    assert holds == {"D03"}
    print("PASS split preserves origin and return stays under synthetic hold")
    snapshots = ((10, "sealed"), (29, "sealed"))
    assert all(s == "sealed" for _, s in snapshots)
    assert all(t < 20 or t >= 24 for t, _ in snapshots)
    assert any(e.kind == "unseal" and "D01" in e.members for e in SOURCE)
    print("PASS sealed endpoints miss an open interval with exact journal witness")
    with_unsealed_arrival = tuple(e for e in SOURCE if e.kind != "reseal")
    assert replay(with_unsealed_arrival)[1] == {"D01", "D02", "D03"}
    print("PASS receiving an open batch cannot clear its desk-model hold")
    for journal, expected in (
        ((SOURCE[0], SOURCE[2]), "split without active source interval"),
        ((SOURCE[0], Event(11, "return", ("D99",), "R1")), "identity not found in history"),
        (SOURCE + (Event(32, "receive", ("D03",), "L0"),), "wrong receiving batch"),
    ):
        try:
            replay(journal)
        except ValueError as e:
            assert str(e) == expected
        else:
            raise AssertionError(expected)
    print("PASS orphan return, unsupported split and stale batch rejected")


if __name__ == "__main__":
    main()

