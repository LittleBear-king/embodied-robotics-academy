#!/usr/bin/env python3
"""Pure event-model UDP receiver log; no sockets, clocks, files or real media."""
import argparse
from collections import deque
from itertools import product
import json
import sys

CURRENT = "G-now"
OLD = "G-old"
CAPACITY = 2

# Phase: receive calls first, then ingress at the same tick; stable list order within a phase.
# Data is only metadata for a fictitious source, not real protocol traffic.
DEADLINES = (7, 8, 8, 9, 10, 11, 15, 19, 17, 20, 19, 20, 15)
LENGTHS = (4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 0, 4, 5)
ARRIVALS = (
    (1, OLD, 2, 0), (4, CURRENT, 0, 0), (5, CURRENT, 2, 0),
    (11, CURRENT, 1, 0), (12, CURRENT, 12, 0),
    (14, CURRENT, 6, 0), (14, CURRENT, 7, 0), (15, CURRENT, 8, 0),
    (17, CURRENT, 10, 0), (18, CURRENT, 2, 1), (19, CURRENT, 9, 0),
    (21, CURRENT, 3, 0),
)
READS = ((2, 4), (3, 4), (6, 4), (7, 4), (13, 4), (13, 3), (16, 4),
         (18, 4), (19, 4), (20, 4), (21, 4), (22, 4))


def need(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def put(q, value, capacity):
    if len(q) >= capacity:
        return False
    q.append(value)
    return True


def take(q):
    return q.popleft() if q else None


def name(g, seq, copy):
    return f"{g}:{seq}:{copy}"


def sender(horizon):
    rows = []
    for seq, (deadline, n) in enumerate(zip(DEADLINES, LENGTHS)):
        if seq > horizon:
            continue
        disposition = "NOT_ATTEMPTED" if seq == 5 else ("REJECTED" if seq == 4 else "SUBMITTED")
        egress = min(seq + 1, 12) if disposition == "SUBMITTED" and seq != 11 else None
        rows.append({"seq": seq, "generation": CURRENT, "planned_tick": seq,
                     "length": n, "deadline": deadline, "send_state": disposition,
                     "send_tick": seq if disposition != "NOT_ATTEMPTED" else None,
                     "egress_tick": egress if egress is not None and egress <= horizon else None})
    return rows


def intervals_contain(tick, gaps):
    return any(lo <= tick < hi for lo, hi in gaps)


def simulate(horizon, gaps=()):
    plan = sender(horizon)
    pending = deque()
    timeline, reads, ingress = [], [], []
    successes = {}
    for tick in range(horizon + 1):
        for rt, limit in READS:
            if rt != tick:
                continue
            before = len(pending)
            p = take(pending)
            if p is None:
                timeline.append({"tick": tick, "event": "EMPTY_POLL", "before": before, "after": before})
                continue
            accepted = min(limit, p["length"])
            if p["generation"] != CURRENT:
                status = "FOREIGN_GENERATION"
            elif accepted < p["length"]:
                status = "APP_TRUNCATED"
            elif p["seq"] in successes:
                status = "DUPLICATE"
            else:
                status = "ON_TIME" if tick <= plan[p["seq"]]["deadline"] else "LATE"
            read = dict(p, time=tick, copied_length=accepted, state=status)
            reads.append(read)
            if status in ("ON_TIME", "LATE"):
                successes[p["seq"]] = read
            timeline.append({"tick": tick, "event": "POP", "id": p["id"],
                             "before": before, "after": len(pending), "outcome": status,
                             "wire_length": p["length"], "copied_length": accepted})
        for at, g, seq, copy in ARRIVALS:
            if at != tick:
                continue
            if g == CURRENT:
                e = plan[seq]["egress_tick"]
                need(e is not None and e <= tick, "fixture_arrival_before_witnessed_egress")
            p = {"generation": g, "seq": seq, "copy": copy, "id": name(g, seq, copy),
                 "length": LENGTHS[seq]}
            before = len(pending)
            accepted = put(pending, p, CAPACITY)
            ingress.append(dict(p, tick=tick, observed=not intervals_contain(tick, gaps),
                                queue_in=accepted))
            timeline.append({"tick": tick, "event": "ADMIT" if accepted else "QUEUE_DROP",
                             "id": p["id"], "before": before, "after": len(pending)})
    rows = []
    for p in plan:
        seq = p["seq"]
        arrivals = [a for a in ingress if a["generation"] == CURRENT and a["seq"] == seq]
        raw = successes.get(seq)
        if raw is None:
            raw = next((x for x in reads if x["generation"] == CURRENT and x["seq"] == seq), None)
        relevant_copy = raw["copy"] if raw else 0
        trace = next((x for x in arrivals if x["observed"] and x["copy"] == relevant_copy), None)
        dropped = next((x for x in arrivals if not x["queue_in"]), None)
        later = None
        if raw:
            status = raw["state"]
            if status == "LATE":
                later = ("INGRESS_TIME_UNOBSERVED" if trace is None else
                         "ALREADY_LATE_AT_INGRESS" if trace["tick"] > p["deadline"] else "AFTER_INGRESS")
        elif any(x["generation"] == CURRENT and x["seq"] == seq for x in pending):
            status = "PENDING_AT_CUT"
        elif dropped:
            status = "RX_QUEUE_DROP"
        elif p["send_state"] == "REJECTED":
            status = "SEND_REJECTED"
        elif p["send_state"] == "NOT_ATTEMPTED":
            status = "NOT_ATTEMPTED"
        elif p["egress_tick"] is None:
            status = "EGRESS_NOT_WITNESSED"
        elif any(e > p["egress_tick"] and s <= horizon for s, e in gaps):
            status = "INGRESS_COVERAGE_INCOMPLETE"
        else:
            status = "BETWEEN_WITNESSES_BY_CUT"
        rows.append(dict(p, status=status, ingress_tick=trace["tick"] if trace else None,
                         drop_tick=dropped["tick"] if dropped else None,
                         read_tick=raw["time"] if raw else None,
                         copied_length=raw["copied_length"] if raw else None, late_boundary=later,
                         deadline_met_by_cut=True if status == "ON_TIME" else
                         False if horizon >= p["deadline"] else None))
    totals = {
        "planned": len(plan),
        "attempted": sum(r["send_tick"] is not None for r in plan),
        "submitted": sum(r["send_state"] == "SUBMITTED" for r in plan),
        "egress_witnessed": sum(r["egress_tick"] is not None for r in plan),
        "ingress_observed_unique": len({(r["generation"], r["seq"])
                                        for r in ingress if r["observed"] and r["generation"] == CURRENT}),
        "logical_on_time": sum(r["status"] == "ON_TIME" for r in rows),
        "logical_late": sum(r["status"] == "LATE" for r in rows),
        "rx_drop_datagrams": sum(not r["queue_in"] for r in ingress),
        "queue_admitted_datagrams": sum(r["queue_in"] for r in ingress),
        "rx_pops": len(reads), "queue_pending": len(pending),
        "duplicates": sum(r["state"] == "DUPLICATE" for r in reads),
        "foreign": sum(r["state"] == "FOREIGN_GENERATION" for r in reads),
        "truncated": sum(r["state"] == "APP_TRUNCATED" for r in reads),
        "empty_polls": sum(r["event"] == "EMPTY_POLL" for r in timeline),
    }
    need(len(ingress) == totals["queue_admitted_datagrams"] + totals["rx_drop_datagrams"]
         and totals["queue_admitted_datagrams"] == len(reads) + len(pending),
         "queue_conservation")
    need(len(reads) == sum(totals[k] for k in (
        "logical_on_time", "logical_late", "duplicates", "foreign", "truncated")),
        "read_classification_partition")
    return {"horizon_inclusive": horizon, "capacity": CAPACITY,
            "ingress_gaps_half_open": [list(g) for g in gaps], "planned": rows,
            "queue_events": timeline, "reads": reads, "queue_pending_receipts": [q["id"] for q in pending],
            "ingress_trace": [{k: v for k, v in a.items() if k not in ("observed", "queue_in")}
                              for a in ingress if a["observed"]], "totals": totals}


def independent_queue_profiles():
    tested = 0
    for c in range(1, 4):
        for steps in product(("ARRIVE", "READ", "IDLE"), repeat=6):
            q = deque()
            model_depth = passes = drops = empty = 0
            admitted, popped = [], []
            ref_admit = ref_pop = ref_drop = ref_empty = 0
            for i, op in enumerate(steps):
                if op == "ARRIVE":
                    if put(q, i, c):
                        admitted.append(i)
                    else:
                        drops += 1
                    ref_drop += int(model_depth == c)
                    ref_admit += int(model_depth < c)
                    model_depth = min(c, model_depth + 1)
                elif op == "READ":
                    r = take(q)
                    if r is None:
                        empty += 1
                    else:
                        popped.append(r)
                        passes += 1
                    ref_empty += int(model_depth == 0)
                    ref_pop += int(model_depth > 0)
                    model_depth = max(0, model_depth - 1)
                need((len(q), len(admitted), passes, drops, empty) ==
                     (model_depth, ref_admit, ref_pop, ref_drop, ref_empty)
                     and popped + list(q) == admitted, "independent_reference_mismatch")
            tested += 1
    return tested


def one_way(delta, offset):
    if offset is None:
        return None
    lo, hi = offset
    return [delta - hi, delta - lo]


def evidence():
    bounds = one_way(12, (-5, 7))
    return {"at_20": simulate(20), "at_22": simulate(22), "visibility_gap": simulate(20, ((14, 15),)),
            "independent_queue_profiles": independent_queue_profiles(),
            "clock": {"observed_cross_domain_difference": 12, "offset_interval": [-5, 7],
                      "one_way_interval": bounds, "unmapped": one_way(12, None),
                      "deadline_10": "UNDECIDABLE" if bounds[0] <= 10 < bounds[1] else "DECIDABLE"}}


NAMES = ("submit-is-delivery", "ordinal-gap-is-loss", "ingress-is-adoption", "overflow-is-transit",
         "silence-is-permanent", "no-unit-clock", "local-zero-is-empty", "truncated-is-not-arrived",
         "stale-generation", "duplicate-credit", "deadline-no-target")


def reject(key, d):
    a, b, h = (d[k]["planned"] for k in ("at_20", "at_22", "visibility_gap"))
    reads = d["at_20"]["reads"]
    rules = (
        (241, "SUBMISSION_NOT_DELIVERY", a[11]["send_state"] == "SUBMITTED" and a[11]["read_tick"] is None),
        (242, "MISSING_ORDER_NOT_MISSING_DATAGRAM", a[2]["read_tick"] < a[1]["read_tick"]),
        (243, "READ_AFTER_INGRESS", a[6]["ingress_tick"] <= a[6]["deadline"] < a[6]["read_tick"]),
        (244, "EXPLICIT_LOCAL_QUEUE_BOUNDARY", a[8]["drop_tick"] == a[8]["ingress_tick"] == 15),
        (245, "WINDOW_AND_VISIBILITY_LIMIT_THE_CLAIM", a[3]["status"] == "BETWEEN_WITNESSES_BY_CUT"
         and b[3]["status"] == "LATE" and h[3]["status"] == "INGRESS_COVERAGE_INCOMPLETE"),
        (246, "NO_ONE_WAY_TIME_WITHOUT_MAPPING", d["clock"]["unmapped"] is None and
         d["clock"]["deadline_10"] == "UNDECIDABLE"),
        (247, "ZERO_PAYLOAD_IS_REAL_DATAGRAM", a[10]["length"] == a[10]["copied_length"] == 0
         and a[10]["status"] == "ON_TIME" and d["at_20"]["totals"]["empty_polls"] == 1),
        (248, "PARSE_REJECTION_AFTER_READ", a[12]["copied_length"] < a[12]["length"]
         and a[12]["status"] == "APP_TRUNCATED" and a[12]["read_tick"] is not None),
        (249, "ROLL_IDENTITY_NOT_ORDINAL_ALONE", reads[0]["seq"] == a[2]["seq"]
         and reads[0]["generation"] != a[2]["generation"]),
        (250, "ONE_LOGICAL_ADOPTION_PER_ID", sum(x["generation"] == CURRENT and x["seq"] == 2 for x in reads) == 2
         and a[2]["status"] == "ON_TIME" and reads[-1]["state"] == "DUPLICATE"),
        (251, "DEADLINE_METRIC_NOT_EVENTUAL_RECEIPT", a[9]["status"] == "PENDING_AT_CUT"
         and b[9]["status"] == "LATE" and a[9]["deadline_met_by_cut"] is False),
    )
    code, reason, seen = rules[NAMES.index(key)]
    need(seen, f"{key}: rejection not witnessed")
    print(f"{key}: {reason}")
    return code


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence", action="store_true")
    g.add_argument("--reject", choices=NAMES)
    args = p.parse_args()
    try:
        d = evidence()
        if args.reject:
            return reject(args.reject, d)
        print(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        return 0
    except RuntimeError as e:
        print(f"UNVERIFIED: {e}", file=sys.stderr)
        return 70


if __name__ == "__main__":
    sys.exit(main())
