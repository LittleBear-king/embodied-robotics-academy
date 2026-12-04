"""Pure paper-case classification; no failure reproduction or device I/O."""
from dataclasses import dataclass

STAGES = ("binding","ready","handoff")
VALID = ("supported","contrary","unknown")

@dataclass(frozen=True)
class Fact:
    case: str
    stage: str
    status: str

@dataclass(frozen=True)
class Report:
    first_gap: str | None
    state: str
    prefix: tuple
    contrary: tuple
    unknown: tuple

def review(case, records):
    if type(case) is not str or not case or type(records) is not tuple:
        raise ValueError("unknown case or mutable records")
    collected = {}
    for record in records:
        if (type(record) is not Fact or record.case != case or record.stage not in STAGES
                or record.status not in VALID or record.stage in collected):
            raise ValueError("ill formed, repeated or mixed case")
        collected[record.stage] = record.status
    values = tuple(collected.get(s,"unknown") for s in STAGES)
    prefix = []
    for name, status in zip(STAGES,values):
        if status != "supported":
            break
        prefix.append(name)
    index = len(prefix)
    first = STAGES[index] if index < len(STAGES) else None
    grade = values[index] if first is not None else "synthetic_chain"
    return Report(first,grade,tuple(prefix),
                  tuple(s for s,v in zip(STAGES,values) if v=="contrary"),
                  tuple(s for s,v in zip(STAGES,values) if v=="unknown"))

EXAMPLES = (
    ("paper-A",(Fact("paper-A","binding","contrary"),)),
    ("paper-B",(Fact("paper-B","binding","supported"),Fact("paper-B","ready","supported"),
                Fact("paper-B","handoff","contrary"))),
    ("paper-C",(Fact("paper-C","binding","supported"),Fact("paper-C","ready","supported"))),
)
