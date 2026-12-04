"""A sequential paper ledger, not a virtio emulator or live interface."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def replay(capacity, events, end):
    if type(capacity) is not int or capacity < 1 or type(end) is not int or end < 0:
        raise ValueError("bad limits")
    for tick, op, token, size in events:
        if type(tick) is not int or tick < 0 or type(size) is not int:
            raise ValueError("bad event data")
        if op in {"kick","notify"}:
            valid = token == "" and size == 0
        else:
            valid = isinstance(token, str) and bool(token) and (
                op == "offer" and size > 0 or op in {"used","reclaim"} and size == 0
            )
        if not valid:
            raise ValueError("bad event shape")
    pending, ready, reclaimed = {}, {}, set()
    seen, reported, declined = set(), [], []
    kicks = notifications = 0
    tick_before = -1
    for tick, op, token, size in sorted(events):
        if tick >= end:
            break
        if tick == tick_before:
            raise ValueError("ambiguous time")
        tick_before = tick
        if op == "offer":
            if token in seen:
                raise ValueError("repeated token")
            seen.add(token)
            free = capacity - sum(pending.values()) - sum(ready.values())
            if size > free:
                declined.append(token)
            else:
                pending[token] = size
        elif op == "used":
            if token not in pending:
                raise ValueError("used without publication")
            ready[token] = pending.pop(token)
            reported.append(token)
        elif op == "reclaim":
            if token not in ready:
                raise ValueError("reclaim without used")
            del ready[token]
            reclaimed.add(token)
        elif op == "kick":
            kicks += 1
        else:
            notifications += 1
    return (capacity - sum(pending.values()) - sum(ready.values()),
            tuple(sorted(pending)), tuple(sorted(ready)), tuple(sorted(reclaimed)),
            tuple(declined), tuple(reported), kicks, notifications)

if __name__ == "__main__":
    d = load()
    for end in (4, 8, 10, 13):
        print(end, replay(d["capacity"], d["events"], end))
    print("real_virtio_measurement=NOT_RUN")
