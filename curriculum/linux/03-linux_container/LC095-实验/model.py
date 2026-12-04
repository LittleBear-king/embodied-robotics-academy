import json
from pathlib import Path

STAGES = ("authority", "snapshot", "converged", "business", "effects")


def evaluate(rows, key, restart, end, deadline):
    if (not all(type(x) is int and x >= 0 for x in (restart, end, deadline))
            or end <= restart or len(key) != 4 or not all(isinstance(x, str) and x for x in key)):
        raise ValueError("invalid contract")
    groups = {stage: [] for stage in STAGES}
    ids, foreign, excluded = set(), [], []
    for row in rows:
        ident, at, kind, subject, ok = (row[k] for k in ("id", "at", "kind", "key", "ok"))
        if (not isinstance(ident, str) or not ident or ident in ids or type(at) is not int or at < 0
                or kind not in groups or type(ok) is not bool or len(subject) != 4
                or not all(isinstance(x, str) and x for x in subject)):
            raise ValueError("invalid observation")
        ids.add(ident)
        if not restart <= at < end:
            excluded.append(ident)
        elif tuple(subject) != tuple(key):
            foreign.append(ident)
        else:
            groups[kind].append((ident, at, ok))
    last = restart - 1
    used = {}
    for kind in STAGES:
        entries = groups[kind]
        if len(entries) > 1:
            status = "ambiguous"
        elif not entries:
            status = "missing"
        elif not entries[0][2]:
            status = "negative"
        elif entries[0][1] <= last:
            status = "out-of-order"
        else:
            ident, last, _ = entries[0]
            used[kind] = (ident, last)
            continue
        return status, kind, None, used, sorted(foreign), sorted(excluded)
    elapsed = last - restart
    return ("on-time" if elapsed <= deadline else "late"), None, elapsed, used, sorted(foreign), sorted(excluded)


def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    x = fixture()
    for end in (11, 12, x["end"]):
        result = evaluate(x["observations"], x["target"], x["restart"], end, x["deadline"])
        print(end, json.dumps(result, ensure_ascii=False))
