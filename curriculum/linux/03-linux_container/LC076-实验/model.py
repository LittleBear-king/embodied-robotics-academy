"""Pure paper overlay, never opens a real image or performs actual I/O."""
import json
from pathlib import Path

MODES = ("defer", "per_write", "flush_not_forwarded")

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def replay(backing, events, end, mode):
    if mode not in MODES or type(end) is not int or end < 0:
        raise ValueError("bad mode or cutoff")
    for tick, op, key, value in events:
        if type(tick) is not int or tick < 0 or not (
            op == "write" and key in backing and isinstance(value,str) and bool(value)
            or op == "read" and key in backing and value == ""
            or op == "flush" and key == "" and value == ""
        ):
            raise ValueError("bad event")
    stable, volatile, ledger = backing.copy(), {}, []
    prev = -1
    for tick, op, key, value in sorted(events):
        if tick >= end:
            break
        if tick == prev:
            raise ValueError("ambiguous ordering")
        prev = tick
        if op == "write":
            if mode == "per_write":
                stable[key] = value
            else:
                volatile[key] = value
            ledger.append([tick, "write-ack", key])
        elif op == "read":
            ledger.append([tick,"observed",volatile.get(key,stable[key])])
        elif mode == "flush_not_forwarded":
            ledger.append([tick,"flush-ack-only",""])
        else:
            stable.update(volatile)
            volatile.clear()
            ledger.append([tick,"boundary-attested",""])
    return {"live": stable | volatile, "after_paper_loss": stable, "ledger": ledger}

def report():
    d = load()
    for mode in MODES:
        for end in d["cutoffs"]:
            r = replay(d["backing"],d["events"],end,mode)
            print(mode, end, r["live"], r["after_paper_loss"])
        print("real_storage_measurement=NOT_RUN")

if __name__ == "__main__":
    report()
