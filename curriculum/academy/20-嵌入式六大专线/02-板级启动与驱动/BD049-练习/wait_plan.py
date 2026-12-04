"""Fictional, integer-only planning decisions. Does not wait or retry."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    state: str
    marker: int | None


_TERMINAL = {"denied", "incompatible", "cancelled", "uncertain"}


def decide(state, now, deadline, cost, credits, delay):
    if state not in _TERMINAL | {"ready", "pending", "retryable"}:
        raise ValueError("unknown paper evidence")
    if any(type(x) is not int or x < 0 for x in (now, deadline, cost, credits, delay)):
        raise ValueError("expected nonnegative paper integers")
    if state in _TERMINAL:
        return Decision(state, None)
    if now > deadline:
        return Decision("expired", None)
    if state == "ready":
        return Decision("record-ready", None)
    if state == "retryable" and credits == 0:
        return Decision("attempts-exhausted", None)
    marker = now + delay
    if marker + cost > deadline:
        return Decision("no-window", None)
    if state == "pending":
        return Decision("await", marker)
    return Decision("retry-candidate" if delay else "review-ready", marker)
