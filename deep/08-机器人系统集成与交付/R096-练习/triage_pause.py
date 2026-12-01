"""Read-only interpretation of synthetic records; not an incident tool."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent

def triage(row):
    if type(row.get("paused")) is not bool:
        return "invalid_pause_marker"
    if not row["paused"]:
        return "not_a_pause"
    fields = ("clock_ms", "cpu_ms", "queue_before", "queue_after", "producer_seq0", "producer_seq1", "viewer_seq0", "viewer_seq1")
    if any(name not in row for name in fields):
        return "insufficient"
    if any(type(row[name]) is not int or row[name] < 0 for name in fields):
        return "invalid_numeric"
    wall, active, q0, q1, p0, p1, v0, v1 = (row[name] for name in fields)
    if wall == 0 or active > wall or p1 < p0 or v1 < v0 or v0 > p0 or v1 > p1:
        return "invalid_interval"
    backlog = 4 * active <= wall and q1 > q0
    stale = p1 > p0 and v1 == v0
    return {
        (True, True): "compatible_with_both",
        (False, True): "stale_signature_only",
        (True, False): "backlog_signature_only",
        (False, False): "no_signature",
    }[backlog, stale]

if __name__ == "__main__":
    raw = json.loads((ROOT / "pause.json").read_text(encoding="utf-8"))
    for label, row in raw.items():
        print(label, triage(row))
