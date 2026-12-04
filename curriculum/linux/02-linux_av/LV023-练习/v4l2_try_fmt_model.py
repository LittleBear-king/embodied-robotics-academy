"""Numerical format negotiation fixtures only; no device, media, or external inputs."""
import argparse
import copy
import json

CASES = ("adjusted", "strict", "busy", "no-try", "multi", "route-changed")
REJECT = {
    "try-side-effect": (241, "try-stability"),
    "trial-is-live": (242, "start-order"),
    "strict-forced": (243, "policy"),
    "wrong-type": (244, "format-type"),
    "tiny-sizeimage": (245, "format-capacity"),
    "set-mismatch": (246, "try-set-consistency"),
    "foreign-scope": (247, "scope"),
    "bad-payload": (248, "frame-bounds"),
    "old-format": (249, "frame-scope"),
    "try-busy": (250, "trial-error"),
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def fmt(queue, w, h, pixel, *planes):
    return {"type": queue, "width": w, "height": h, "pixel": pixel, "planes": planes}


def fixture(case):
    multi = case == "multi"
    queue = "capture-mplane" if multi else "capture"
    scope = ("paper-node", 7, 1, 3, queue)
    if multi:
        old = fmt(queue, 8, 4, "paper-420-two", (8, 32), (8, 16))
        trial = fmt(queue, 10, 6, "paper-420-two", (16, 96), (16, 48))
        request = (queue, 10, 7, "paper-420-two")
        frame = {"index": 0, "sequence": 0, "time_kind": "paper-tick", "timestamp": 17,
                 "length": (112, 64), "data_offset": (2, 4), "bytesused": (92, 46),
                 "format_version": 1}
    else:
        old = fmt(queue, 8, 4, "paper-l8", (8, 32))
        trial = fmt(queue, 12, 6, "paper-l8", (16, 96))
        request = (queue, 13, 7, "paper-l8")
        frame = {"index": 0, "sequence": 0, "time_kind": "paper-tick", "timestamp": 17,
                 "length": (112,), "data_offset": (0,), "bytesused": (92,),
                 "format_version": 1}

    def e(action, after, **kwargs):
        return dict(action=action, scope=scope, after=after, **kwargs)

    rows = [e("get-before", "BASELINE", reply=old)]
    if case == "no-try":
        return rows + [e("try", "TRY_UNAVAILABLE", request=request, reply=None, error="ENOTTY"),
                       e("get-after-try", "TRY_UNAVAILABLE", reply=old)]
    rows += [e("try", "TRIALED", request=request, reply=trial, error=None),
             e("get-after-try", "TRIAL_STABLE", reply=old)]
    if case == "strict":
        return rows + [e("decide", "POLICY_BLOCK", policy="exact", allow=False)]
    rows.append(e("decide", "ACCEPTABLE", policy="delta-two", allow=True))
    if case == "route-changed":
        return rows + [e("route-change", "RETRY_ROUTE", new_scope=(scope[0], 7, 0, 4, queue))]
    if case == "busy":
        return rows + [e("set", "SET_BUSY", request=request, reply=None, error="EBUSY"),
                       e("get-after-busy", "SET_BUSY", reply=old)]
    return rows + [e("set", "COMMIT_REPLIED", request=request, reply=trial, error=None),
                   e("get-after-set", "VERIFIED", reply=trial),
                   e("start", "STARTED", format_version=1),
                   e("frame", "STARTED", packet=frame)]


def layout(value, queue):
    check(value["type"] == queue, "format-type")
    w, h, pixel, planes = value["width"], value["height"], value["pixel"], value["planes"]
    check(0 < w <= 64 and 0 < h <= 64, "format-geometry")
    if pixel == "paper-l8":
        check(queue == "capture", "format-layout")
        rows = (h,)
    elif pixel == "paper-420-two":
        check(queue == "capture-mplane" and w % 2 == h % 2 == 0, "format-layout")
        rows = (h, h//2)
    else:
        raise ValueError("format-pixel")
    check(len(planes) == len(rows), "format-plane-count")
    spans = []
    for (stride, size), row_count in zip(planes, rows):
        check(stride >= w, "format-stride")
        check(size >= stride * row_count, "format-capacity")
        spans.append(stride*(row_count-1)+w)
    return tuple(spans)


def accept(policy, request, candidate):
    _, w, h, pix = request
    dw, dh = abs(candidate["width"]-w), abs(candidate["height"]-h)
    check(policy in ("exact", "delta-two"), "unknown-policy")
    limit = 0 if policy == "exact" else 2
    return max(dw, dh) <= limit and candidate["pixel"] == pix         and sum(p[1] for p in candidate["planes"]) <= 160


def no_frame(step, scope):
    return {"step": step, "scope": scope, "kind": "not_observed", "sequence": None,
            "index": None, "format_version": None, "length": None, "bytesused": None,
            "data_offset": None, "timestamp": None, "time_kind": None, "payload": None}


def audit(case, rows):
    scope = rows[0]["scope"]
    check(scope[:4] == ("paper-node", 7, 1, 3), "initial-scope")
    queue = scope[-1]
    active = baseline = request = trial = committed = None
    version = 0
    trace, frame_rows = [], []
    state = "ROUTE_CONFIRMED"
    for step, ev in enumerate(rows):
        check(ev["scope"] == scope, "scope")
        before, action = state, ev["action"]
        if action == "get-before":
            check(state == "ROUTE_CONFIRMED", "baseline-order")
            baseline = active = ev["reply"]
            layout(active, queue)
            state = "BASELINE"
        elif action == "try":
            check(state == "BASELINE", "trial-order")
            request, trial, error = ev["request"], ev["reply"], ev["error"]
            check(request[0] == queue, "request-type")
            frame_rows.append(no_frame(step, scope))
            if error is not None:
                check(error == "ENOTTY" and trial is None, "trial-error")
                state = "TRY_UNAVAILABLE"
            else:
                check(trial is not None, "trial-reply")
                layout(trial, queue)
                state = "TRIALED"
        elif action == "get-after-try":
            check(state in ("TRIALED", "TRY_UNAVAILABLE"), "observation-order")
            check(ev["reply"] == active == baseline, "try-stability")
            state = "TRIAL_STABLE" if state == "TRIALED" else "TRY_UNAVAILABLE"
        elif action == "decide":
            check(state == "TRIAL_STABLE", "policy-order")
            allowed = accept(ev["policy"], request, trial)
            check(ev["allow"] == allowed, "policy")
            state = "ACCEPTABLE" if allowed else "POLICY_BLOCK"
        elif action == "set":
            check(state == "ACCEPTABLE" and ev["request"] == request, "commit-order")
            reply, error = ev["reply"], ev["error"]
            if error is not None:
                check(error == "EBUSY" and reply is None, "set-error")
                state = "SET_BUSY"
            else:
                layout(reply, queue)
                check(reply == trial, "try-set-consistency")
                committed = active = reply
                version += 1
                state = "COMMIT_REPLIED"
        elif action == "get-after-busy":
            check(state == "SET_BUSY" and ev["reply"] == active == baseline, "busy-readback")
        elif action == "get-after-set":
            check(state == "COMMIT_REPLIED" and ev["reply"] == committed, "commit-readback")
            state = "VERIFIED"
        elif action == "route-change":
            new_scope = ev["new_scope"]
            check(state == "ACCEPTABLE" and new_scope[:2] == scope[:2] and new_scope[3] > scope[3],
                  "route-change")
            active = None
            state = "RETRY_ROUTE"
        elif action == "start":
            check(state == "VERIFIED" and ev["format_version"] == version, "start-order")
            state = "STARTED"
        elif action == "frame":
            check(state == "STARTED", "frame-order")
            packet = ev["packet"]
            check(packet["format_version"] == version, "frame-scope")
            spans = layout(active, queue)
            lengths, offsets, used = (packet[k] for k in ("length", "data_offset", "bytesused"))
            check(len(spans) == len(lengths) == len(offsets) == len(used), "frame-plane-count")
            check(queue == "capture-mplane" or offsets == (0,), "frame-offset")
            payload = []
            for span, p, cap, head, end in zip(spans, active["planes"], lengths, offsets, used):
                check(0 <= head <= end <= cap and p[1] <= cap and end-head >= span, "frame-bounds")
                payload.append(end-head)
            check(packet["sequence"] >= 0 and packet["index"] >= 0
                  and packet["time_kind"] == "paper-tick", "frame-metadata")
            frame_rows.append(dict(packet, step=step, scope=scope, payload=payload, kind="observed",
                                   width=active["width"], height=active["height"], pixel=active["pixel"]))
        else:
            raise ValueError("unknown-action")
        check(state == ev["after"], "state-claim")
        trace.append({"step": step, "scope": scope, "before": before, "action": action, "after": state,
                      "format_version": version if active is not None else None,
                      "active_size": [active["width"], active["height"]] if active else None})
    return {"case": case, "result": state, "baseline": baseline, "request": request, "trial": trial,
            "committed": committed, "active": active, "frames": frame_rows,
            "trace": trace, "raw_steps": rows}


def altered(name):
    case = {"strict-forced": "strict", "wrong-type": "multi", "bad-payload": "multi"}.get(name, "adjusted")
    e = copy.deepcopy(fixture(case))
    if name == "try-side-effect":
        e[2]["reply"] = e[1]["reply"]
    elif name == "trial-is-live":
        e.insert(2, dict(e[6]))
    elif name == "strict-forced":
        e[3]["allow"] = True
    elif name == "wrong-type":
        wrong = dict(e[1]["reply"], type="capture")
        e[1]["reply"] = wrong
    elif name == "tiny-sizeimage":
        e[1]["reply"] = fmt("capture", 12, 6, "paper-l8", (16, 72))
    elif name == "set-mismatch":
        e[4]["reply"] = e[0]["reply"]
    elif name == "foreign-scope":
        e[4]["scope"] = ("paper-node", 7, 1, 9, "capture")
    elif name == "bad-payload":
        e[-1]["packet"]["data_offset"] = (2, 47)
    elif name == "old-format":
        e[-1]["packet"]["format_version"] = 0
    elif name == "try-busy":
        e[1].update(reply=None, error="EBUSY")
    return case, e


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    opt = ap.add_mutually_exclusive_group()
    opt.add_argument("--evidence", action="store_true")
    opt.add_argument("--reject", choices=REJECT)
    args = ap.parse_args()
    if args.reject:
        code, reason = REJECT[args.reject]
        try:
            audit(*altered(args.reject))
        except ValueError as err:
            check(str(err) == reason, "unexpected-rejection:" + str(err))
            print("REJECT", args.reject)
            return code
        raise ValueError("unexpected-acceptance")
    runs = [audit(case, fixture(case)) for case in CASES]
    if args.evidence:
        print(json.dumps({"schema": "offline-v4l2-try-fmt-v1", "runs": runs}, sort_keys=True, indent=2))
    else:
        for r in runs:
            active = r["active"]
            size = "-" if active is None else f"{active['width']}x{active['height']}"
            observed = sum(row["kind"] == "observed" for row in r["frames"])
            print(f"PASS {r['case']} active={size} frames={observed} state={r['result']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
