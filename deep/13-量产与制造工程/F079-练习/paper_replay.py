"""Append-only synthetic freeze and rollback log. No real rollback, access or environment."""
from dataclasses import dataclass

KNOWN_SNAPSHOTS = {"old-record": "paper-old", "new-record": "paper-new"}


@dataclass(frozen=True)
class State:
    view: str = "paper-new"
    frozen: bool = False
    retained: frozenset = frozenset()
    unresolved: frozenset = frozenset()
    events: tuple = ()


def advance(base, event):
    name, arg = event
    v, f, retained, disputes = base.view, base.frozen, base.retained, base.unresolved
    if name == "freeze" and arg is None and not f:
        f = True
    elif name == "retain" and f and arg in KNOWN_SNAPSHOTS and arg not in retained:
        retained = retained | {arg}
    elif name == "register-conflict" and f and arg == "different-paper-claims" and arg not in disputes:
        disputes = disputes | {arg}
    elif (name == "restore-paper-view" and f and arg in KNOWN_SNAPSHOTS
          and retained == KNOWN_SNAPSHOTS.keys() and v != KNOWN_SNAPSHOTS[arg]):
        v = KNOWN_SNAPSHOTS[arg]
    else:
        raise ValueError("paper prerequisites or order not met")
    return State(v, f, retained, disputes, base.events + (event,))


def replay(events):
    out = State()
    for event in events:
        out = advance(out, event)
    return out


def verify():
    freeze = ("freeze", None)
    old = ("retain", "old-record")
    new = ("retain", "new-record")
    conflict = ("register-conflict", "different-paper-claims")
    restore = ("restore-paper-view", "old-record")
    events = (freeze, new, old, conflict, restore)
    before = replay(events[:-1])
    after = replay(events)
    hand = State("paper-old", True, frozenset(("old-record", "new-record")),
                 frozenset(("different-paper-claims",)), events)
    assert after == hand and before.view == "paper-new"
    assert after.events[:-1] == before.events and after.retained == before.retained
    assert after.unresolved == before.unresolved and after.frozen
    forward_again = advance(after, ("restore-paper-view", "new-record"))
    assert forward_again.view == before.view and forward_again.frozen and forward_again.events[:-1] == after.events
    assert forward_again.retained == after.retained and forward_again.unresolved == after.unresolved
    for denied in ((old, freeze), (freeze, old, restore), (freeze, restore),
                   (freeze, new, old, ("restore-paper-view", "unlisted")),
                   (freeze, old, old), events + (restore,)):
        try:
            replay(denied)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted bad synthetic order or role")
    print("PASS: independent final-state replay, previous history retained/read-only, dispute stays unresolved, bad orders denied")
    print("Paper-view only; no real rollback, equipment, process, factory or release.")


if __name__ == "__main__":
    verify()
