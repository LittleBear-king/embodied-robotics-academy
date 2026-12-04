import json
from pathlib import Path

ORDER = {"enter":0,"exit":1,"want":2,"point":3}


def replay(stop, events, complete=True):
    if not complete:
        return "unknown", None
    if any(op not in ORDER or not 0 <= tick < stop for tick,op in events):
        return "scope", None
    ordered = sorted(events,key=lambda e:(e[0],ORDER[e[1]]))
    depth = 0
    pending = None
    switches, blocked = [], []
    for tick,op in ordered:
        if op == "enter":
            depth += 1
        elif op == "exit":
            if not depth:
                return "underflow",None
            depth -= 1
        elif op == "want":
            if pending is None:
                pending=tick
        elif pending is not None:
            if depth:
                blocked.append([tick,depth])
            else:
                switches.append([pending,tick,tick-pending])
                pending=None
    return "known", {"switches":switches,"blocked":blocked,"pending_since":pending,"end_depth":depth}


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d=load()
    for name,rows in d["modes"].items():
        print(f"{name}: {replay(d['window'],d['events']+rows)}")
