import json
from pathlib import Path
import sys

# Independent paper ruler: counted observed spans; p95 is fourth of four
# completions. Deadline has three verified hits, two misses, two unscored.
rows = {
    "fast": ([True, True], 5, None, "pass"),
    "normal": ([True, True], 8, None, "pass"),
    "late": ([True, True], 11, None, "miss"),
    "stale_only": ([True, True], None, 14, "miss"),
    "early_cut": ([True, True], None, 6, "unknown"),
    "other_era": ([True, True], None, None, "uncomparable"),
    "retry": ([True, True], 9, None, "pass"),
    "resident_cache_miss": ([True, False], 12, None, "miss"),
    "not_resident_cache_ready": ([False, True], 13, None, "miss"),
    "neither": ([False, False], 16, None, "miss"),
}
fields = ("state", "latency", "cut_age", "result")
expected = {"budget": 9, "cases": {k: dict(zip(fields, row)) for k, row in rows.items()},
            "warm_warm": {"plan": 7, "given_completed": [5, 8, 9, 11], "p95_nearest_rank": 11,
                          "within_bounds": ["3/7", "5/7"]},
            "parallel": {"base": 10, "improve_short": 10, "improve_long": 7}}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent paper ledger differs")
print("independent paper ledger agrees")
