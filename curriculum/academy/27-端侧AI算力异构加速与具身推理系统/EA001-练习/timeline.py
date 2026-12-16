"""Pure paper events; decision labels only, never an action."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Row:
    epoch: str
    trace: str
    stage: str
    tick: int
    reference: str
    label: str


STAGES = ("observe", "resolve", "render")
ORDER = (("observe", "resolve"), ("resolve", "render"))


def need(ok, why):
    if not ok:
        raise ValueError(why)


def audit(rows, epoch, trace):
    found = {}
    rejected = duplicates = 0
    for row in rows:
        if (row.epoch, row.trace) != (epoch, trace):
            rejected += 1
            continue
        need(row.stage in STAGES, "unknown stage")
        if row.stage in found:
            need(found[row.stage] == row, "conflicting stage")
            duplicates += 1
        else:
            found[row.stage] = row
    if any(stage not in found for stage in STAGES):
        return "incomplete", None, rejected, duplicates
    observation = found["observe"]
    if any(row.reference != observation.reference for row in found.values()):
        return "wrong reference", None, rejected, duplicates
    if any(found[a].tick >= found[b].tick for a, b in ORDER):
        return "invalid order", None, rejected, duplicates
    if found["resolve"].label != found["render"].label:
        return "label mismatch", None, rejected, duplicates
    return "paper label traced", found["render"].label, rejected, duplicates


def main():
    base = [
        Row("G", "X", "render", 8, "paper-a", "blue-dot"),
        Row("G", "X", "observe", 2, "paper-a", "raw-card"),
        Row("G", "X", "resolve", 5, "paper-a", "blue-dot"),
        Row("G", "X", "resolve", 5, "paper-a", "blue-dot"),
        Row("Old", "X", "render", 7, "paper-a", "blue-dot"),
    ]
    expect = ("paper label traced", "blue-dot", 1, 1)
    need(audit(base, "G", "X") == expect, "complete paper witness")
    need(audit(base[::-1], "G", "X") == expect, "record permutation")
    cases = [
        ([r for r in base if (r.epoch, r.stage) != ("G", "render")], "incomplete"),
        ([Row("G", "X", "render", 8, "other", "blue-dot")] + base[1:], "wrong reference"),
        ([Row("G", "X", "render", 5, "paper-a", "blue-dot")] + base[1:], "invalid order"),
        ([Row("G", "X", "render", 8, "paper-a", "orange-dot")] + base[1:], "label mismatch"),
    ]
    for rows, result in cases:
        need(audit(rows, "G", "X") == (result, None, 1, 1), result)
    try:
        audit(base + [Row("G", "X", "resolve", 6, "paper-a", "blue-dot")], "G", "X")
    except ValueError as err:
        need(str(err) == "conflicting stage", "wrong conflict response")
    else:
        raise RuntimeError("conflicting stage not rejected")
    print("paper label traced: blue-dot; one foreign row, one duplicate; permutation unchanged")
    print("negatives: incomplete, wrong reference, invalid order, label mismatch, conflicting stage")
    print("authored ticks only; no action, model, device, network or timing capture")


if __name__ == "__main__":
    main()
