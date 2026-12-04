"""Offline queue arithmetic on fixed cards; does not query the system."""
import json
from pathlib import Path


def schedule(rows, policy):
    if policy not in ("global", "domain", "pool"):
        raise ValueError("policy")
    seen = set()
    available = (0, 0)
    tail = {}
    result = {}
    previous = 0
    for row in rows:
        if set(row) != {"id", "domain", "arrival", "cost", "deadline"}:
            raise ValueError("fields")
        key, domain = row["id"], row["domain"]
        if type(key) is not str or not key or key in seen:
            raise ValueError("id")
        if domain not in ("face", "eye"):
            raise ValueError("domain")
        a, cost, deadline = (row[name] for name in ("arrival", "cost", "deadline"))
        if any(type(n) is not int for n in (a, cost, deadline)):
            raise ValueError("type")
        if a < previous or cost <= 0 or deadline < a:
            raise ValueError("window/order")
        previous = a
        seen.add(key)
        if policy == "pool":
            seat = min(range(2), key=lambda i: (max(a, available[i]), i))
            start = max(a, available[seat])
            end = start + cost
            available = tuple(end if i == seat else t for i, t in enumerate(available))
        else:
            bucket = domain if policy == "domain" else "all"
            start = max(a, tail.get(bucket, 0))
            end = start + cost
            tail[bucket] = end
        result[key] = {"start": start, "end": end, "wait": start - a,
                       "late": end > deadline}
    return result


if __name__ == "__main__":
    cards = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps({k: schedule(cards, k) for k in ("global", "domain", "pool")},
                     ensure_ascii=False, sort_keys=True))
