"""Fixed offline input-route fixtures, without devices, media, or user data."""
import argparse
import copy
import json

NO_SIGNAL = 0x2
NO_SYNC = 0x10000
HFLIP = 0x10
VFLIP = 0x20
LIMIT = 4
OWNER = ("paper-node-A", 7)
CASES = ("switch", "keep-zero", "no-signal", "readback-mismatch",
         "enum-error", "empty", "mc-route", "set-error")
NEGATIVES = {
    "name-as-index": (241, "select-index"),
    "enum-skip": (242, "enum-sequence"),
    "error-as-end": (243, "enum-claim"),
    "foreign-status": (244, "status-scope"),
    "no-readback": (245, "status-order"),
    "wrong-readback": (246, "readback-claim"),
    "stale-frame": (247, "frame-disposition"),
    "stale-format": (248, "format-scope"),
    "foreign-node": (249, "owner"),
    "mc-bypass": (250, "enum-order"),
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def event(op, after, **data):
    return dict(op=op, owner=OWNER, after=after, **data)


def enumerated(index):
    # Signal bits in this unbound inventory are raw observations only.
    return event("enum", "ENUMERATING", index=index, error=None,
                 item={"index": index, "name": "paper-port", "type": "video-family",
                       "raw_status": NO_SIGNAL | HFLIP if index == 0 else NO_SYNC | VFLIP})


def sample(source, epoch, timestamp, used):
    return {"input": source, "epoch": epoch, "sequence": 0, "buffer_index": 0,
            "timestamp": timestamp, "time_kind": "paper-tick", "bytes_used": used}


def fixture(case):
    if case == "mc-route":
        return [event("classify", "DELEGATED", control="media-controller")]
    events = [event("classify", "ENUMERATING", control="video-node")]
    if case == "empty":
        return events + [event("enum", "EMPTY", index=0, item=None, error="EINVAL")]
    events.append(enumerated(0))
    if case == "enum-error":
        return events + [event("enum", "ENUM_INCOMPLETE", index=1, item=None, error="paper-EIO")]
    events += [enumerated(1), event("enum", "CATALOG", index=2, item=None, error="EINVAL"),
               event("initial", "INITIAL", actual=0)]
    if case == "keep-zero":
        return events + [event("keep", "CONFIRMED", target=0),
                         event("status", "INPUT_READY", index=0, epoch=0, status=HFLIP),
                         event("start", "STARTED", format_key=(0, 0)),
                         event("frame", "STARTED", packet=sample(0, 0, 40, 32), disposition="observed")]
    if case == "set-error":
        return events + [event("select", "SET_FAILED", target=1, error="paper-EBUSY")]
    events.append(event("select", "SELECT_PENDING", target=1, error=None))
    if case == "readback-mismatch":
        return events + [event("readback", "MISMATCH", actual=0)]
    events.append(event("readback", "CONFIRMED", actual=1))
    if case == "no-signal":
        return events + [event("status", "SIGNAL_BLOCKED", index=1, epoch=1,
                               status=NO_SIGNAL | NO_SYNC | VFLIP)]
    return events + [event("status", "INPUT_READY", index=1, epoch=1, status=0),
                     event("start", "STARTED", format_key=(1, 1)),
                     event("frame", "STARTED", packet=sample(0, 0, 90, 48), disposition="quarantined"),
                     event("frame", "STARTED", packet=sample(1, 1, 100, 48), disposition="observed")]


def no_frame(step, why):
    return {"step": step, "owner": OWNER, "input": None, "epoch": None, "kind": "not_observed",
            "reason": why, "sequence": None, "buffer_index": None, "bytes_used": None,
            "timestamp": None, "time_kind": None}


def audit(case, records):
    state = "NODE_CONFIRMED"
    active = intent = None
    epoch = 0
    complete = False
    catalog, trace, frames, status_rows = [], [], [], []
    for step, ev in enumerate(records):
        op = ev["op"]
        check(ev["owner"] == OWNER, "owner")
        before, reason, claim_error = state, "-", "state-claim"
        if op == "classify":
            check(state == "NODE_CONFIRMED", "classify-order")
            check(ev["control"] in ("video-node", "media-controller"), "control")
            state, reason = ("DELEGATED", "external-control-model") if ev["control"] == "media-controller"                 else ("ENUMERATING", "node-input-model")
        elif op == "enum":
            check(state == "ENUMERATING", "enum-order")
            check(ev["index"] == len(catalog) and ev["index"] < LIMIT, "enum-sequence")
            item, error = ev["item"], ev["error"]
            check((item is None) != (error is None), "enum-result")
            claim_error = "enum-claim"
            if error == "EINVAL":
                complete = True
                state, reason = ("CATALOG" if catalog else "EMPTY"), "out-of-range"
            elif error:
                state, reason = "ENUM_INCOMPLETE", error
            else:
                check(item["index"] == ev["index"], "enum-item")
                catalog.append(item)
                reason = "inventory-only"
                if len(catalog) == LIMIT:
                    state, reason = "ENUM_INCOMPLETE", "local-budget"
        elif op == "initial":
            check(state == "CATALOG" and complete, "initial-order")
            actual = ev["actual"]
            check(type(actual) is int and 0 <= actual < len(catalog), "initial-index")
            active, state, reason = actual, "INITIAL", "observed-before-selection"
        elif op in ("keep", "select"):
            check(state == "INITIAL", "select-order")
            intent = ev["target"]
            check(type(intent) is int and 0 <= intent < len(catalog), "select-index")
            if op == "keep":
                check(intent == active, "keep-not-current")
                state, reason = "CONFIRMED", "current-already-matches"
                frames.append(no_frame(step, "input-confirmation-is-not-frame"))
            else:
                active = None
                if ev["error"] is None:
                    epoch += 1
                    state, reason = "SELECT_PENDING", "set-return-not-readback"
                else:
                    state, reason = "SET_FAILED", ev["error"]
        elif op == "readback":
            check(state == "SELECT_PENDING", "readback-order")
            value = ev["actual"]
            check(type(value) is int and 0 <= value < len(catalog), "readback-index")
            active = value
            state, reason = ("CONFIRMED", "matches-request") if active == intent else                 ("MISMATCH", "actual-differs-from-request")
            claim_error = "readback-claim"
            frames.append(no_frame(step, "input-readback-is-not-frame"))
        elif op == "status":
            check(state == "CONFIRMED", "status-order")
            check((ev["index"], ev["epoch"]) == (active, epoch), "status-scope")
            status = ev["status"]
            signal_faults = status & (NO_SIGNAL | NO_SYNC)
            orientation = status & (HFLIP | VFLIP)
            state, reason = ("SIGNAL_BLOCKED", "current-signal-flag") if signal_faults else                 ("INPUT_READY", "none-of-modeled-signal-flags")
            status_rows.append({"step": step, "input": active, "epoch": epoch, "raw": status,
                                "signal_faults": signal_faults, "orientation": orientation})
        elif op == "start":
            check(state == "INPUT_READY", "start-order")
            check(ev["format_key"] == (active, epoch), "format-scope")
            state, reason = "STARTED", "synthetic-format-and-start"
        elif op == "frame":
            check(state == "STARTED", "frame-order")
            packet = ev["packet"]
            check(0 <= packet["input"] < len(catalog) and packet["epoch"] >= 0
                  and packet["timestamp"] >= 0 and packet["sequence"] >= 0
                  and packet["buffer_index"] >= 0 and 0 < packet["bytes_used"] <= 64
                  and packet["time_kind"] == "paper-tick", "frame-shape")
            kind = ("observed" if (packet["input"], packet["epoch"]) == (active, epoch)
                    else "quarantined")
            check(kind == ev["disposition"], "frame-disposition")
            reason = "active-route-frame" if kind == "observed" else "not-current-route"
            frames.append(dict(packet, owner=OWNER, step=step, kind=kind, reason=reason))
        else:
            raise ValueError("unknown-step")
        check(state == ev["after"], claim_error)
        trace.append({"step": step, "owner": OWNER, "op": op, "before": before, "after": state,
                      "confirmed": active, "intent": intent, "epoch": epoch, "reason": reason})
    return {"case": case, "catalog": catalog, "catalog_complete": complete, "status": status_rows,
            "result": state, "confirmed": active, "epoch": epoch, "frames": frames, "trace": trace,
            "raw_steps": records}


def altered(name):
    case = {"error-as-end": "enum-error", "wrong-readback": "readback-mismatch",
            "mc-bypass": "mc-route"}.get(name, "switch")
    records = copy.deepcopy(fixture(case))
    if name == "name-as-index":
        records[5]["target"] = "paper-port"
    elif name == "enum-skip":
        records[1]["index"] = 1
    elif name == "error-as-end":
        records[2]["after"] = "CATALOG"
    elif name == "foreign-status":
        records[7]["index"] = 0
    elif name == "no-readback":
        records.pop(6)
    elif name == "wrong-readback":
        records[6]["after"] = "CONFIRMED"
    elif name == "stale-frame":
        records[9]["disposition"] = "observed"
    elif name == "stale-format":
        records[8]["format_key"] = (0, 0)
    elif name == "foreign-node":
        records[6]["owner"] = ("paper-node-B", 7)
    elif name == "mc-bypass":
        records.append(enumerated(0))
    return case, records


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    opt = ap.add_mutually_exclusive_group()
    opt.add_argument("--evidence", action="store_true")
    opt.add_argument("--reject", choices=NEGATIVES)
    args = ap.parse_args()
    if args.reject:
        code, reason = NEGATIVES[args.reject]
        try:
            audit(*altered(args.reject))
        except ValueError as err:
            check(str(err) == reason, "unexpected-rejection:" + str(err))
            print("REJECT", args.reject)
            return code
        raise ValueError("unexpected-acceptance")
    runs = [audit(case, fixture(case)) for case in CASES]
    if args.evidence:
        print(json.dumps({"schema": "offline-v4l2-input-v1", "runs": runs}, sort_keys=True, indent=2))
    else:
        for r in runs:
            observed = sum(x["kind"] == "observed" for x in r["frames"])
            stale = sum(x["kind"] == "quarantined" for x in r["frames"])
            active = "-" if r["confirmed"] is None else r["confirmed"]
            print(f"PASS {r['case']} observed={observed} quarantined={stale}"
                  f" active={active} epoch={r['epoch']} result={r['result']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
