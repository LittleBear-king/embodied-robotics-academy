import json
from pathlib import Path

CHECKS = ("current", "peak", "tree_events", "local_events")
IDENT = ("boot", "group", "generation", "scope")

def capacity(chain):
    if not chain:
        raise ValueError("empty chain")
    finite = [limit for limit, _ in chain if type(limit) is int]
    remain = [limit-current for limit, current in chain
              if type(limit) is int and type(current) is int]
    for limit, current in chain:
        if not (limit in ("max", None) or type(limit) is int and limit >= 0):
            raise ValueError("invalid limit")
        if current is not None and (type(current) is not int or current < 0):
            raise ValueError("invalid current")
    static = min(finite, default=None)
    head = min(remain, default=None)
    missing_limit = any(limit is None for limit, _ in chain)
    missing_current = any(type(limit) is int and current is None or limit is None
                          for limit, current in chain)
    admission = ("BLOCKED" if head is not None and head <= 0 else
                 "UNKNOWN" if missing_current else "FITS_MODEL")
    return [("UNKNOWN" if missing_limit else "FINITE" if finite else "NO_FINITE"),
            static, ("UNKNOWN" if missing_current else "KNOWN"), head, admission]

def difference(a, b, key):
    if key not in CHECKS:
        raise ValueError("unknown field")
    if any(not a.get(k) or a.get(k) != b.get(k) for k in IDENT):
        return ["IDENTITY", None]
    t, u = a.get("t"), b.get("t")
    if type(t) is not int or type(u) is not int or t >= u:
        return ["TIME", None]
    x, y = a.get(key), b.get(key)
    if type(x) is not int or type(y) is not int or min(x, y) < 0:
        return ["FIELD", None]
    if key != "current" and y < x:
        return ["REGRESSION", None]
    return [{"current":"NET", "peak":"HIGH_WATER_CHANGE",
             "tree_events":"EVENTS", "local_events":"EVENTS"}[key], y-x]

def rows():
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for name, chain, want in data["capacity"]:
        yield name, capacity(chain), want
    for name, a, b, key, want in data["windows"]:
        points = data["points"]
        yield name, difference({**data["identity"], **points[a]},
                               {**data["identity"], **points[b]}, key), want

if __name__ == "__main__":
    checks = list(rows())
    for name, got, want in checks:
        print(name, *got, "PASS" if got == want else "FAIL")
    raise SystemExit(any(got != want for _, got, want in checks))
