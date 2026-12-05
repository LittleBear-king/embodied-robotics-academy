"""Independent literal paper table, no imports from lab.py."""
from collections import Counter
from json import loads
from pathlib import Path
from sys import argv

paper = [
    ("intact", True, True, "supported", ["3/4","3/4"]),
    ("three_abandoned", True, True, "unresolved", ["1/4","1"]),
    ("two_definite_failures", True, True, "contradicted", ["1/4","1/2"]),
    ("threshold_at_upper", True, True, "unresolved", ["1/2","3/4"]),
    ("same_bytes_wrong_oracle", True, True, "oracle_disagreement", None),
    ("threshold_shift", True, True, "scope_mismatch", None),
    ("unavailable", False, False, "artifact_missing", None),
    ("looks_successful_but_unexecuted", True, False, "not_replayed", None),
    ("duplicate", True, True, "invalid_card", None),
    ("orphan", True, True, "invalid_card", None),
    ("bool_not_grade", True, True, "invalid_card", None),
]
keys = ("name", "available", "replay_matched", "status", "interval")
want = {"cards":[dict(zip(keys, row)) for row in paper], "histogram": dict(Counter(row[3] for row in paper))}
if loads(Path(argv[1]).read_text(encoding="utf-8")) != want:
    raise SystemExit("X087 paper oracle mismatch")
print("X087 paper oracle passed")
