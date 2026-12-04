import json
from pathlib import Path

def replay(events):
    cached = 0
    finished = 0
    inflight = None
    rows = []
    for kind, version in events:
        if kind == "edit" and version > cached:
            cached = version
            status = "cached"
        elif kind == "read":
            status = "cache-read"
        elif kind == "submit" and inflight is None and cached > finished and version == cached:
            inflight = version
            status = "submitted"
        elif kind in ("complete","fail") and inflight == version:
            if kind == "complete":
                finished = max(finished, version)
                status = "completed"
            else:
                status = "reported-failure"
            inflight = None
        elif kind == "stable":
            status = "durability-out-of-model"
        else:
            status = "unmatched-event"
        rows.append((status,cached,finished,inflight,cached > finished))
    return rows

def fixtures():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for name, events in fixtures().items():
        print(name)
        for i, row in enumerate(replay(events), 1):
            print(i,*row)
