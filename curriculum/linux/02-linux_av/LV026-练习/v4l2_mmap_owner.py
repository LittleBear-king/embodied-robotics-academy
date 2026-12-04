"""One in-memory V4L2 ownership model; optional eight-byte anonymous map."""
import argparse
import copy
import json
import mmap

CASES = ("copy-survives", "never-started", "failed-start", "wait-readers", "reuse-index", "map-only")
REJECT = {
    "unmapped-queue": (241, "queue-map"),
    "early-read": (242, "lease-order"),
    "early-dq": (243, "dq-order"),
    "leased-requeue": (244, "queue-readers"),
    "wrong-reader": (245, "reader"),
    "double-release": (246, "reader"),
    "unmap-queued": (247, "unmap-order"),
    "free-mapped": (248, "release-order"),
    "stop-with-reader": (249, "stop-readers"),
    "stale-generation": (250, "frame-token"),
    "wrong-grant": (251, "slot-index"),
    "failed-start-dq": (252, "dq-order"),
}
SCOPE = ("paper-node", "capture", "mmap")
T1 = (1, 1, 0, 1)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def row(action, **data):
    return dict(action=action, **data)


def setup(pool, granted=1):
    return [row("allocate", pool=pool, requested=3, granted=granted)] + [
        row("map", index=i) for i in range(granted)]


def fetch(pool):
    return [row("queue", index=0), row("start", ok=True), row("driver-done", index=0),
            row("notify"), row("dequeue", index=0, sequence=0, timestamp=25+pool,
                               data_offset=1, bytesused=5, length=8)]


def finish(count):
    return [row("stop-intent"), row("streamoff")] + [
        row("unmap", index=i) for i in range(count)] + [row("free")]


def fixture(name):
    start = setup(1)
    if name == "map-only":
        return start
    if name in ("never-started", "failed-start"):
        return start + [row("queue", index=0)] + ([row("start", ok=False)] if
                name == "failed-start" else []) + finish(1)
    if name == "copy-survives":
        return setup(1, 2) + [row("queue", index=1)] + fetch(1) + [
            row("borrow", index=0, token=T1, reader="A"),
            row("read", index=0, token=T1, reader="A"),
            row("copy", index=0, token=T1, reader="A", label="saved"),
            row("release", index=0, token=T1, reader="A"),
            row("queue", index=0), row("driver-done", index=1),
        ] + finish(2) + [row("use-copy", label="saved", expected=(11,12,13,14))]
    if name == "wait-readers":
        return start + fetch(1) + [
            row("borrow", index=0, token=T1, reader="A"),
            row("borrow", index=0, token=T1, reader="B"),
            row("stop-intent"), row("wait-check", readers=2),
            row("release", index=0, token=T1, reader="A"), row("wait-check", readers=1),
            row("release", index=0, token=T1, reader="B"), row("wait-check", readers=0),
            row("streamoff"), row("unmap", index=0), row("free"),
        ]
    return start + fetch(1) + finish(1) + setup(2) + fetch(2) + finish(1)


def empty(step, generation, reason):
    return {"kind": "not_observed", "reason": reason, "step": step, "scope": SCOPE,
            "pool": generation, "index": None, "sequence": None, "timestamp": None,
            "time_kind": None, "data_offset": None, "bytesused": None, "token": None}


def audit(case, events):
    pool = stream = serial = lost = 0
    slots = []
    live = streaming = stopping = off = False
    trace, frames, waits, read_log = [], [], [], []
    copies = {}

    def readers():
        return sum(len(s["readers"]) for s in slots)

    def snapshot():
        return {"pool": pool, "stream": stream, "live": live, "streaming": streaming,
                "stopping": stopping, "off": off, "mapped": [i for i,s in enumerate(slots) if s["mapped"]],
                "owners": [s["owner"] for s in slots], "reader_count": readers()}

    for step, e in enumerate(events):
        op = e["action"]
        before = snapshot()
        if "index" in e:
            i = e["index"]
            check(live and 0 <= i < len(slots), "slot-index")
            s = slots[i]
        if op == "allocate":
            check(not live and e["pool"] == pool+1 and 0 < e["granted"] <= e["requested"] == 3,
                  "allocate-order")
            pool = e["pool"]
            slots = [dict(mapped=False, owner="idle", readers=set(), token=None, content=None)
                     for _ in range(e["granted"])]
            live, streaming, stopping, off = True, False, False, False
        elif op == "map":
            check(not streaming and not stopping and not s["mapped"] and s["owner"] == "idle", "map-order")
            s["mapped"] = True
            if i == 0:
                frames.append(empty(step, pool, "mapping-is-not-frame"))
        elif op == "queue":
            check(s["mapped"], "queue-map")
            check(s["owner"] in ("idle", "frame") and not stopping, "queue-order")
            check(not s["readers"], "queue-readers")
            s.update(owner="device", token=None, content=None)
        elif op == "start":
            check(live and not streaming and not stopping and
                  any(t["owner"] == "device" for t in slots), "start-order")
            if e["ok"]:
                streaming = True
                stream += 1
        elif op == "driver-done":
            check(streaming and s["owner"] == "device", "done-order")
            s["owner"] = "ready"
        elif op == "notify":
            check(streaming and any(t["owner"] == "ready" for t in slots), "notify-order")
            frames.append(empty(step, pool, "readiness-is-not-dequeue"))
        elif op == "dequeue":
            check(streaming and not stopping and s["mapped"] and s["owner"] == "ready", "dq-order")
            a,b,cap = (e[k] for k in ("data_offset", "bytesused", "length"))
            check(0 <= a < b <= cap == 8 and e["sequence"] >= 0 and e["timestamp"] >= 0, "frame-bounds")
            serial += 1
            token = (pool, stream, i, serial)
            base = 10+20*(pool-1)
            s.update(owner="frame", token=token, content=(tuple(base+j for j in range(cap)), a, b))
            frames.append(dict(kind="observed", step=step, scope=SCOPE, pool=pool, index=i,
                               sequence=e["sequence"], timestamp=e["timestamp"], time_kind="paper-step",
                               data_offset=a, bytesused=b, length=cap, token=token))
        elif op in ("borrow", "read", "copy", "release"):
            check(s["mapped"] and s["owner"] == "frame", "lease-order")
            check(e["token"] == s["token"], "frame-token")
            reader = e["reader"]
            if op == "borrow":
                check(not stopping and reader not in s["readers"], "borrow-order")
                s["readers"].add(reader)
            else:
                check(reader in s["readers"], "reader")
                if op == "release":
                    s["readers"].remove(reader)
                else:
                    storage, a, b = s["content"]
                    if op == "read":
                        read_log.append(dict(reader=reader, token=e["token"], sum=sum(storage[a:b])))
                    else:
                        check(e["label"] not in copies, "copy-label")
                        copies[e["label"]] = tuple(j for j in storage[a:b])
        elif op == "stop-intent":
            check(live and not stopping, "stop-order")
            stopping = True
        elif op == "wait-check":
            check(stopping and e["readers"] == readers(), "wait-count")
            waits.append(readers())
        elif op == "streamoff":
            check(live and stopping and not off, "stop-order")
            check(readers() == 0, "stop-readers")
            lost += sum(t["owner"] == "ready" for t in slots)
            for t in slots:
                t.update(owner="idle", token=None, content=None)
            streaming, off = False, True
        elif op == "unmap":
            check(off and s["mapped"] and s["owner"] == "idle" and not s["readers"], "unmap-order")
            s["mapped"] = False
        elif op == "free":
            check(live and off and not any(t["mapped"] for t in slots), "release-order")
            slots = []
            live = False
        elif op == "use-copy":
            check(not live and copies.get(e["label"]) == e["expected"], "owned-copy")
        else:
            raise ValueError("unknown-action")
        trace.append(dict(action=op, step=step, before=before, after=snapshot()))
    check(not live or case == "map-only", "no-cleanup")
    result = "MAPPED_IDLE" if live else "FREED"
    return {"case": case, "result": result, "scope": SCOPE, "trace": trace, "frames": frames,
            "copies": copies, "read_log": read_log, "waits": waits, "lost_ready": lost,
            "raw_steps": events}


def altered(name):
    case = {"unmap-queued": "never-started", "stop-with-reader": "wait-readers",
            "stale-generation": "reuse-index", "wrong-grant": "map-only",
            "failed-start-dq": "failed-start"}.get(name,"copy-survives")
    e = copy.deepcopy(fixture(case))
    if name == "unmapped-queue":
        e.insert(1, row("queue", index=0))
    elif name == "early-read":
        e.insert(8, row("read", index=0, token=T1, reader="A"))
    elif name == "early-dq":
        e.insert(6, fetch(1)[-1])
    elif name == "leased-requeue":
        e.insert(10, row("queue", index=0))
    elif name == "wrong-reader":
        e[10]["reader"] = "B"
    elif name == "double-release":
        e.insert(13, dict(e[12]))
    elif name == "unmap-queued":
        e.insert(3, row("unmap", index=0))
    elif name == "free-mapped":
        e.insert(17, row("free"))
    elif name == "stop-with-reader":
        e.insert(10, row("streamoff"))
    elif name == "stale-generation":
        e.insert(18, row("borrow", index=0, token=T1, reader="A"))
    elif name == "wrong-grant":
        e[1]["index"] = 1
    elif name == "failed-start-dq":
        e.insert(4, fetch(1)[-1])
    return case, e


def anonymous_copy():
    with mmap.mmap(-1, 8) as buf:
        buf[:] = bytes(range(8))
        full = memoryview(buf)
        window = full[2:6]
        try:
            saved = bytes(window)
            buf[2:6] = bytes((4, 5, 6, 7))
            aliased = tuple(window)
            check(aliased == (4,5,6,7), "alias")
        finally:
            window.release()
            full.release()
    check(tuple(saved) == (2,3,4,5), "snapshot")
    print("PASS anonymous-copy alias=4,5,6,7 snapshot=2,3,4,5")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--anonymous-copy", action="store_true")
    options.add_argument("--evidence", action="store_true")
    options.add_argument("--reject", choices=REJECT)
    cmd = parser.parse_args()
    if cmd.anonymous_copy:
        anonymous_copy()
        return 0
    if cmd.reject:
        code, reason = REJECT[cmd.reject]
        try:
            audit(*altered(cmd.reject))
        except ValueError as err:
            check(str(err) == reason, "unexpected-rejection:" + str(err))
            print("REJECT", cmd.reject)
            return code
        raise ValueError("unexpected-acceptance")
    runs = [audit(name, fixture(name)) for name in CASES]
    if cmd.evidence:
        print(json.dumps({"schema": "offline-v4l2-owner-v1", "runs": runs},
                         sort_keys=True, indent=2))
    else:
        for r in runs:
            observations = sum(f["kind"] == "observed" for f in r["frames"])
            print(f"PASS {r['case']} state={r['result']} observations={observations}"
                  f" losses={r['lost_ready']} copies={len(r['copies'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
