"""LV030: bounded metadata-only trace, never opens a device or a media file."""
import argparse
from copy import deepcopy
from fractions import Fraction
import json

RUN = ("offline-B", 3)
SCOPE = ("offline-B", 3, 1, 5)
STREAM = ("offline-B", 3, 1, 5, 2, 9)
FMT = (8, 4, "NV12M-model", (8, 8), (40, 24))
OLD = (4, 4, "NV12M-model", (4, 4), (24, 12))
CAP = (40, 24)


class Invalid(Exception):
    pass


def require(condition, why):
    if not condition:
        raise Invalid(why)


def row(op, **data):
    return {"op": op, "run": RUN, **data}


def make_trace(mode):
    trace = [
        row("query", device_caps_present=True, aggregate=("MPLANE", "STREAM"),
            node=("MPLANE", "STREAM")),
        row("enumerate", inputs=((0, "same"), (1, "same")), terminator="EINVAL"),
        row("s_input", index=1),
        row("g_input", index=1),
        row("try_fmt", request=(9, 5), result=FMT, current=OLD),
        row("s_fmt", request=(9, 5), result=FMT),
        row("g_fmt", scope=SCOPE, result=FMT),
        row("period", scope=SCOPE, request=(1, 30), returned=(1, 25),
            readback=(2, 50), supported=True),
        row("map", scope=STREAM, slot=0, capacity=CAP),
        row("map", scope=STREAM, slot=1, capacity=CAP),
        row("q", scope=STREAM, slot=0, ticket=None),
        row("q", scope=STREAM, slot=1, ticket=None),
        row("on", scope=STREAM),
    ]
    planes = (((2, 34), (1, 23)), ((2, 36), (3, 23)), ((4, 34), (1, 24)))
    seq = (100, 102, 103) if mode == "blocked" else (100, 101, 102)
    clocks = (1000000, 1080000, 1127000) if mode == "blocked" else (1000000, 1040000, 1080000)
    for i, slot in enumerate((0, 1, 0)):
        obs = f"r{i}"
        bad = i == 1 and mode == "blocked"
        trace.extend([
            row("dq", scope=STREAM, slot=slot, obs=obs, serial=i + 1,
                sequence=seq[i], time_us=clocks[i], clock=("MONOTONIC", "EOF"),
                flags_error=bad, planes=planes[i]),
            row("quarantine" if bad else "deliver", scope=STREAM,
                slot=slot, ticket=obs),
            row("q", scope=STREAM, slot=slot, ticket=obs),
        ])
    trace.extend([row("off", scope=STREAM),
                  row("unmap", scope=STREAM, slot=0),
                  row("unmap", scope=STREAM, slot=1)])
    if mode != "unknown":
        trace.append(row("close"))
    return trace


def audit(trace):
    stage, owners = "NEW", ["UNMAPPED", "UNMAPPED"]
    active, handled, borrows = {}, set(), [0, 0]
    frames, states, delivery, quarantined, holes = [], [], [], [], []
    observed = set()
    queued = returned = released = 0
    requested = preview = committed = None
    fps_period = None
    clock = None
    predecessor = None
    run_events = ("query", "enumerate", "s_input", "g_input", "try_fmt", "s_fmt", "close")
    config_events = ("g_fmt", "period")
    transitions = {
        "query": ("NEW", "ROLE"), "enumerate": ("ROLE", "LISTED"),
        "s_input": ("LISTED", "SELECTED"), "g_input": ("SELECTED", "ROUTE"),
        "try_fmt": ("ROUTE", "TRIED"), "s_fmt": ("TRIED", "SET"),
        "g_fmt": ("SET", "FORMAT"), "period": ("FORMAT", "PERIOD"),
    }
    for step, rec in enumerate(trace, start=1):
        op = rec["op"]
        require(rec["run"] == RUN, "RUN_SCOPE")
        if op in config_events:
            require(rec.get("scope") == SCOPE, "CONFIG_SCOPE")
        elif op not in run_events:
            require(rec.get("scope") == STREAM, "STREAM_SCOPE")
        if op in transitions:
            before, after = transitions[op]
            require(stage == before, "STAGE")
            stage = after
        slot = rec.get("slot")
        if slot is not None:
            require(type(slot) is int and 0 <= slot < 2, "SLOT")
        if op == "query":
            caps = rec["node"] if rec["device_caps_present"] else rec["aggregate"]
            require(all(x in caps for x in ("MPLANE", "STREAM")), "NODE_ROLE")
        elif op == "enumerate":
            require(rec["terminator"] == "EINVAL" and
                    tuple(i for i, label in rec["inputs"]) == (0, 1), "INPUT_LIST")
        elif op == "s_input":
            require(rec["index"] == 1, "ROUTE_REQUEST")
        elif op == "g_input":
            require(rec["index"] == 1, "ROUTE_READBACK")
        elif op == "try_fmt":
            requested, preview = rec["request"], rec["result"]
            require(rec["current"] == OLD and preview != OLD, "TRY_RECEIPT")
        elif op == "s_fmt":
            committed = rec["result"]
            require(rec["request"] == requested and committed == preview, "FORMAT_CANDIDATE")
        elif op == "g_fmt":
            require(committed == rec["result"] == FMT, "CURRENT_FORMAT")
        elif op == "period":
            require(rec["supported"] and Fraction(*rec["request"]) == Fraction(1, 30),
                    "PERIOD_REQUEST")
            fps_period = Fraction(*rec["returned"])
            require(fps_period == Fraction(*rec["readback"]) == Fraction(1, 25),
                    "PERIOD_READBACK")
        elif op == "map":
            require(stage == "PERIOD" and owners[slot] == "UNMAPPED", "MAP_STAGE")
            require(rec["capacity"] == CAP == committed[4], "MAP_CAPACITY")
            owners[slot] = "FREE"
        elif op == "q":
            require(stage in ("PERIOD", "LIVE") and owners[slot] in ("FREE", "USER")
                    and not borrows[slot], "Q_OWNER")
            if owners[slot] == "USER":
                ticket = rec["ticket"]
                require(active.get(slot) == ticket and ticket in handled, "Q_TICKET")
                del active[slot]
                returned += 1
            else:
                require(stage == "PERIOD" and rec["ticket"] is None, "Q_TICKET")
            owners[slot] = "DRIVER"
            queued += 1
        elif op == "on":
            require(stage == "PERIOD" and owners == ["DRIVER", "DRIVER"], "ON_STAGE")
            stage = "LIVE"
        elif op == "dq":
            require(stage == "LIVE" and owners[slot] == "DRIVER", "DQ_OWNER")
            obs = rec["obs"]
            require(obs not in observed and rec["serial"] == len(frames) + 1, "DQ_IDENTITY")
            ranges = rec["planes"]
            require(len(ranges) == len(CAP) and
                    all(0 <= lo <= hi <= cap for (lo, hi), cap in zip(ranges, CAP)),
                    "PLANE_RANGE")
            clock = rec["clock"] if clock is None else clock
            require(clock == rec["clock"] == ("MONOTONIC", "EOF"), "CLOCK_CONTRACT")
            seq, now = rec["sequence"], rec["time_us"]
            require(type(seq) is int and 0 <= seq < 2**32 and
                    type(now) is int and now >= 0, "METADATA_DOMAIN")
            comparison, delta = "ANCHOR", None
            if predecessor is not None:
                prev_seq, prev_time = predecessor
                require(0 < seq - prev_seq <= 4 and now >= prev_time, "CONTINUITY_SCOPE")
                holes.extend(range(prev_seq + 1, seq))
                comparison = "ADJACENT" if seq - prev_seq == 1 else "NONADJACENT"
                if comparison == "ADJACENT":
                    delta = now - prev_time
            predecessor = (seq, now)
            observed.add(obs)
            owners[slot], active[slot] = "USER", obs
            frames.append({"observation": obs, "slot": slot, "serial": rec["serial"],
                           "scope": rec["scope"], "handoff_step": step,
                           "sequence": seq, "time_us": now, "clock": clock,
                           "ranges": ranges, "error": rec["flags_error"],
                           "comparison": comparison, "delta_us": delta})
        elif op in ("deliver", "quarantine", "borrow", "return_borrow"):
            ticket = rec["ticket"]
            require(stage == "LIVE" and owners[slot] == "USER" and
                    active.get(slot) == ticket, "DELIVERY_IDENTITY")
            if op == "borrow":
                require(ticket not in handled and borrows[slot] == 0, "BORROW_STATE")
                borrows[slot] = 1
            elif op == "return_borrow":
                require(borrows[slot] == 1, "BORROW_STATE")
                borrows[slot] = 0
            else:
                require(ticket not in handled, "DELIVERY_IDENTITY")
                frame = next(f for f in frames if f["observation"] == ticket)
                bad = frame["error"] or all(lo == hi for lo, hi in frame["ranges"])
                require((op == "quarantine") == bad, "DELIVERY_POLICY")
                handled.add(ticket)
                (quarantined if bad else delivery).append(ticket)
        elif op == "off":
            require(stage == "LIVE" and not active and not any(borrows), "OFF_STAGE")
            released = owners.count("DRIVER")
            owners = ["FREE" if state == "DRIVER" else state for state in owners]
            stage = "STOPPED"
        elif op == "unmap":
            require(stage == "STOPPED" and owners[slot] == "FREE", "UNMAP_STAGE")
            owners[slot] = "UNMAPPED"
        elif op == "close":
            require(stage == "STOPPED" and owners == ["UNMAPPED", "UNMAPPED"],
                    "CLOSE_STAGE")
            stage = "CLOSED"
        else:
            raise Invalid("UNKNOWN_OP")
        states.append({"step": step, "event": op, "stage": stage, "owners": list(owners),
                       "active": sorted(active.items()), "borrows": list(borrows),
                       "witness": rec})
    closed = stage == "CLOSED"
    if closed:
        require(queued == len(frames) + released and returned == len(frames) and
                len(handled) == len(frames), "CONSERVATION")
    period_us = None if fps_period is None else fps_period * 1000000
    timing_bad = any(f["delta_us"] is not None and
                     abs(f["delta_us"] - period_us) > 2000 for f in frames)
    decision = "UNKNOWN" if not closed else (
        "BLOCK" if quarantined or holes or timing_bad or len(delivery) != 3 else "PASS")
    return {"evidence": "VERIFIED" if closed else "INCOMPLETE", "decision": decision,
            "closed": closed, "frames": frames, "states": states, "delivery": delivery,
            "quarantined": quarantined, "unobserved": holes,
            "queued": queued, "returned": returned, "released_on_stop": released}


NEGATIVES = (
    "aggregate", "route-echo", "try-as-current", "stale-interval", "wrong-plane",
    "wrong-generation", "forged-delivery", "timestamp-change", "pending-on-close",
    "double-requeue", "mutated-same-count", "missing-stop", "stale-close",
    "copy-with-borrow",
)


def mutation(name):
    trace = deepcopy(make_trace("clean"))
    if name == "aggregate":
        trace[0]["node"] = ("STREAM",)
    elif name == "route-echo":
        trace[3]["index"] = 0
    elif name == "try-as-current":
        del trace[5]
    elif name == "stale-interval":
        trace[7]["scope"] = ("offline-B", 3, 1, 4)
    elif name == "wrong-plane":
        trace[13]["planes"] = ((2, 34), (1, 25))
    elif name == "wrong-generation":
        trace[13]["scope"] = (*STREAM[:-1], 8)
    elif name == "forged-delivery":
        trace[17]["ticket"] = "r0"
    elif name == "timestamp-change":
        trace[16]["clock"] = ("MONOTONIC", "OTHER-EVENT")
    elif name == "pending-on-close":
        del trace[-2]
    elif name == "double-requeue":
        trace.insert(16, deepcopy(trace[15]))
    elif name == "mutated-same-count":
        original = trace.pop(16)
        original["slot"] = 0
        trace.insert(14, original)
    elif name == "missing-stop":
        del trace[-4]
    elif name == "stale-close":
        trace[-1]["run"] = ("offline-B", 2)
    elif name == "copy-with-borrow":
        trace.insert(14, row("borrow", scope=STREAM, slot=0, ticket="r0"))
    return trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--evidence", action="store_true")
    options.add_argument("--reject", choices=NEGATIVES)
    args = parser.parse_args()
    if args.evidence:
        result = {mode: audit(make_trace(mode)) for mode in ("clean", "blocked", "unknown")}
        print(json.dumps(result, sort_keys=True, separators=(",", ":")))
        return 0
    try:
        audit(mutation(args.reject))
    except Invalid as exc:
        print(f"REJECT {args.reject} {exc}")
        return 241 + NEGATIVES.index(args.reject)
    print(f"UNEXPECTED ACCEPT {args.reject}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
