"""Only fixed numerical V4L2 evidence fixtures; no actual device or frame data."""
import argparse
import copy
import json

CAPTURE = 0x00000001
CAPTURE_MPLANE = 0x00001000
META_CAPTURE = 0x00800000
READWRITE = 0x01000000
STREAMING = 0x04000000
DEVICE_CAPS = 0x80000000
WHOLE = DEVICE_CAPS | CAPTURE | CAPTURE_MPLANE | META_CAPTURE | READWRITE | STREAMING
SINGLE = CAPTURE | STREAMING
DUAL = CAPTURE | CAPTURE_MPLANE | READWRITE | STREAMING
NEED_API = {"single": CAPTURE, "multi": CAPTURE_MPLANE}
NEED_IO = {"rw": READWRITE, "stream": STREAMING}
CASES = ("modern", "sibling", "legacy", "dual", "modern-zero", "query-error", "no-queue")
REJECT = {
    "global-borrow": (241, "route-evidence"),
    "legacy-override": (242, "route-evidence"),
    "query-is-frame": (243, "frame-without-start"),
    "stale-epoch": (244, "owner"),
    "memory-mode-leap": (245, "start-without-ready"),
    "api-mismatch": (246, "frame-layout"),
    "empty-as-zero": (247, "frame-evidence"),
    "failed-borrow": (248, "choose-without-query"),
    "inconsistent-scope": (249, "scope-contradiction"),
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def capability(whole, node):
    return {"driver": "paper-interface", "card": "paper-board", "bus_info": "paper-bus-A",
            "capabilities": whole, "device_caps": node}


def effective(raw):
    whole, node = raw["capabilities"], raw["device_caps"]
    check(type(whole) is int and 0 <= whole <= 0xFFFFFFFF, "mask")
    if whole & DEVICE_CAPS:
        check(type(node) is int and 0 <= node <= 0xFFFFFFFF, "mask")
        check(not node & DEVICE_CAPS and not node & ~whole, "scope-contradiction")
        return "node", node
    return "whole", whole


def fixture(case):
    endpoint = "aux" if case == "sibling" else "image"
    generation = 7

    def event(action, after, **data):
        return dict(action=action, after=after, owner=(endpoint, generation), **data)

    out = [event("open", "OPEN")]
    raw = {
        "modern": capability(WHOLE, SINGLE),
        "sibling": capability(WHOLE, META_CAPTURE | STREAMING),
        # Deliberate non-authoritative sentinel: it is not a reported field here.
        "legacy": capability(CAPTURE | READWRITE, SINGLE),
        "dual": capability(WHOLE, DUAL),
        "modern-zero": capability(WHOLE, 0),
        "query-error": None,
        "no-queue": capability(WHOLE, SINGLE),
    }[case]
    out.append(event("query", "QUERY_UNKNOWN" if raw is None else "QUERY_OK", reply=raw,
                     error="synthetic-EIO" if raw is None else None))
    api = "multi" if case == "dual" else "single"
    io = "rw" if case == "legacy" else "stream"
    route = (api, io)
    if case != "query-error":
        expected = "NOT_CANDIDATE" if case in ("sibling", "modern-zero") else "CANDIDATE"
        out.append(event("choose", expected, request=route))
    if case in ("modern", "dual", "no-queue"):
        cfg = None if case == "no-queue" else {
            "api": api, "memory": "mmap", "format_label": "paper-layout",
            "plane_count": 1, "capacities": (64 if case == "modern" else 32,),
        }
        out.append(event("probe", "METHOD_BLOCKED" if cfg is None else "READY",
                         request=route, config=cfg, reason="queue-unavailable" if cfg is None else None))
    if case in ("modern", "dual"):
        out.append(event("start", "STARTED"))
        out.append(event("frame", "STARTED", packet={
            "api": api, "buffer_index": 0, "sequence": 0,
            "timestamp": 1000 if case == "modern" else 2000,
            "time_kind": "paper-step-us", "plane_count": 1,
            "used": (48 if case == "modern" else 24,),
        }))
        out.append(event("stop", "STOPPED"))
    out.append(event("close", "CLOSED"))
    return out


def no_frame(step, owner, reason):
    return {"step": step, "endpoint": owner[0], "generation": owner[1],
            "kind": "not_observed", "reason": reason, "sequence": None, "buffer_index": None,
            "api": None, "plane_count": None, "used": None, "timestamp": None, "time_kind": None}


def audit(case, events):
    state = "CLOSED"
    current = None
    epochs = {}
    trace, frames = [], []
    scope, mask, route_text, raw, query_error = "unknown", None, "unknown", None, None
    chosen = config = None
    for step, ev in enumerate(events):
        op, owner = ev["action"], ev["owner"]
        before = state
        reason = "-"
        if op == "open":
            key, gen = owner
            check(state == "CLOSED" and gen > epochs.get(key, -1), "open")
            epochs[key] = gen
            current, state = owner, "OPEN"
            scope, mask, route_text, raw, query_error = "unknown", None, "unknown", None, None
            chosen = config = None
        else:
            check(state != "CLOSED" and owner == current, "owner")
            if op == "query":
                check(state == "OPEN", "query-order")
                raw, query_error = ev["reply"], ev["error"]
                check((raw is None) != (query_error is None), "query-reply")
                if raw is None:
                    state, reason = "QUERY_UNKNOWN", query_error
                else:
                    scope, mask = effective(raw)
                    state, reason = "QUERY_OK", scope
                frames.append(no_frame(step, owner, "query-is-not-frame"))
            elif op == "choose":
                check(state == "QUERY_OK", "choose-without-query")
                api, io = ev["request"]
                need = NEED_API[api] | NEED_IO[io]
                viable = mask & need == need
                state = "CANDIDATE" if viable else "NOT_CANDIDATE"
                route_text = api+"-"+io if viable else "ineligible"
                chosen = ev["request"] if viable else None
                reason = "necessary-bits-present" if viable else "necessary-bits-missing"
                check(ev["after"] == state, "route-evidence")
            elif op == "probe":
                check(state == "CANDIDATE" and ev["request"] == chosen and chosen[1] == "stream",
                      "probe-without-candidate")
                config = ev["config"]
                if config is None:
                    check(ev["reason"] == "queue-unavailable", "probe-evidence")
                    state, reason = "METHOD_BLOCKED", ev["reason"]
                else:
                    check(ev["reason"] is None and config["api"] == chosen[0]
                          and config["memory"] == "mmap" and config["format_label"] == "paper-layout"
                          and 0 < config["plane_count"] == len(config["capacities"])
                          and min(config["capacities"]) > 0, "probe-evidence")
                    state, reason = "READY", "synthetic-queue-confirmed"
            elif op == "start":
                check(state == "READY", "start-without-ready")
                state, reason = "STARTED", "synthetic-start"
                frames.append(no_frame(step, owner, "start-is-not-frame"))
            elif op == "frame":
                check(state == "STARTED", "frame-without-start")
                row = ev["packet"]
                check(row is not None, "frame-evidence")
                check(row["api"] == config["api"] and row["plane_count"] == config["plane_count"]
                      == len(row["used"]) and all(0 < used <= limit for used, limit in
                          zip(row["used"], config["capacities"])), "frame-layout")
                check(row["sequence"] >= 0 and row["buffer_index"] >= 0 and row["timestamp"] >= 0
                      and row["time_kind"] == "paper-step-us", "frame-evidence")
                frame = no_frame(step, owner, "synthetic-frame-received")
                frames.append(dict(frame, **row, kind="observed"))
                reason = "synthetic-frame-received"
            elif op == "stop":
                check(state == "STARTED", "stop")
                state = "STOPPED"
            elif op == "close":
                check(state != "STARTED", "stop-before-close")
                state = "CLOSED"
            else:
                raise ValueError("unknown-step")
        check(state == ev["after"], "state-claim")
        trace.append({"step": step, "endpoint": owner[0], "generation": owner[1],
                      "before": before, "action": op, "after": state, "reason": reason})
    check(state == "CLOSED", "no-close")
    return {"case": case, "query": raw, "query_error": query_error, "effective": mask,
            "scope": scope, "route": route_text, "trace": trace, "frames": frames,
            "raw_steps": events}


def altered(name):
    case = {"global-borrow": "sibling", "legacy-override": "legacy",
            "memory-mode-leap": "no-queue", "api-mismatch": "dual",
            "failed-borrow": "query-error"}.get(name, "modern")
    e = copy.deepcopy(fixture(case))
    if name == "global-borrow":
        e[2]["after"] = "CANDIDATE"
    elif name == "legacy-override":
        e[2].update(request=("single", "stream"), after="CANDIDATE")
    elif name == "query-is-frame":
        e.insert(2, dict(e[5]))
    elif name == "stale-epoch":
        e += [dict(e[0], owner=("image", 8)), dict(e[1])]
    elif name == "memory-mode-leap":
        e[-1] = dict(action="start", after="STARTED", owner=e[-1]["owner"])
    elif name == "api-mismatch":
        e[5]["packet"]["api"] = "single"
    elif name == "empty-as-zero":
        e[5]["packet"] = None
    elif name == "failed-borrow":
        e.insert(2, dict(action="choose", after="CANDIDATE", request=("single", "stream"),
                         owner=e[1]["owner"]))
    elif name == "inconsistent-scope":
        e[1]["reply"]["device_caps"] |= 0x00000002
    return case, e


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_mutually_exclusive_group()
    cmd.add_argument("--evidence", action="store_true")
    cmd.add_argument("--reject", choices=REJECT)
    opt = parser.parse_args()
    if opt.reject:
        status, reason = REJECT[opt.reject]
        try:
            audit(*altered(opt.reject))
        except ValueError as err:
            check(str(err) == reason, "unexpected-rejection:" + str(err))
            print("REJECT", opt.reject)
            return status
        raise ValueError("unexpected-acceptance")
    runs = [audit(case, fixture(case)) for case in CASES]
    if opt.evidence:
        print(json.dumps({"schema": "offline-v4l2-capabilities-v1", "runs": runs},
                         sort_keys=True, indent=2))
    else:
        for raw in runs:
            count = sum(row["kind"] == "observed" for row in raw["frames"])
            mask = "-" if raw["effective"] is None else f"{raw['effective']:08x}"
            print(f"PASS {raw['case']} frames={count} scope={raw['scope']}"
                  f" effective={mask} route={raw['route']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
