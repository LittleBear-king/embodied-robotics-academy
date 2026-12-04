"""Offline resource cards only."""
from pathlib import Path
import json

ORDER = "ABCDE"
USES = {"A": "BC", "B": "D", "C": "D", "D": "E", "E": ""}
VALUES = ("ok", "held", "unknown")


def rollback(failure, outcomes):
    if not isinstance(outcomes, dict):
        raise ValueError("outcomes")
    if failure is None:
        if outcomes:
            raise ValueError("commit outcomes")
        return dict(status="commit", transferred=ORDER, prior="old-untouched")
    if failure == "final":
        owned = ORDER
    elif isinstance(failure, str) and failure in list(ORDER):
        owned = ORDER[:ORDER.index(failure)]
    else:
        raise ValueError("failure")
    if set(outcomes) != set(owned) or any(v not in VALUES for v in outcomes.values()):
        raise ValueError("outcomes do not describe the acquired prefix")

    pending = set(owned)
    cleared, held, unknown, blocked = [], [], [], {}
    for node in reversed(owned):
        blockers = sorted(set(USES[node]) & pending)
        if blockers:
            blocked[node] = "".join(blockers)
        elif outcomes[node] == "ok":
            pending.remove(node)
            cleared.append(node)
        elif outcomes[node] == "held":
            held.append(node)
        else:
            unknown.append(node)
    return dict(status="pending" if pending else "clean", first=failure,
                released="".join(cleared), held="".join(held), unknown="".join(unknown),
                blocked=blocked, remaining="".join(sorted(pending)), acquired=owned,
                prior="old-untouched")


def main():
    for row in json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8")):
        try:
            report = rollback(row["failure"], row["outcomes"])
        except ValueError as exc:
            report = dict(status="invalid", reason=str(exc))
        print(json.dumps(dict(name=row["name"], **report), sort_keys=True))


if __name__ == "__main__":
    main()
