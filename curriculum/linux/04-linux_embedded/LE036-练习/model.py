"""Fictional acquisition and registration ledger, not a host-resource tool."""
import json
from pathlib import Path

RESOURCES = "ABCD"
MARKS = ("before", "enlist", "ok")


def prepare(cards, permit):
    if (not isinstance(cards, (list, tuple)) or len(cards) != len(RESOURCES)
            or any(c not in MARKS for c in cards) or type(permit) is not bool):
        raise ValueError("invalid paper card")
    started, acquired, stack, cleanup, trace = [], [], [], [], []
    cause = None
    for node, mode in zip(RESOURCES, cards):
        started.append(node)
        trace.append(("try", node))
        if mode == "before":
            cause = (node, "before")
            break
        acquired.append(node)
        trace.append(("acquired", node))
        if mode == "enlist":
            cause = (node, "enlist")
            cleanup.append(("reset", node))
            trace.append(cleanup[-1])
            break
        stack.append(node)
        trace.append(("enlisted", node))
    finalize = cause is None
    if finalize and not permit:
        cause = ("outer", "denied")
    if cause is None:
        transferred = list(stack)
        trace.extend(("transfer", node) for node in transferred)
    else:
        transferred = []
        while stack:
            cleanup.append(("managed", stack.pop()))
            trace.append(cleanup[-1])
    return dict(status="transfer" if cause is None else "rollback", cause=cause,
                attempted=started, acquired=acquired, cleanup=cleanup, transferred=transferred,
                finalize_attempted=finalize, prior="untouched", trace=trace)


if __name__ == "__main__":
    cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for case in cases:
        report = prepare(case["cards"], case["permit"])
        print(json.dumps(dict(name=case["name"], **report), sort_keys=True))
