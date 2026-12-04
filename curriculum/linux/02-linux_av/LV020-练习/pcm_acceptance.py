"""Self-contained arithmetic fixture: no media, hardware, external input, or network."""
import argparse
import json
from fractions import Fraction

# [rate, channels, bytes per channel slot, period frames]
REQUEST = [48000, 1, 2, 2]
EFFECTIVE = [48000, 2, 2, 2]
FEASIBLE = [[48000, 1, 2, 4], EFFECTIVE]
CAPS = (4, 3, 4)
START = 3
END = 4
LIMIT_PPM = 150

# Per step: source offered, capture request, capture service quota,
# bridge-to-playback quota, and playback demand if active.
PLAN = ((2, 3, 3, 2, 0), (3, 3, 2, 2, 2), (2, 3, 3, 2, 2), (0, 2, 2, 2, 3))
FAULT_PLAN = (PLAN[0], (5, 3, 2, 2, 2), PLAN[2], (0, 2, 2, 2, 5))

# Handwritten evidence, independent from the replay arithmetic below:
# bytes, capture admitted, capture lost, app read IDs, app committed IDs,
# actual play IDs, pad, end occupancies, and running/starting state.
HEAD = (8, (1, 2), (), (1, 2), (1, 2), (), 0, (0, 0, 2), "prefill")
ROW_FIELDS = ("bytes", "accepted", "lost", "read", "written", "real", "pad", "after", "phase")
CLEAN_ROWS = (
    HEAD,
    (8, (3, 4, 5), (), (3, 4), (3, 4), (1, 2), 0, (1, 0, 2), "running"),
    (12, (6, 7), (), (5, 6, 7), (5, 6), (3, 4), 0, (0, 1, 2), "running"),
    (0, (), (), (), (7,), (5, 6, 7), 0, (0, 0, 0), "running"),
)
FAULT_ROWS = (
    HEAD,
    (8, (3, 4, 5, 6), (7,), (3, 4), (3, 4), (1, 2), 0, (2, 0, 2), "running"),
    (12, (8, 9), (), (5, 6, 8), (5, 6), (3, 4), 0, (1, 1, 2), "running"),
    (4, (), (), (9,), (8, 9), (5, 6, 8, 9), 1, (0, 0, 0), "running"),
)
SCENARIOS = ("clean", "fault", "drift")
MUTATIONS = {
    "wrong-effective": (241, "effective"),
    "partial-frame": (242, "frame-byte"),
    "early-start": (243, "startup"),
    "wrong-owner": (244, "queue"),
    "missing-event": (245, "events"),
    "wrong-clock": (246, "reference"),
    "bent-clock": (247, "clock-segments"),
    "overlap-coverage": (248, "coverage-overlap"),
    "missing-tail": (253, "terminal-unknown"),
    "open-events": (254, "coverage-unknown"),
}


class Incomplete(ValueError):
    pass


def check(ok, reason, error=ValueError):
    if not ok:
        raise error(reason)


def fixture(name):
    plan, records = (FAULT_PLAN, FAULT_ROWS) if name == "fault" else (PLAN, CLEAN_ROWS)
    tag = name + "/pcm:g1"
    rows = []
    before = (0, 0, 0)
    for tick, record in enumerate(records):
        row = dict(zip(ROW_FIELDS, record))
        row.update(tick=tick, scope=tag, before=before)
        # Lane markers are integers in memory, not an audio data stream.
        row["lanes"] = tuple(mark for frame in row["read"] for mark in (10*frame+1, 10*frame+2))
        rows.append(row)
        before = row["after"]
    rate = name + "/rate:g1"
    marks = [{"scope": rate, "ref": "paper-ms", "ms": 1000*i,
              "capture": 5+48000*i, "playback": 9+(48024 if name == "drift" else 48000)*i}
             for i in range(3)]
    return {"schema": "pcm-evidence-v1", "policy_limit_ppm": LIMIT_PPM,
            "name": name, "scope": tag, "request": list(REQUEST), "effective": list(EFFECTIVE),
            "alternate_approved": True, "caps": CAPS, "start": START, "plan": plan, "rows": rows,
            "event_coverage": [(0, 2), (2, 4)],
            "events": [(1, "capture", "overrun", 1), (3, "playback", "underrun", 1)]
            if name == "fault" else [],
            "terminal": (tag, END, (0, 0, 0)),
            "rate_scope": rate, "rate_event_coverage": (0, 2000),
            "rate_events": (), "marks": marks}


def rate_audit(x):
    marks = x["marks"]
    rate_scope = x["name"] + "/rate:g1"
    check(x["rate_scope"] == rate_scope and len(marks) == 3, "rate-window")
    check(all(m["scope"] == rate_scope and m["ref"] == "paper-ms" for m in marks), "reference")
    check(tuple(m["ms"] for m in marks) == (0, 1000, 2000), "reference-marks")
    check(x["rate_event_coverage"] == (0, 2000) and not x["rate_events"], "rate-coverage")
    rates = tuple(tuple(Fraction((b[key]-a[key])*1000, b["ms"]-a["ms"])
                        for key in ("capture", "playback")) for a, b in zip(marks, marks[1:]))
    check(min(rates[0]) > 0 and rates[0] == rates[1], "clock-segments")
    capture, playback = rates[0]
    return (playback - capture) * 1_000_000 / capture


def audit(x):
    check(x["schema"] == "pcm-evidence-v1" and x["policy_limit_ppm"] == LIMIT_PPM, "contract")
    name = x["name"]
    tag = name + "/pcm:g1"
    plan = FAULT_PLAN if name == "fault" else PLAN
    check(x["scope"] == tag and x["plan"] == plan, "plan")
    check(x["request"] == REQUEST and REQUEST not in FEASIBLE, "request")
    check(x["alternate_approved"] and x["effective"] == EFFECTIVE
          and x["effective"] in FEASIBLE and x["caps"] == CAPS and x["start"] == START, "effective")
    frame_bytes = x["effective"][1] * x["effective"][2]
    check(x["terminal"] is not None and len(x["rows"]) == END, "terminal-unknown", Incomplete)
    check(x["terminal"][:2] == (tag, END), "terminal-scope")
    covered = 0
    for first, last in x["event_coverage"]:
        check(0 <= first < last <= END and first >= covered, "coverage-overlap")
        check(first == covered, "coverage-unknown", Incomplete)
        covered = last
    check(covered == END, "coverage-unknown", Incomplete)
    a = b = c = ()
    running = False
    source_id = 1
    expected_events = []
    counts = dict.fromkeys(("source", "accepted", "request", "read", "write", "due",
                            "real", "lost", "pad", "partial_calls", "zero_calls"), 0)
    for tick, (step, row) in enumerate(zip(plan, x["rows"])):
        offer, ask, granted, outgoing, demand = step
        check(row["scope"] == tag and row["tick"] == tick, "transaction-scope")
        check(row["before"] == tuple(map(len, (a, b, c))), "queue-before")
        offered = tuple(range(source_id, source_id+offer))
        source_id += offer
        free = CAPS[0] - len(a)
        admitted, lost = offered[:free], offered[free:]
        check(admitted == row["accepted"] and lost == row["lost"], "capture-admission")
        a += admitted
        n = min(ask, granted, len(a), CAPS[1]-len(b))
        check(row["bytes"] == n*frame_bytes, "frame-byte")
        check(row["read"] == a[:n], "read-prefix")
        check(row["lanes"][::2] == tuple(10*i+1 for i in a[:n])
              and row["lanes"][1::2] == tuple(10*i+2 for i in a[:n]), "lane-order")
        b += a[:n]
        a = a[n:]
        k = min(outgoing, len(b), CAPS[2]-len(c))
        check(row["written"] == b[:k], "write-prefix")
        c += b[:k]
        b = b[k:]
        running = running or len(c) >= START
        check(row["phase"] == ("running" if running else "prefill"), "startup")
        due = demand if running else 0
        real, c = c[:due], c[due:]
        pad = due - len(real)
        check(row["real"] == real and row["pad"] == pad, "playback")
        check(row["after"] == tuple(map(len, (a, b, c))), "queue")
        if lost:
            expected_events.append((tick, "capture", "overrun", len(lost)))
        if pad:
            expected_events.append((tick, "playback", "underrun", pad))
        for key, value in zip(counts, (offer, len(admitted), ask, n, k, due, len(real),
                                       len(lost), pad, int(0 < n < ask), int(n == 0))):
            counts[key] += value
    tail = tuple(map(len, (a, b, c)))
    check(x["terminal"][2] == tail, "terminal-tail")
    check(expected_events == x["events"], "events")
    check(counts["source"] == counts["accepted"] + counts["lost"]
          and counts["accepted"] == counts["real"] + sum(tail)
          and counts["due"] == counts["real"] + counts["pad"], "totals")
    ppm = rate_audit(x)
    blocked = bool(expected_events or any(tail) or abs(ppm) > LIMIT_PPM)
    return {"evidence": "VERIFIED", "policy": "BLOCK" if blocked else "PASS",
            "relative_ppm": str(ppm), "counts": counts, "queue_tail": tail,
            "event_count": {role: sum(event[1] == role for event in expected_events)
                            for role in ("capture", "playback")}}


def altered(name):
    x = fixture("fault" if name in ("missing-event", "open-events") else "clean")
    if name == "wrong-effective":
        x["effective"] = list(REQUEST)
    elif name == "partial-frame":
        x["rows"][0]["bytes"] = 6
    elif name == "early-start":
        x["rows"][0]["phase"] = "running"
    elif name == "wrong-owner":
        x["rows"][2]["after"] = (0, 2, 1)
    elif name == "missing-event":
        x["events"].pop()
    elif name == "wrong-clock":
        x["marks"][1]["ref"] = "unmapped-local"
    elif name == "bent-clock":
        x["marks"][1]["capture"] += 1
    elif name == "overlap-coverage":
        x["event_coverage"][1] = (1, 4)
    elif name == "missing-tail":
        x["terminal"] = None
    elif name == "open-events":
        x["event_coverage"].pop()
    return x


def negative(name):
    code, reason = MUTATIONS[name]
    try:
        audit(altered(name))
    except ValueError as err:
        check(str(err) == reason and isinstance(err, Incomplete) == (code >= 253),
              "unexpected-disposition:" + str(err))
        print("UNKNOWN" if code >= 253 else "REJECT", name)
        return code
    raise ValueError("unexpected-verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_mutually_exclusive_group()
    cmd.add_argument("--case", choices=SCENARIOS, default="clean")
    cmd.add_argument("--bundle", choices=SCENARIOS)
    cmd.add_argument("--mutate", choices=MUTATIONS)
    opt = parser.parse_args()
    if opt.mutate:
        return negative(opt.mutate)
    x = fixture(opt.bundle or opt.case)
    q = audit(x)
    if opt.bundle:
        print(json.dumps(dict(x, claim=q), sort_keys=True, indent=2))
        return 0
    c = q["counts"]
    print(f"VERIFIED {x['name']} policy={q['policy']} offered={c['source']} real={c['real']}"
          f" lost={c['lost']} pad={c['pad']} relative_ppm={q['relative_ppm']}")
    return 0 if q["policy"] == "PASS" else 32


if __name__ == "__main__":
    raise SystemExit(main())
