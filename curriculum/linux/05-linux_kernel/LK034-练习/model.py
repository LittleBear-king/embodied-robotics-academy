import json
from pathlib import Path


def observe(c, row):
    if (row.get("task"),row.get("round")) != (c["task"],c["round"]):
        return "wrong-scope", None
    inputs = [row.get(key) for key in ("request","group","online")]
    if any(values is None for values in inputs):
        return "unknown-mask", None
    allowed = sorted(set.intersection(*(set(v) for v in inputs)))
    if any(set(v) - set(c["domain"]) for v in inputs):
        return "bad-domain", None
    observed = row.get("where")
    if observed is None:
        return ("empty" if not allowed else "no-run-evidence"), allowed
    if observed not in c["domain"]:
        return "bad-domain", None
    return ("fits" if observed in allowed else "outside"), allowed


def replay(c, rows):
    ticks=[row["tick"] for row in rows]
    if any(a>=b for a,b in zip(ticks,ticks[1:])):
        return "time-order", []
    return "timeline", [(r["tick"],*observe(c,r)) for r in rows]


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d=load()
    for mode,patch in d["modes"].items():
        rows=d["base"][:-1]+[dict(d["base"][-1],**patch)]
        print(f"{mode}: {replay(d['scope'],rows)}")
