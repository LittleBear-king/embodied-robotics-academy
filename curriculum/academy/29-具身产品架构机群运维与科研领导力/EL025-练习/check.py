"""A bounded decision exercise on a fictional paper lesson, no actions."""
from dataclasses import dataclass, replace

@dataclass(frozen=True)
class Card:
    candidate_ok: bool | None
    shared_ok: bool | None
    earlier_ok: bool | None
    same_lesson: bool
    front_and_answers: bool
    review_slots: int
    slots_left: int

BASE = Card(False, True, True, True, True, 2, 2)

def classify(card):
    if card.shared_ok is not True:
        return "hold: common evidence"
    if card.candidate_ok is True:
        return "candidate eligible"
    if card.candidate_ok is None:
        return "hold: candidate unknown"
    if not (card.same_lesson and card.front_and_answers and card.earlier_ok is True):
        return "hold: fallback not witnessed"
    if card.review_slots > card.slots_left:
        return "hold: review window"
    return "earlier packet eligible"

def check(label, got, expected):
    if got != expected:
        raise AssertionError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

check("candidate issue with verified backup", classify(BASE), "earlier packet eligible")
check("time equality included", classify(replace(BASE, review_slots=2, slots_left=2)), "earlier packet eligible")
check("one slot too late", classify(replace(BASE, slots_left=1)), "hold: review window")
check("candidate passes", classify(replace(BASE, candidate_ok=True)), "candidate eligible")
check("candidate unknown not same as failed", classify(replace(BASE, candidate_ok=None)), "hold: candidate unknown")
check("common failure survives earlier choice", classify(replace(BASE, shared_ok=False)), "hold: common evidence")
check("common evidence unknown", classify(replace(BASE, shared_ok=None)), "hold: common evidence")
check("other lesson rejected", classify(replace(BASE, same_lesson=False)), "hold: fallback not witnessed")
check("front alone cannot prove coupled set", classify(replace(BASE, front_and_answers=False)), "hold: fallback not witnessed")
check("earlier status unknown", classify(replace(BASE, earlier_ok=None)), "hold: fallback not witnessed")
check("earlier status failed", classify(replace(BASE, earlier_ok=False)), "hold: fallback not witnessed")
check("passing candidate cannot substitute common evidence", classify(replace(BASE, candidate_ok=True, shared_ok=False)), "hold: common evidence")
