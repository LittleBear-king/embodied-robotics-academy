#!/usr/bin/env python3
"""Auditable synthetic loopback ledger. No actual network, codec, or device."""
import argparse
from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import combinations_with_replacement, product
import json
import sys
from typing import Optional


class Reject(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Reject(reason)


@dataclass(frozen=True)
class Repair:
    gap: int
    feedback_tx: int
    feedback_rx: Optional[int]
    tx: int
    rx: int
    seq: int


@dataclass(frozen=True)
class Unit:
    label: str
    track: str
    epoch: int
    plan: int
    due: int
    produced: Optional[int] = None
    admitted: Optional[int] = None
    tx: Optional[int] = None
    seq: Optional[int] = None
    ingress: tuple = ()
    prep: int = 3
    coverage: bool = True
    reason: Optional[str] = None
    ended: Optional[int] = None
    repair: Optional[Repair] = None


UNITS = (
    Unit("A0", "a", 1, 0, 18, 0, 1, 4, 100, (6,)),
    Unit("V0", "v", 1, 0, 18, 0, 1, 5, 65534, (8,)),
    Unit("V1", "v", 1, 2, 20, 2, 2, 6, 65535, (22,), prep=2,
         repair=Repair(10, 12, 14, 16, 18, 900)),
    Unit("V2", "v", 1, 4, 22, 4, 4, 8, 65536, (10, 11)),
    Unit("V3", "v", 1, 6, 23, 6, 7, reason="queue_expired", ended=16),
    Unit("V4", "v", 1, 11, 26, 11, 11, 14, 65537, coverage=False),
    Unit("V5", "v", 1, 15, 29, 15, 15, 19, 65538, (33,)),
    Unit("V6", "v", 2, 29, 35, 29, 29, 31, 100, (34,), prep=2),
    Unit("V7", "v", 2, 31, 39, reason="source_suppressed", ended=31),
)
H = 40
WINDOWS = {("a", 1): (0, 41), ("v", 1): (0, 28), ("v", 2): (28, 41)}
CONTROL = [[0, "description"], [2, "control_committed"], [3, "route_ready"],
           [28, "video_source_epoch_2"]]
PHASES = ("plan", "produce", "admit", "queue_expired", "source_suppressed",
          "original_tx", "gap_seen", "feedback_tx", "feedback_rx", "repair_tx",
          "original_rx", "repair_rx", "ready", "due")


def key(u):
    return u.track, u.epoch, u.label


def visible(t, cap):
    return t is not None and t <= cap


def in_epoch(u, tick):
    start, stop = WINDOWS[u.track, u.epoch]
    return start <= tick < stop


def inspect(u, cap):
    arrivals = [(t, 0, "original") for t in u.ingress if visible(t, cap)]
    if u.repair and visible(u.repair.rx, cap):
        arrivals.append((u.repair.rx, 1, "repair"))
    eligible = [row for row in arrivals if in_epoch(u, row[0])]
    if eligible:
        tick, _, kind = min(eligible)
        return arrivals, eligible, tick + u.prep, kind
    return arrivals, eligible, None, None


def verdict(cap, due, admitted, tx, raw, live, ready, coverage, reason=None, ended=None):
    if cap < due:
        return "pending"
    if reason is not None and visible(ended, cap):
        return reason
    if not visible(admitted, cap):
        return "not_admitted"
    if not visible(tx, cap):
        return "not_sent"
    if not raw:
        return "ingress_unseen" if coverage else "ingress_unknown"
    if not live:
        return "stale_epoch"
    if not visible(ready, cap):
        return "not_ready"
    return "timely" if ready <= due else "ready_after_due"


def state(u, cap):
    raw, live, ready, _ = inspect(u, cap)
    return verdict(cap, u.due, u.admitted, u.tx, raw, live, ready,
                   u.coverage, u.reason, u.ended)


def validate(u):
    require(u.plan <= u.due, "chronological_plan")
    if u.produced is not None:
        require(u.produced >= u.plan, "chronological_production")
    if u.admitted is not None:
        require(u.produced is not None and u.produced <= u.admitted,
                "positive_source_witness_required")
    if u.tx is not None:
        require(u.admitted is not None and u.admitted <= u.tx and u.tx >= 3
                and u.seq is not None and in_epoch(u, u.tx), "valid_egress_required")
    if u.ingress:
        require(u.tx is not None and all(t >= u.tx for t in u.ingress),
                "positive_egress_witness_required")
    if u.reason is not None:
        require(u.ended is not None and u.tx is None
                and (u.reason != "queue_expired" or u.admitted is not None),
                "local_terminal_boundary")
        if u.reason == "source_suppressed":
            require(u.produced is None and u.admitted is None,
                    "suppression_precedes_production")
    if u.repair is not None:
        r = u.repair
        require(u.tx is not None and r.feedback_rx is not None,
                "positive_source_witness_required")
        require(u.tx <= r.gap <= r.feedback_tx <= r.feedback_rx <= r.tx <= r.rx,
                "recover_chain_order")


def original_counters(units, horizon):
    prefix = sorted(u.seq for u in units if u.track == "v" and u.epoch == 1
                    for t in u.ingress if t <= horizon and in_epoch(u, t))
    require(bool(prefix), "source_report_base_not_set")
    base = 65534
    highest = max(prefix)
    expected = highest - base + 1
    holes = sorted(set(range(base, highest + 1)) - set(prefix))
    return highest, expected, len(prefix), expected - len(prefix), holes


def reports(units):
    rows = []
    old_expected, old_received = 0, 0
    for t in (14, 24):
        high, expected, received, lost, holes = original_counters(units, t)
        jump = expected - old_expected
        gap = jump - (received - old_received)
        field = (256 * gap) // jump if jump > 0 and gap > 0 else 0
        rows.append([t, high, expected, received, lost, holes, field])
        old_expected, old_received = expected, received
    return rows


def event_rows(units):
    rows = []
    for u in units:
        _, _, ready, _ = inspect(u, H)
        stamps = [("plan", u.plan), ("produce", u.produced), ("admit", u.admitted),
                  ("original_tx", u.tx), ("ready", ready), ("due", u.due),
                  *((("original_rx", t) for t in u.ingress))]
        if u.ended is not None:
            stamps.append((u.reason, u.ended))
        if u.repair:
            r = u.repair
            stamps.extend(zip(("gap_seen", "feedback_tx", "feedback_rx", "repair_tx",
                               "repair_rx"), (r.gap, r.feedback_tx, r.feedback_rx, r.tx, r.rx)))
        rows.extend([t, u.label, kind] for kind, t in stamps if t is not None)
    return sorted(rows, key=lambda row: (row[0], PHASES.index(row[2]), row[1]))


def independent_grid():
    tested = 0
    phases = range(4)
    for n in range(5):
        for ordered in combinations_with_replacement(phases, n):
            timeline = ordered + (None,) * (4 - n)
            a, t, r, u = timeline
            for stop, covered, cap, d in product((1, 2, 4), (False, True), range(5), range(5)):
                seen_raw = r in range(cap + 1)
                seen_live = seen_raw and r in range(stop)
                used_count = sum(tick in range(cap + 1) for tick in ordered)
                due_count = sum(tick in range(d + 1) for tick in ordered)
                if d not in range(cap + 1):
                    want = "pending"
                elif used_count <= 2:
                    want = ("not_admitted", "not_sent",
                            "ingress_unseen" if covered else "ingress_unknown")[used_count]
                elif not seen_live:
                    want = "stale_epoch"
                elif used_count == 3:
                    want = "not_ready"
                else:
                    want = "timely" if due_count == 4 else "ready_after_due"
                require(verdict(cap, d, a, t, seen_raw, seen_live, u, covered) == want,
                        "finite_stage_oracle")
                tested += 1
    return tested


def manifest(units):
    require(len({key(u) for u in units}) == len(units)
            and len({u.label for u in units}) == len(units), "one_playout_per_identity")
    for u in units:
        validate(u)
    choices = {u.label: state(u, H) for u in units}
    adopted = {u.label: list(inspect(u, H)[2:]) for u in units if choices[u.label] == "timely"}
    count = [
        len(units), sum(visible(u.produced, H) for u in units),
        sum(visible(u.admitted, H) for u in units),
        sum(visible(u.tx, H) for u in units),
        sum(u.repair is not None and visible(u.repair.tx, H) for u in units),
        sum(len(inspect(u, H)[0]) for u in units),
        sum(bool(inspect(u, H)[1]) for u in units),
        len(adopted), sum(v == "ready_after_due" for v in choices.values()),
        sum(v not in ("timely", "ready_after_due") for v in choices.values()),
    ]
    units_by_name = {u.label: u for u in units}
    v4 = units_by_name["V4"]
    return {
        "format": "lv060-synthetic-v1", "counts": count, "control": CONTROL,
        "scope": {"horizon": H, "time_unit": "synthetic_tick", "same_clock": True,
                  "mode": "in_memory_no_protocol_io", "due_inclusive": True,
                  "source_windows": [[track, epoch, *window]
                                     for (track, epoch), window in WINDOWS.items()]},
        "counts_order": ["planned", "produced", "admitted", "original_tx", "repair_tx",
                         "raw_ingress_occurrences", "eligible_unique_units",
                         "timely", "late_ready", "other_due"],
        "reports": reports(units), "playout": choices, "adopted": adopted,
        "cutoff_states": {u.label: state(u, u.due) for u in units},
        "cut_32": [state(units_by_name[k], 32) for k in ("V6", "V7")],
        "scope_contrast": [state(v4, H), state(replace(v4, coverage=True), H)],
        "video_wire": [[u.seq, u.seq % 65536] for u in units
                       if u.track == "v" and u.seq is not None],
        "events": event_rows(units),
        "sources": [[u.label, u.track, u.epoch, u.seq, u.coverage,
                     u.repair.seq if u.repair is not None else None] for u in units],
    }


def fingerprint(body):
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("ascii")
    return sha256(encoded).hexdigest()


def evidence():
    body = manifest(UNITS)
    body["grid"] = independent_grid()
    return {"bundle": body, "sha256": fingerprint(body)}


def rejection(name):
    u = {item.label: item for item in UNITS}
    if name == "status_means_display":
        require(CONTROL[1][0] >= inspect(u["A0"], H)[2], "control_not_media")
    elif name == "wrap_as_reset":
        raw_jump = u["V2"].seq % 65536 - u["V1"].seq % 65536
        require(raw_jump == u["V2"].seq - u["V1"].seq, "extended_sequence_required")
    elif name == "expired_as_transport_loss":
        require(u["V3"].tx is not None, "no_egress_witness")
    elif name == "masked_as_failure":
        require(state(u["V4"], H) == "ingress_unseen", "observation_coverage_required")
    elif name == "cumulative_zero_is_complete":
        _, _, _, diff, holes = original_counters(UNITS, 14)
        require(diff != 0 or not holes, "signed_cumulative_not_set_completeness")
    elif name == "repair_is_original_receive":
        r = u["V1"].repair
        observed = original_counters(UNITS, r.rx)
        require(u["V1"].seq not in observed[-1], "report_stream_identity_required")
    elif name == "duplicate_updates_display":
        raw, active, _, _ = inspect(u["V2"], H)
        require(len(raw) == int(bool(active)), "one_playout_per_identity")
    elif name == "old_epoch_accepted":
        require(state(u["V5"], H) == "timely", "active_epoch_required")
    elif name == "late_backfill":
        require(state(u["V6"], H) == "timely", "immutable_deadline_result")
    elif name == "suppress_not_in_denominator":
        require(len(UNITS) == sum(visible(row.produced, H) for row in UNITS),
                "fixed_plan_denominator_required")
    elif name == "future_is_loss":
        require(state(u["V7"], 32) != "pending", "due_time_required")
    elif name == "nack_arrival_equals_playout":
        require(u["V1"].repair.feedback_rx == inspect(u["V1"], H)[2],
                "dispatch_stages_distinct")
    elif name == "accept_without_source_ack":
        altered = replace(u["V1"], repair=replace(u["V1"].repair, feedback_rx=None))
        validate(altered)
    elif name == "same_totals_accept_changed_manifest":
        a = manifest(UNITS)
        b = manifest(tuple(replace(p, ingress=(23,)) if p.label == "V1" else p for p in UNITS))
        require(a["counts"] != b["counts"] or fingerprint(a) == fingerprint(b),
                "manifest_fingerprint_required")


CASES = {
    "status_means_display": (241, "control_not_media"),
    "wrap_as_reset": (242, "extended_sequence_required"),
    "expired_as_transport_loss": (243, "no_egress_witness"),
    "masked_as_failure": (244, "observation_coverage_required"),
    "cumulative_zero_is_complete": (245, "signed_cumulative_not_set_completeness"),
    "repair_is_original_receive": (246, "report_stream_identity_required"),
    "duplicate_updates_display": (247, "one_playout_per_identity"),
    "old_epoch_accepted": (248, "active_epoch_required"),
    "late_backfill": (249, "immutable_deadline_result"),
    "suppress_not_in_denominator": (250, "fixed_plan_denominator_required"),
    "future_is_loss": (251, "due_time_required"),
    "nack_arrival_equals_playout": (252, "dispatch_stages_distinct"),
    "accept_without_source_ack": (253, "positive_source_witness_required"),
    "same_totals_accept_changed_manifest": (254, "manifest_fingerprint_required"),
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
