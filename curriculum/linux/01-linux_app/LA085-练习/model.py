import json
from pathlib import Path


def assess(c, r):
    if r.get("generation") is None:
        return "hold", [], ["generation"], None
    if r["generation"] != c["generation"]:
        return "reject", ["generation"], [], None
    fail, gap = [], []
    for field in ("declared", "resolved", "local"):
        actual = r.get(field)
        if actual is None:
            gap.append(field)
        elif actual != c["local"]:
            fail.append(field)
    effective = None
    ancestors = r.get("ancestors")
    if ancestors is None:
        gap.append("ancestors")
    elif r.get("local") is not None:
        effective = min([r["local"], *ancestors])
    behavior = r.get("behavior")
    if behavior is None:
        gap.append("behavior")
    elif behavior != ("allow" if c["stress"] <= c["local"] else "deny"):
        fail.append("behavior")
    if behavior is not None and effective is not None:
        if behavior != ("allow" if c["stress"] <= effective else "deny"):
            fail.append("inconsistent")
    status = "reject" if fail else ("hold" if gap else "paper-pass")
    return status, fail, gap, effective


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    case = load()
    for name, patch in case["modes"].items():
        row = dict(case["baseline"], **patch)
        status, failed, missing, effective = assess(case["contract"], row)
        print(f"{name}: {status}; declared={row['declared']} resolved={row['resolved']} local={row['local']} effective={effective} synthetic={row['behavior']} failed={failed} missing={missing}")
