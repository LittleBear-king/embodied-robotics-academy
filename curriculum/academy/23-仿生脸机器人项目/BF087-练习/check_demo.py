"""Independent fixed expectations, without importing the generator."""
import json
import sys
from pathlib import Path

EXPECTED = {
    "moves": ("TRACKING", 3, [], [0, 4, 8], 8, 8, 0),
    "flat_new": ("OBSERVED_STALL_SIGNATURE", 3, [], [0, 0, 0], 0, 0, 8),
    "flat_replayed": ("UNKNOWN_COVERAGE", 1, [4, 6], None, None, None, None),
    "hold": ("HOLD", 3, [], [0, 0, 0], 0, 0, 0),
    "hold_wrong": ("TRACKING_MISMATCH", 3, [], [0, 0, 0], 0, 0, 3),
    "before_due": ("NOT_DUE", 2, [6], None, None, None, None),
    "delayed": ("UNKNOWN_COVERAGE", 2, [6], None, None, None, None),
    "delayed_review": ("OBSERVED_STALL_SIGNATURE", 3, [], [0, 0, 0], 0, 0, 8),
    "wrong_epoch": ("UNKNOWN_COVERAGE", 0, [2, 4, 6], None, None, None, None),
    "receipt_echo": ("UNKNOWN_COVERAGE", 0, [2, 4, 6], None, None, None, None),
    "jitter_boundary": ("OBSERVED_STALL_SIGNATURE", 3, [], [0, 1, 0], 0, 1, 8),
    "returned": ("TRACKING_MISMATCH", 3, [], [0, 5, 0], 0, 5, 8),
    "conflict": ("UNKNOWN_CONFLICT", 3, [], None, None, None, None),
    "another_id_same_slot": ("UNKNOWN_CONFLICT", 4, [], None, None, None, None),
    "within_tolerance": ("TRACKING", 3, [], [1, 3, 7], 6, 6, 1),
    "under_excitation": ("TRACKING_MISMATCH", 3, [], [0, 0, 0], 0, 0, 3),
    "shifted_plateau": ("TRACKING_MISMATCH", 3, [], [8, 8, 8], 0, 0, 0),
    "reverse_order": ("TRACKING", 3, [], [0, 4, 8], 8, 8, 0),
}
FIELDS = ("status", "sample_count", "missing", "values", "delta", "span", "residual")


def verify(doc):
    rows = doc["results"]
    if doc["kind"] != "BF087-paper-v1" or [r["case"] for r in rows] != list(EXPECTED):
        raise ValueError("fixture identity or case ordering")
    for r in rows:
        if tuple(r[k] for k in FIELDS) != EXPECTED[r["case"]] or r["naive_green"] is not True:
            raise ValueError("hand oracle disagrees: " + r["case"])
        c = r["commands"]
        if r["demand"] != c[2] - c[0]:
            raise ValueError("command subtraction")
        slots = {2: set(), 4: set(), 6: set()}
        ids = {}
        for z in r["observations"]:
            t, a = z["t"], z["arrival"]
            if not (z["role"] == "observed" and z["epoch"] == 7 and 0 <= t <= a <= r["now"]):
                continue
            if t in slots:
                slots[t].add(z["identity"])
            ids.setdefault(z["identity"], set()).add((t, z["x"]))
        if len(ids) != r["sample_count"]:
            raise ValueError("sample count disagrees")
        if r["values"] is not None:
            if any(len(s) != 1 for s in slots.values()) or any(len(p) != 1 for p in ids.values()):
                raise ValueError("ambiguous evidence assigned numerical values")
            if [next(iter(ids[next(iter(s))]))[1] for s in slots.values()] != r["values"]:
                raise ValueError("raw evidence disagrees")
    if rows[6]["observations"] != rows[7]["observations"] or (rows[6]["now"], rows[7]["now"]) != (6, 7):
        raise ValueError("retrospective comparison invalid")
    print("BF087 PASS: 18 synthetic cards; heartbeat is not observation")


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else Path(__file__).parent / "demo/report.json"
    verify(json.loads(path.read_text(encoding="utf-8")))
