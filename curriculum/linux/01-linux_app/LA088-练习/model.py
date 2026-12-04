import json
from pathlib import Path


def measure(c, rows):
    seen = {}
    for key, generation, span, value in rows:
        if key not in c["planned"] or key in seen or generation != c["generation"] or span != c["span"]:
            return "bad-scope", None, None, None, None
        seen[key] = value
    ordered = sorted(v for v in seen.values() if v is not None)
    n = len(c["planned"])
    missing = n - len(ordered)
    rank = (n * c["p_num"] + c["p_den"] - 1) // c["p_den"]
    low = 0 if rank <= missing else ordered[rank - missing - 1]
    high = None if rank > len(ordered) else ordered[rank - 1]
    status = "reject" if low > c["limit"] else "hold" if high is None or high > c["limit"] else "paper-within"
    return status, rank, missing, low, high


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    data = load()
    c = data["contract"]
    for mode, patch in data["modes"].items():
        rows = [[k, c["generation"], c["span"], patch.get(k, v)] for k, v in zip(c["planned"], data["values"])]
        status, rank, missing, low, high = measure(c, rows)
        print(f"{mode}: {status}; planned={len(c['planned'])} rank={rank} missing={missing} bounds=[{low},{high}]")
