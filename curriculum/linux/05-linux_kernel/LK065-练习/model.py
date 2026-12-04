"""Immutable teaching cards for lifetime accounting, not memory or native references."""
import json
from pathlib import Path


def assess(row):
    if set(row) != {"id", "generation", "events"}:
        raise ValueError("fields")
    key, schedule = row["generation"], row["events"]
    if (type(row["id"]) is not str or not row["id"] or type(key) is not int or
            key < 1 or type(schedule) is not list):
        raise ValueError("contract")
    state = "open"
    held, issued = set(), set()
    history = []
    for event in schedule:
        if type(event) is not list or len(event) != 3:
            raise ValueError("shape")
        action, generation, ticket = event
        if (action not in ("get", "put", "use", "close", "settle") or
                type(generation) is not int or generation < 1):
            raise ValueError("event")
        if action in ("get", "put", "use"):
            if type(ticket) is not str or not ticket:
                raise ValueError("ticket")
        elif ticket is not None:
            raise ValueError("unexpected ticket")
        if generation != key:
            outcome = "foreign"
        elif action == "get":
            if state != "open":
                outcome = "closed"
            elif ticket in issued:
                outcome = "known_ticket"
            else:
                held.add(ticket)
                issued.add(ticket)
                outcome = "got"
        elif action in ("use", "put"):
            if ticket not in held:
                outcome = "no_ticket"
            elif action == "use":
                outcome = "used"
            else:
                held.remove(ticket)
                outcome = "returned"
        elif action == "close":
            if state != "open":
                outcome = "closed"
            else:
                state = "draining"
                outcome = "unpublished"
        else:
            if state == "finalized":
                outcome = "already_final"
            elif state == "open" or held:
                outcome = "not_ready"
            else:
                state = "finalized"
                outcome = "finalized"
        history.append(dict(outcome=outcome, stage=state, count=int(state == "open") + len(held)))
    return dict(stage=state, held=sorted(held), count=int(state == "open") + len(held), history=history)


def audit(rows):
    out = {}
    for row in rows:
        result = assess(row)
        if row["id"] in out:
            raise ValueError("duplicate id")
        out[row["id"]] = result
    return out


if __name__ == "__main__":
    p = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(p.read_text(encoding="utf-8"))), sort_keys=True))
