#!/usr/bin/env python3
"""Owned paper delivery timelines only; no packet bytes or transport I/O."""
import argparse
from itertools import product
import json
import sys
from typing import NamedTuple, Optional


class Reject(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Reject(reason)


class Unit(NamedTuple):
    label: str
    due: int
    original_rx: Optional[int] = None
    gap: Optional[int] = 10
    actual_return: int = 3
    cache_expiry: int = 40
    feedback_visible: bool = True
    repair_visible: bool = True
    active_end: int = 40
    other_ready: int = 0
    estimated_return: Optional[int] = 3
    original_tx: int = 2


UNITS = (
    Unit("A", 12, original_rx=5, gap=None),
    Unit("B", 20, original_rx=12),
    Unit("C", 20),
    Unit("D", 20, actual_return=6),
    Unit("E", 16),
    Unit("F", 24, cache_expiry=14),
    Unit("G", 26, feedback_visible=False),
    Unit("H", 26, estimated_return=None),
    Unit("I", 22, original_rx=17),
    Unit("J", 26, repair_visible=False),
    Unit("K", 20, active_end=16),
    Unit("L", 20, other_ready=21),
    Unit("M", 24, gap=None, original_tx=8),
)
BY_NAME = {u.label: u for u in UNITS}


class Timeline(NamedTuple):
    decision: str
    request: Optional[int]
    feedback_rx: Optional[int]
    sent: Optional[int]
    repair_rx: Optional[int]
    ready: Optional[int]
    adopted: Optional[str]
    why: str


def decision(gap, guard, due, original, estimate):
    if gap is None:
        return "no_gap", None
    action = gap + guard
    if original is not None and original <= action:
        return "reordered_before_feedback", None
    if estimate is not None:
        if action > due:
            return "insufficient_window", None
        if None in estimate:
            return "unknown_budget", None
        if action + sum(estimate) > due:
            return "insufficient_window", None
    return "requested", action


def replay(u, guarded=True):
    estimate = (2, 1, u.estimated_return, 2) if guarded else None
    decision_kind, rq = decision(u.gap, 2 if guarded else 0, u.due, u.original_rx,
                                 estimate)
    f = rq + 2 if rq is not None and u.feedback_visible else None
    tx = f + 1 if f is not None and f < u.cache_expiry else None
    rx = tx + u.actual_return if tx is not None and u.repair_visible else None
    eligible = [(t, order, tag) for order, (t, tag) in enumerate(
        ((u.original_rx, "original"), (rx, "repair"))
    ) if t is not None and t < u.active_end]
    ready, adopted = None, None
    if eligible:
        first, _, adopted = min(eligible)
        ready = max(first + 2, u.other_ready)
    if f is not None and tx is None:
        why = "cache_expired"
    elif rq is not None and f is None:
        why = "feedback_not_seen"
    elif tx is not None and rx is None:
        why = "repair_not_seen"
    elif rx is not None and rx >= u.active_end:
        why = "retired_source"
    elif rq is None and u.original_rx is None and u.gap is None:
        why = "tail_unobserved_by_gap_detector"
    else:
        why = ""
    return Timeline(decision_kind, rq, f, tx, rx, ready, adopted, why)


def verdict(u, result, horizon):
    if horizon < u.due:
        return "pending"
    if result.ready is None or result.ready > horizon:
        return "unready"
    return "timely" if result.ready <= u.due else "late"


def consume_identity(original_scope, feedback_scope):
    require(original_scope == feedback_scope, "original_stream_identity_required")
    return original_scope


def serial_service(order, start=12):
    result = []
    remaining = {"retry": 6, "fresh": 4}
    for time, name in enumerate(order, start):
        due = 16
        ready = time + remaining[name]
        result.append([name, time, ready, ready <= due])
    return result


def independent_grid():
    n = 0
    for gap, guard, due, original in product(range(3), range(4), range(13),
                                            (None, 0, 2, 4)):
        waits = set(range(gap, gap + guard))
        first_usable_tick = next(t for t in range(gap, gap + 5) if t not in waits)
        for phases in product((0, 1, None), repeat=4):
            original_already_seen = original in range(first_usable_tick + 1)
            if original_already_seen:
                want = ("reordered_before_feedback", None)
            elif first_usable_tick not in range(due + 1):
                want = ("insufficient_window", None)
            elif None in phases:
                want = ("unknown_budget", None)
            else:
                legal = set(range(due + 1))
                for phase in reversed(phases):
                    legal = {t - phase for t in legal if t >= phase}
                want = (("requested", first_usable_tick) if first_usable_tick in legal
                        else ("insufficient_window", None))
            require(decision(gap, guard, due, original, phases) == want,
                    "finite_budget_oracle")
            n += 1
    return n


def policy_counts(records):
    timely = sum(verdict(u, x, u.due) == "timely" for u, x in zip(UNITS, records))
    return [len(records), *(sum(x[i] is not None for x in records) for i in range(1, 5)),
            timely, len(records) - timely]


def historic_misses(records):
    return [u.label for u, x in zip(UNITS, records)
            if verdict(u, x, u.due) != "timely"]


def timely_sources(records):
    return [sum(verdict(u, x, u.due) == "timely" and x.adopted == src
                for u, x in zip(UNITS, records))
            for src in ("original", "repair")]


def evidence():
    for u in UNITS:
        require(0 <= u.original_tx <= u.due and
                (u.original_rx is None or u.original_tx <= u.original_rx) and
                (u.gap is None or u.original_tx <= u.gap), "chronological_fixture")
    actual = [replay(u) for u in UNITS]
    eager = [replay(u, False) for u in UNITS]
    report = dict(zip(BY_NAME, actual))
    return {
        "eager_counts": policy_counts(eager),
        "guarded_counts": policy_counts(actual),
        "history": [historic_misses(eager), historic_misses(actual)],
        "timely_sources": [timely_sources(eager), timely_sources(actual)],
        "guarded": {u.label: [*x[:-1], verdict(u, x, 30)] for u, x in zip(UNITS, actual)},
        "why": {u.label: x.why for u, x in zip(UNITS, actual) if x.why},
        "at20": [verdict(BY_NAME[k], report[k], 20) for k in ("C", "D", "M")],
        "eager_I": [eager[8].repair_rx, BY_NAME["I"].original_rx, eager[8].adopted],
        "staging": serial_service(("retry", "fresh")),
        "fresh_first": serial_service(("fresh", "retry")),
        "grid": independent_grid(),
    }


def rejection(name):
    if name == "gap_proves_loss":
        b = BY_NAME["B"]
        require(b.original_rx is None, "later_original_is_possible")
    elif name == "forget_guard_time":
        e = BY_NAME["E"]
        estimate = (1, 1, 2, 2)
        require(decision(e.gap, 0, e.due, None, estimate)
                == decision(e.gap, 2, e.due, None, estimate),
                "decision_uses_current_slack")
    elif name == "request_implies_arrival":
        g = replay(BY_NAME["G"])
        require(g.request is None or g.feedback_rx is not None,
                "feedback_receipt_not_proven")
    elif name == "egress_implies_arrival":
        j = replay(BY_NAME["J"])
        require(j.sent is None or j.repair_rx is not None,
                "retransmission_ingress_not_proven")
    elif name == "cache_boundary_inclusive":
        f = BY_NAME["F"]
        x = replay(f)
        require(x.feedback_rx != f.cache_expiry or x.sent is not None,
                "expired_at_lookup_boundary")
    elif name == "prediction_is_guarantee":
        d = BY_NAME["D"]
        x = replay(d)
        require(x.decision != "requested" or verdict(d, x, 30) == "timely",
                "predicted_not_realized")
    elif name == "decode_budget_ignored":
        l = BY_NAME["L"]
        x = replay(l)
        require(x.repair_rx is None or x.repair_rx > l.due or x.ready <= l.due,
                "unit_completion_required")
    elif name == "duplicate_wins_twice":
        i = BY_NAME["I"]
        x = replay(i)
        received = sum(t is not None and t < i.active_end
                       for t in (i.original_rx, x.repair_rx))
        require(received == int(x.adopted is not None), "single_accepted_unit")
    elif name == "retired_repair_adopted":
        k = BY_NAME["K"]
        x = replay(k)
        require(x.repair_rx is None or x.adopted == "repair",
                "active_source_epoch_required")
    elif name == "tail_zero_gap_is_success":
        m = BY_NAME["M"]
        require(m.gap is not None or verdict(m, replay(m), 30) == "timely",
                "unseen_tail_not_covered")
    elif name == "late_rewrites_history":
        d = BY_NAME["D"]
        x = replay(d)
        require(x.ready is None or verdict(d, x, d.due) == "timely",
                "historical_deadline_immutable")
    elif name == "retry_priority_always_better":
        first = serial_service(("retry", "fresh"))
        better = serial_service(("fresh", "retry"))
        require(sum(row[-1] for row in first) >= sum(row[-1] for row in better),
                "shared_service_opportunity_cost")
    elif name == "unknown_budget_is_zero":
        h = BY_NAME["H"]
        require(decision(h.gap, 2, h.due, h.original_rx, (2, 1, 0, 2))[0]
                == replay(h).decision, "bounded_budget_required")
    elif name == "feedback_targets_repair_id":
        consume_identity(("media", 3, 700), ("repair", 3, 900))


CASES = {
    "gap_proves_loss": (241, "later_original_is_possible"),
    "forget_guard_time": (242, "decision_uses_current_slack"),
    "request_implies_arrival": (243, "feedback_receipt_not_proven"),
    "egress_implies_arrival": (244, "retransmission_ingress_not_proven"),
    "cache_boundary_inclusive": (245, "expired_at_lookup_boundary"),
    "prediction_is_guarantee": (246, "predicted_not_realized"),
    "decode_budget_ignored": (247, "unit_completion_required"),
    "duplicate_wins_twice": (248, "single_accepted_unit"),
    "retired_repair_adopted": (249, "active_source_epoch_required"),
    "tail_zero_gap_is_success": (250, "unseen_tail_not_covered"),
    "late_rewrites_history": (251, "historical_deadline_immutable"),
    "retry_priority_always_better": (252, "shared_service_opportunity_cost"),
    "unknown_budget_is_zero": (253, "bounded_budget_required"),
    "feedback_targets_repair_id": (254, "original_stream_identity_required"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence", action="store_true")
    mode.add_argument("--reject", choices=CASES)
    args = parser.parse_args()
    if args.evidence:
        try:
            print(json.dumps(evidence(), sort_keys=True))
            return 0
        except Reject as error:
            print(f"UNVERIFIED: {error}", file=sys.stderr)
            return 70
    status, reason = CASES[args.reject]
    try:
        rejection(args.reject)
    except Reject as error:
        if str(error) == reason:
            print(f"{args.reject}: {reason}", file=sys.stderr)
            return status
        print(f"UNVERIFIED: {error}", file=sys.stderr)
        return 70
    print(f"UNVERIFIED: {args.reject} was not rejected", file=sys.stderr)
    return 70


if __name__ == "__main__":
    sys.exit(main())
