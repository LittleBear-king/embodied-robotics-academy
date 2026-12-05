"""Only classification of five synthetic facts. No actions or input/output."""
from dataclasses import dataclass
from itertools import product

FIELDS = ("previous_holder", "later_holder", "departure", "planned", "bottom")


@dataclass(frozen=True)
class Witness:
    field: str
    attempt: str
    target: str
    era: int
    tick: int
    complete: bool
    fact: bool


@dataclass(frozen=True)
class Evidence:
    drop: str
    empty: str
    bottom: str
    docket: str


def archive(records):
    conditions = {}
    for r in records:
        if (r.field not in FIELDS or r.attempt != "a" or r.target != "card-a"
                or type(r.era) is not int or r.era != 3
                or type(r.tick) is not int or r.complete is not True
                or type(r.fact) is not bool):
            continue
        if r.tick not in ((1, 2) if r.field == FIELDS[0] else (3, 4)):
            continue
        old = conditions.setdefault(r.field, r.fact)
        if old != r.fact:
            return Evidence("conflict", "conflict", "conflict", "reconcile_evidence")
    possibles = []
    for world in product((False, True), repeat=5):
        if any(conditions[k] != v for k, v in zip(FIELDS, world) if k in conditions):
            continue
        pre, later, out, planned, bottom = world
        possibles.append((pre and not later and out and not planned,
                          not pre and not later, bottom))
    grades = tuple("proved" if all(col) else "ruled_out" if not any(col) else "unknown"
                   for col in zip(*possibles))
    if grades.count("proved") > 1:
        label = "multiple_review"
    elif "unknown" in grades:
        label = "more_evidence"
    elif "proved" in grades:
        label = ("loss_review", "acquisition_review", "contact_review")[grades.index("proved")]
    else:
        label = "no_named_case_proved"
    return Evidence(*grades, label)
