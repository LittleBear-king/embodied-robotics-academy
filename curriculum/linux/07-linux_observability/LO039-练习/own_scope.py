"""Only deliberately fabricated, in-memory observation cards."""
import argparse
import json
from collections import Counter
from dataclasses import dataclass, replace
from itertools import product


@dataclass(frozen=True)
class Card:
    ticket: str
    owner: str | None = "lab-team"
    env: str | None = "paper"
    service: str | None = "desk/duck"
    instance: str | None = "blue"
    epoch: int | None = 4
    tick: int | None = 10
    fields: tuple = ("latency",)
    state: str = "record"
    schema: str = "V1"
    number: int = 5


CARDS = (
    Card("A"),
    Card("B", tick=13, schema="V2", number=7000),
    Card("C", state="ack-loss"),
    Card("D", state="waiting"),
    Card("E", schema="V3"),
    Card("F", tick=19, schema="V2", number=0),
    Card("x1", owner="other-team"),
    Card("x2", env="production"),
    Card("x3", service="desk/painter"),
    Card("x4", instance="green"),
    Card("x5", epoch=3),
    Card("x6", tick=20),
    Card("x7", fields=("latency", "extra")),
    Card("x8", instance=None),
)
EXPECTED = frozenset("ABCDEF")
TARGET = ("lab-team", "paper", "desk/duck", "blue", 4)


def scoped(card):
    identity = (card.owner, card.env, card.service, card.instance, card.epoch)
    if any(given is not None and given != wanted
           for given, wanted in zip(identity, TARGET)):
        return "excluded-scope"
    if card.tick is not None and not 10 <= card.tick < 20:
        return "excluded-time"
    if not set(card.fields) <= {"latency"}:
        return "excluded-fields"
    if None in identity or card.tick is None:
        return "scope-unknown"
    return "admitted"


def interpret(card, reader):
    if card.state == "ack-loss":
        return "confirmed-loss", None
    if card.state == "waiting":
        return "pending", None
    if card.state != "record":
        raise ValueError("invalid evidence class")
    if card.schema == "V1":
        return "usable", card.number * 1000
    if card.schema == "V2" and reader == "new":
        return "usable", card.number
    return "unsupported", None


def replay(cards, reader):
    scope, dispositions = {}, {}
    for card in cards:
        if card.ticket in scope:
            raise ValueError("duplicate candidate key; do not silently overwrite")
        verdict = scoped(card)
        scope[card.ticket] = verdict
        if verdict == "admitted":
            if card.ticket not in EXPECTED:
                raise ValueError("unregistered admitted ticket")
            dispositions[card.ticket] = interpret(card, reader)
    if set(dispositions) != EXPECTED:
        raise ValueError("incomplete opportunity roster")
    return {"scope": scope, "scope_counts": dict(Counter(scope.values())),
            "tickets": dispositions,
            "ticket_counts": dict(Counter(k for k, _ in dispositions.values()))}


def verify(condition, label):
    if not condition:
        raise SystemExit(label)


def report():
    old = replay(CARDS, "old")
    new = replay(CARDS, "new")
    verify(old["scope"] == new["scope"], "reader changed scope")
    verify(new["scope_counts"] == {"admitted": 6, "excluded-scope": 5,
                                  "excluded-time": 1, "excluded-fields": 1,
                                  "scope-unknown": 1}, "wrong scope counts")
    verify(old["tickets"] == {"A": ("usable", 5000), "B": ("unsupported", None),
                              "C": ("confirmed-loss", None), "D": ("pending", None),
                              "E": ("unsupported", None), "F": ("unsupported", None)},
           "wrong old tickets")
    verify(new["tickets"] == {"A": ("usable", 5000), "B": ("usable", 7000),
                              "C": ("confirmed-loss", None), "D": ("pending", None),
                              "E": ("unsupported", None), "F": ("usable", 0)},
           "wrong new tickets")
    changed = [replace(c, number=99, schema="V1") if c.ticket.startswith("x") else c
               for c in CARDS]
    verify(replay(changed, "new") == new, "excluded payload changed results")
    verify(replay(tuple(reversed(CARDS)), "new") == new, "candidate order changed results")
    for broken in (CARDS + (CARDS[0],), CARDS[1:], CARDS + (Card("Z"),)):
        try:
            replay(broken, "new")
        except ValueError:
            continue
        raise SystemExit("damaged roster was accepted")
    # Independent oracle: complete accepted tuples form a finite whitelist.
    allowed = {(*TARGET, t, f) for t in range(10, 20) for f in ((), ("latency",))}
    grid = 0
    for row in product(("lab-team", "other-team", None), ("paper", "production"),
                       ("desk/duck", "desk/painter"), ("blue", "green", None),
                       (4, 3), (9, 10, 19, 20, None),
                       ((), ("latency",), ("latency", "extra"))):
        candidate = Card("A", *row)
        verify((scoped(candidate) == "admitted") == (row in allowed), "grid mismatch")
        grid += 1
    verify(grid == 1080, "wrong grid population")
    return {"assertion_groups": 7, "membership_grid": grid, "new": new, "old": old}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
