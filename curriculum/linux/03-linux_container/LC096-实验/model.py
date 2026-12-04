import json
from pathlib import Path

CHANNELS = ("runtime", "route", "business")


def evaluate(rows, target, cutoff, max_age):
    if (type(cutoff) is not int or cutoff < 0 or type(max_age) is not int or max_age < 0
            or not valid_target(target)):
        raise ValueError("contract")
    cells = {ch: [] for ch in CHANNELS}
    foreign, late, ids = [], [], set()
    for r in rows:
        i, ch, key, event, seen, val = (r[f] for f in ("id", "channel", "target", "event", "seen", "value"))
        if (not isinstance(i, str) or not i or i in ids or ch not in cells or not valid_target(key)
                or type(event) is not int or type(seen) is not int or not 0 <= event <= seen
                or val not in ("yes", "no", "unknown")):
            raise ValueError("row")
        ids.add(i)
        if seen >= cutoff:
            late.append(i)
        elif tuple(key) != tuple(target):
            foreign.append(i)
        else:
            cells[ch].append((event, i, val))
    result = {}
    for ch, candidates in cells.items():
        if not candidates:
            result[ch] = ("missing", [], None)
            continue
        newest = max(r[0] for r in candidates)
        last = sorted(r for r in candidates if r[0] == newest)
        age = cutoff - newest
        status = ("stale" if age > max_age else
                  "conflict" if len({r[2] for r in last}) > 1 else last[0][2])
        result[ch] = (status, [r[1] for r in last], age)
    return result, sorted(foreign), sorted(late)


def valid_target(target):
    return isinstance(target, (list, tuple)) and len(target) == 3 and all(isinstance(s, str) and s for s in target)


def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    f = fixture()
    for cutoff in (19, 20, 21):
        r = evaluate(f["rows"], f["target"], cutoff, f["max_age"])
        print(cutoff, json.dumps(r, ensure_ascii=False))
