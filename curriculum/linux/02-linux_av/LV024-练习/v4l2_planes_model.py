"""Finite synthetic plane descriptors and integer markers, without devices or input files."""
import argparse
import copy
import json

SCOPE = ("paper-node", 7, 1, 3, "capture-mplane")
CASES = ("two-split", "one-mplane", "query-only", "partial-map", "error-returned", "no-frame")
REJECT = {
    "count-as-bytes": (241, "descriptor-count"),
    "missing-plane": (242, "format-count"),
    "swapped-plane": (243, "dq-plane-order"),
    "reuse-tail": (244, "map-plane"),
    "wrong-map": (245, "map-reference"),
    "early-inspect": (246, "inspect-order"),
    "partial-queue": (247, "queue-order"),
    "bad-range": (248, "payload-bounds"),
    "short-row": (249, "visible-span"),
    "old-generation": (250, "scope"),
    "error-adopt": (251, "inspect-order"),
    "would-block-adopt": (252, "not-returned"),
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def event(action, after, **kw):
    return dict(action=action, after=after, scope=SCOPE, **kw)


def fmt_plane(i, row_bytes, stride, rows, size):
    return dict(plane=i, row_bytes=row_bytes, stride=stride, rows=rows, sizeimage=size)


def descriptor(i, storage, map_offset, length):
    # raw_query_used is a deliberate non-authoritative value during QUERY.
    return dict(plane=i, storage=storage, map_offset=map_offset, length=length, raw_query_used=9)


def fixture(case):
    one = case == "one-mplane"
    layout = ([fmt_plane(0, 3, 4, 2, 8)] if one else
              [fmt_plane(0, 4, 6, 3, 20), fmt_plane(1, 4, 6, 2, 12)])
    active = ([descriptor(0, "C", 12288, 12)] if one else
              [descriptor(0, "A", 4096, 24), descriptor(1, "B", 8192, 16)])
    pad = [descriptor(i, "unused", 16384+i, 33) for i in range(len(active), 4)]
    rows = [event("format", "FORMAT_BOUND", layout=layout),
            event("query", "DESCRIBED", index=0, array_slots=4, returned=len(active),
                  descriptors=active+pad)]
    if case == "query-only":
        return rows
    for d in active:
        idx = d["plane"]
        rows.append(event("map", "MAPPED" if idx == len(active)-1 else "PARTIAL",
                          plane=idx, index=0, storage=d["storage"], map_offset=d["map_offset"],
                          length=d["length"]))
        if case == "partial-map":
            return rows
    rows.append(event("queue", "QUEUED", index=0))
    if case == "no-frame":
        return rows + [event("dequeue", "QUEUED", error="EAGAIN", packet=None)]
    windows = [(1, 8)] if one else [(2, 18), (3, 13)]
    planes = [dict(plane=d["plane"], length=d["length"], data_offset=begin, bytesused=end)
              for d, (begin, end) in zip(active, windows)]
    packet = dict(index=0, sequence=0, timestamp=25, time_kind="paper-step",
                  top_bytesused=77, returned=len(planes), planes=planes,
                  error_flag=case == "error-returned")
    if packet["error_flag"]:
        return rows + [event("dequeue", "QUARANTINED", error=None, packet=packet)]
    return rows + [event("dequeue", "RETURNED", error=None, packet=packet),
                   event("inspect", "INSPECTED")]


def no_frame(step, reason):
    return {"step": step, "scope": SCOPE, "kind": "not_observed", "reason": reason,
            "index": None, "sequence": None, "timestamp": None, "time_kind": None, "planes": None}


def plane_layout(items):
    check(0 < len(items) <= 8, "layout-count")
    for i, p in enumerate(items):
        check(p["plane"] == i and 0 < p["row_bytes"] <= p["stride"]
              and p["rows"] > 0, "layout-shape")
        check((p["rows"]-1)*p["stride"]+p["row_bytes"] <= p["sizeimage"] <= 64, "sizeimage")
    return items


def expand_metadata(plane_rows, descriptions, expected):
    check(len(plane_rows) == len(descriptions) == len(expected), "dq-count")
    result = []
    for i, (raw, d, p) in enumerate(zip(plane_rows, descriptions, expected)):
        check(raw["plane"] == i, "dq-plane-order")
        cap, start, stop = (raw[k] for k in ("length", "data_offset", "bytesused"))
        check(cap == d["length"] and 0 <= start <= stop <= cap, "payload-bounds")
        min_span = (p["rows"]-1)*p["stride"]+p["row_bytes"]
        check(stop-start >= min_span, "visible-span")
        result.append({"plane": i, "window": [start, stop], "length": cap,
                       "data_offset": start, "bytesused": stop, "payload": stop-start,
                       "sizeimage": p["sizeimage"], "map_offset": d["map_offset"],
                       "storage": d["storage"], "payload_sum": None, "visible_sum": None})
    return result


def audit(case, events):
    state = "FORMAT_PENDING"
    layout = desc = saved = array_slots = returned = None
    frames, trace = [], []
    mapped = {}
    for step, ev in enumerate(events):
        check(ev["scope"] == SCOPE, "scope")
        before, action = state, ev["action"]
        if action == "format":
            check(state == "FORMAT_PENDING", "format-order")
            layout = plane_layout(ev["layout"])
            state = "FORMAT_BOUND"
        elif action == "query":
            check(state == "FORMAT_BOUND" and ev["index"] == 0, "query-order")
            array_slots, returned, all_items = (ev[k] for k in ("array_slots", "returned", "descriptors"))
            check(0 < returned <= array_slots == len(all_items) <= 8, "descriptor-count")
            check(returned == len(layout), "format-count")
            desc = all_items[:returned]
            for i, (d, p) in enumerate(zip(desc, layout)):
                check(d["plane"] == i and p["sizeimage"] <= d["length"] <= 64, "query-plane")
            check(len({r["storage"] for r in desc}) == len(desc), "storage-identity")
            frames.append(no_frame(step, "query-is-not-frame"))
            state = "DESCRIBED"
        elif action == "map":
            check(state in ("DESCRIBED", "PARTIAL") and ev["index"] == 0, "map-order")
            i = ev["plane"]
            check(0 <= i < len(desc) and i not in mapped, "map-plane")
            d = desc[i]
            keys = ("storage", "map_offset", "length")
            check(all(ev[k] == d[k] for k in keys), "map-reference")
            # Generate marker indices, not image/pixel bytes.
            base = 2000 if d["storage"] == "B" else 1000
            mapped[i] = tuple(base+j for j in range(d["length"]))
            state = "MAPPED" if len(mapped) == len(desc) else "PARTIAL"
        elif action == "queue":
            check(state == "MAPPED" and ev["index"] == 0, "queue-order")
            state = "QUEUED"
        elif action == "dequeue":
            check(state == "QUEUED", "dequeue-order")
            packet, error = ev["packet"], ev["error"]
            if error is not None:
                check(error == "EAGAIN" and packet is None, "not-returned")
                frames.append(no_frame(step, "would-block"))
            else:
                check(packet is not None and packet["index"] == 0 and
                      packet["returned"] == returned, "returned-header")
                check(packet["sequence"] >= 0 and packet["timestamp"] >= 0
                      and packet["time_kind"] == "paper-step", "metadata")
                plane_rows = expand_metadata(packet["planes"], desc, layout)
                saved = dict(step=step, scope=SCOPE, index=0, sequence=packet["sequence"],
                             timestamp=packet["timestamp"], time_kind=packet["time_kind"],
                             planes=plane_rows, return_flag_error=packet["error_flag"])
                if packet["error_flag"]:
                    frames.append(dict(saved, kind="quarantined", reason="error-flag"))
                    state = "QUARANTINED"
                else:
                    state = "RETURNED"
        elif action == "inspect":
            check(state == "RETURNED", "inspect-order")
            for i, (meta, p) in enumerate(zip(saved["planes"], layout)):
                first, last = meta["window"]
                store = mapped[i]
                meta["payload_sum"] = sum(store[first:last])
                starts = (first+r*p["stride"] for r in range(p["rows"]))
                meta["visible_sum"] = sum(sum(store[j:j+p["row_bytes"]]) for j in starts)
            frames.append(dict(saved, step=step, returned_at=saved["step"],
                               kind="useful", reason="checked-per-plane"))
            state = "INSPECTED"
        else:
            raise ValueError("unknown-step")
        check(ev["after"] == state, "state-claim")
        trace.append(dict(step=step, before=before, action=action, after=state, scope=SCOPE,
                          mapped=sorted(mapped)))
    return {"case": case, "scope": SCOPE, "result": state, "configured_planes": len(layout),
            "array_slots": array_slots, "returned_planes": returned, "mapped": sorted(mapped),
            "frames": frames, "trace": trace, "raw_steps": events}


def altered(name):
    case = {"error-adopt": "error-returned", "would-block-adopt": "no-frame"}.get(name, "two-split")
    rows = copy.deepcopy(fixture(case))
    if name == "count-as-bytes":
        rows[1]["returned"] = 40
    elif name == "missing-plane":
        rows[1]["returned"] = 1
    elif name == "swapped-plane":
        rows[5]["packet"]["planes"].reverse()
    elif name == "reuse-tail":
        rows[2]["plane"] = 2
    elif name == "wrong-map":
        rows[3]["map_offset"] = 4096
    elif name == "early-inspect":
        rows.insert(2, event("inspect", "INSPECTED"))
    elif name == "partial-queue":
        rows.pop(3)
    elif name == "bad-range":
        rows[5]["packet"]["planes"][1]["data_offset"] = 14
    elif name == "short-row":
        rows[5]["packet"]["planes"][1]["bytesused"] = 12
    elif name == "old-generation":
        rows[5]["scope"] = SCOPE[:3]+(2,)+SCOPE[4:]
    elif name == "error-adopt":
        rows.append(event("inspect", "INSPECTED"))
    elif name == "would-block-adopt":
        rows[-1]["packet"] = fixture("two-split")[5]["packet"]
    return case, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    fields = ap.add_mutually_exclusive_group()
    fields.add_argument("--evidence", action="store_true")
    fields.add_argument("--reject", choices=REJECT)
    opt = ap.parse_args()
    if opt.reject:
        code, reason = REJECT[opt.reject]
        try:
            audit(*altered(opt.reject))
        except ValueError as err:
            check(str(err) == reason, "unexpected-rejection:" + str(err))
            print("REJECT", opt.reject)
            return code
        raise ValueError("unexpected-acceptance")
    runs = [audit(name, fixture(name)) for name in CASES]
    if opt.evidence:
        print(json.dumps({"schema": "offline-v4l2-plane-v1", "runs": runs}, sort_keys=True, indent=2))
    else:
        for r in runs:
            useful = sum(f["kind"] == "useful" for f in r["frames"])
            rejected = sum(f["kind"] == "quarantined" for f in r["frames"])
            print(f"PASS {r['case']} useful={useful} quarantined={rejected} state={r['result']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
