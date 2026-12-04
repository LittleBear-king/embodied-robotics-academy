"""Synthetic logical slot contracts. No byte encoding or I/O."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Slot:
    sent_role: str
    received_role: str


@dataclass(frozen=True)
class View:
    state: str
    values: tuple[str, ...] = ()
    status: tuple[str, ...] = ()


def layout(prefix, waiting, count, tail):
    if (any(type(n) is not int for n in (prefix, waiting, count, tail))
            or min(prefix, count) <= 0 or min(waiting, tail) < 0):
        raise ValueError("expected a nonempty paper prefix and value group")
    slots = []
    for i in range(prefix + waiting + count + tail):
        sent = "ask" if i < prefix else "placeholder"
        if i < prefix + waiting:
            received = "ignore"
        elif i < prefix + waiting + count:
            received = "value"
        else:
            received = "status"
        slots.append(Slot(sent, received))
    return tuple(slots)


def select(plan, observed, aligned, scoped):
    if aligned is not True or scoped is not True:
        return View("unproved")
    if len(plan) != len(observed):
        return View("misaligned")
    groups = {"value": [], "status": []}
    for slot, value in zip(plan, observed):
        if slot.received_role != "ignore":
            if type(value) is not str or not value:
                return View("incomplete")
            groups[slot.received_role].append(value)
    return View("complete", tuple(groups["value"]), tuple(groups["status"]))
