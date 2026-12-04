import argparse
from fractions import Fraction
import json
from pathlib import Path

LIMIT = 9
# process resident, dependency cache ready, origin, last audited tick, common era, observed replies
CASES = {
    "fast": (True, True, 10, 24, True, [(15, "job", 2, True)]),
    "normal": (True, True, 20, 34, True, [(28, "job", 2, True)]),
    "late": (True, True, 30, 44, True, [(41, "job", 2, True)]),
    "stale_only": (True, True, 40, 54, True, [(45, "job", 1, True)]),
    "early_cut": (True, True, 50, 56, True, []),
    "other_era": (True, True, 60, 74, False, [(65, "job", 2, True)]),
    "retry": (True, True, 70, 84, True, [(72, "other", 2, True), (74, "job", 2, False),
                                       (79, "job", 2, True)]),
    "resident_cache_miss": (True, False, 90, 110, True, [(102, "job", 2, True)]),
    "not_resident_cache_ready": (False, True, 120, 140, True, [(133, "job", 2, True)]),
    "neither": (False, False, 150, 170, True, [(166, "job", 2, True)]),
}


def measure(resident, cache, origin, last, era, replies):
    if last < origin or any(not origin <= t <= last for t, *_ in replies):
        raise ValueError("invalid observation window")
    flags = [resident, cache]
    if not era:
        return {"state": flags, "latency": None, "cut_age": None, "result": "uncomparable"}
    usable = [t for t, key, version, ok in replies if key == "job" and version == 2 and ok]
    if usable:
        delay = min(usable) - origin
        return {"state": flags, "latency": delay, "cut_age": None, "result": "pass" if delay <= LIMIT else "miss"}
    age = last - origin
    return {"state": flags, "latency": None, "cut_age": age, "result": "miss" if age >= LIMIT else "unknown"}


def nearest_rank95(xs):
    return xs[(95 * len(xs) + 99)//100-1] if xs else None


def report():
    scored = {k: measure(*v) for k, v in CASES.items()}
    warm = [v for v in scored.values() if v["state"] == [True, True]]
    exact = sorted(v["latency"] for v in warm if v["latency"] is not None)
    passed = sum(v["result"] == "pass" for v in warm)
    missing = sum(v["result"] in ("unknown", "uncomparable") for v in warm)
    rate = [str(Fraction(c, len(warm))) for c in (passed, passed + missing)]
    parallel = {name: 2 + max(a, b) + 1 for name, (a, b) in
                {"base": (3, 7), "improve_short": (1, 7), "improve_long": (3, 4)}.items()}
    return {"budget": LIMIT, "cases": scored, "warm_warm": {"plan": len(warm), "given_completed": exact,
            "p95_nearest_rank": nearest_rank95(exact), "within_bounds": rate}, "parallel": parallel}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", type=Path, required=True)
    args = cli.parse_args()
    value = report()
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(value, sort_keys=True, indent=2) + "\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
