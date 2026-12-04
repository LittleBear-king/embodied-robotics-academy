#!/usr/bin/env python3
"""Synthetic flow control with bounded waiting; no network or media I/O."""
import argparse
from dataclasses import dataclass
from itertools import product
import json
import sys
from typing import Optional

POLICIES = ("unbounded", "drop_new", "drop_old", "credit", "deadline_fifo")
SOURCE_CHOICES = tuple(range(12))
STALL = tuple(range(1, 7))
SERVICE = 2
DOWNSTREAM = 2
LIFETIME = 6


class Reject(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Reject(reason)


@dataclass
class Record:
    capture: int
    generated: bool = True
    admitted: Optional[int] = None
    drop: str = ""
    drop_at: Optional[int] = None
    start: Optional[int] = None
    egress: Optional[int] = None
    ingress: Optional[int] = None
    ready: Optional[int] = None

    @property
    def due(self):
        return self.capture + LIFETIME


def seen(t, horizon):
    return t is not None and t <= horizon


def remove_at(row, why, tick):
    require(row.start is None, "only_waiting_items_evictable")
    row.drop = why
    row.drop_at = tick


def use_credit(source):
    require(source == "controllable", "source_gate_contract_required")


def simulate(policy, offers=SOURCE_CHOICES, stall=STALL, cap=2, end=32, lost=()):
    if policy == "credit":
        use_credit("controllable")
    rows = {t: Record(t) for t in offers}
    wait = []
    peak = 0
    busy_until = 0
    cuts = []
    for t in range(end + 1):
        if policy == "deadline_fifo":
            expired = [key for key in wait if t + SERVICE + DOWNSTREAM > rows[key].due]
            for key in expired:
                remove_at(rows[key], "expired", t)
                wait.remove(key)
        if t in rows:
            in_row = rows[t]
            at_capacity = policy != "unbounded" and len(wait) >= cap
            if at_capacity and policy == "credit":
                in_row.generated = False
                in_row.drop, in_row.drop_at = "suppressed", t
            elif at_capacity and policy in ("drop_new", "deadline_fifo"):
                in_row.drop, in_row.drop_at = "rejected", t
            else:
                if at_capacity:
                    remove_at(rows[wait.pop(0)], "evicted", t)
                in_row.admitted = t
                wait.append(t)
        peak = max(peak, len(wait))
        dispatch = None
        if wait and t >= busy_until and t not in stall:
            dispatch = wait.pop(0)
            out_row = rows[dispatch]
            out_row.start = t
            busy_until = t + SERVICE
            out_row.egress = busy_until
            if dispatch not in lost:
                out_row.ingress = busy_until + 1
                out_row.ready = busy_until + DOWNSTREAM
        cuts.append((t, tuple(wait), dispatch))
    return rows, peak, cuts


def delivery(row, horizon, ingress_covered=True):
    if not seen(row.egress, horizon):
        return "no_egress_witness"
    if not ingress_covered:
        return "ingress_unobserved"
    if seen(row.ingress, horizon):
        return "ingress_seen"
    if horizon < row.egress + 1:
        return "pending_ingress_window"
    return "not_seen_with_coverage"


def playout(row, horizon):
    if horizon < row.due:
        return "pending"
    if not seen(row.ready, horizon):
        return "unready"
    return "timely" if row.ready <= row.due else "late"


def counts(rows, peak, h=32):
    due = [r for r in rows.values() if r.due <= h]
    return [
        len(due), sum(r.generated for r in due), sum(seen(r.admitted, h) for r in due),
        *(sum(r.drop == step and seen(r.drop_at, h) for r in due)
          for step in ("suppressed", "rejected", "evicted", "expired")),
        sum(seen(r.egress, h) for r in due), sum(seen(r.ingress, h) for r in due),
        *(sum(playout(r, h) == claim for r in due) for claim in ("timely", "late")),
        peak,
    ]


def byte_gate(held, offer, limit=8):
    if offer > limit:
        return "too_large", offer
    needed = sum(held) + offer
    return ("fits" if needed <= limit else "byte_budget"), needed


def check_grid():
    count = 0
    for offered, blocked in product(range(32), range(16)):
        keys = tuple(i for i in range(5) if offered & (1 << i))
        pauses = {i for i in range(1, 5) if blocked & (1 << (i - 1))}
        for cap, policy in product((1, 2, 3), POLICIES[1:]):
            ledger, peak, cuts = simulate(policy, keys, pauses, cap, end=9)
            high_from_projection = 0
            collecting = set()
            for t, waiting, dispatch in cuts:
                offered_so_far = {k for k in keys if k <= t}
                admitted = {k for k in offered_so_far if seen(ledger[k].admitted, t)}
                no_admission = {k for k in offered_so_far if seen(ledger[k].drop_at, t)
                                and ledger[k].drop in ("rejected", "suppressed")}
                invalidated = {k for k in admitted if seen(ledger[k].drop_at, t)}
                consumed = {k for k in admitted if seen(ledger[k].start, t)}
                expected_tail = admitted - invalidated - consumed
                require(offered_so_far == admitted | no_admission
                        and len(offered_so_far) == len(admitted) + len(no_admission)
                        and not (invalidated & consumed), "finite_identity_conservation")
                require(waiting == tuple(sorted(expected_tail)), "finite_waiting_projection")
                with_dispatch = expected_tail | ({dispatch} if dispatch is not None else set())
                high_from_projection = max(high_from_projection, len(with_dispatch))
                if dispatch is not None:
                    require(t not in pauses and dispatch == min(with_dispatch)
                            and all(t - previous >= SERVICE for previous in collecting),
                            "finite_service_order")
                    collecting.add(t)
                if policy == "deadline_fifo":
                    require(all(ledger[k].ready <= ledger[k].due for k in consumed),
                            "finite_deadline_bound")
                if policy == "credit":
                    require(all(not ledger[k].generated and ledger[k].drop == "suppressed"
                                for k in no_admission), "finite_source_gate")
            require(peak == high_from_projection and peak <= cap, "finite_capacity_bound")
            count += 1
    return count


def evidence():
    by = {p: simulate(p) for p in POLICIES}
    old = by["drop_old"][0]
    lost, _, _ = simulate("drop_old", lost=(6,))
    def ages(rows):
        return [r.ready - r.capture for r in rows.values() if r.ready is not None]

    return {
        "counts": {p: counts(rows, peak) for p, (rows, peak, _) in by.items()},
        "timely": {p: [k for k, r in rows.items() if playout(r, 32) == "timely"]
                   for p, (rows, _, _) in by.items()},
        "drop_old_path": [[k, r.start, r.egress, r.ingress, r.ready, r.ready - k]
                          for k, r in old.items() if r.ready is not None],
        "age": {p: ages(by[p][0]) for p in ("unbounded", "drop_old", "deadline_fifo")},
        "expired": [k for k, r in by["deadline_fifo"][0].items() if r.drop == "expired"],
        "pre_egress": [[k for k, r in by[p][0].items() if r.drop == why]
                       for p, why in (("drop_new", "rejected"), ("credit", "suppressed"),
                                      ("drop_old", "evicted"))],
        "late_history": [playout(by["drop_new"][0][1], at) for at in (7, 11)],
        "projection": [playout(old[6], 10), playout(old[6], 12), playout(old[8], 12)],
        "ingress_split": [delivery(old[6], 12), delivery(old[6], 12, False),
                          delivery(lost[6], 12)],
        "downstream": [playout(old[6], 12), playout(old[6], 12), playout(lost[6], 12)],
        "byte_gate": [byte_gate((3,), offer) for offer in (3, 8, 9)],
        "grid": check_grid(),
    }


def rejection(name):
    old, peak, old_cuts = simulate("drop_old")
    new, new_peak, new_cuts = simulate("drop_new")
    if name == "dequeue_implies_egress":
        row = old[6]
        require(not seen(row.start, 7) or seen(row.egress, 7), "finish_witness_required")
    elif name == "pending_as_loss":
        require(playout(old[8], 12) != "pending", "due_time_required")
    elif name == "denominator_is_accepted":
        require(len(new) == sum(r.admitted is not None for r in new.values()),
                "fixed_plan_denominator_required")
    elif name == "local_drop_as_network":
        require(delivery(new[3], 32) != "no_egress_witness", "no_egress_witness")
    elif name == "credit_is_drop":
        credited, _, _ = simulate("credit")
        require(credited[3].generated, "suppressed_not_produced")
    elif name == "late_relabels_history":
        r = new[1]
        require(r.ready is None or playout(r, 32) == "timely",
                "historical_deadline_immutable")
    elif name == "evict_inflight":
        remove_at(old[6], "evicted", 8)
    elif name == "same_empty_end_means_same_quality":
        require(old_cuts[-1][1] != new_cuts[-1][1]
                or counts(old, peak)[9] == counts(new, new_peak)[9],
                "history_not_final_depth")
    elif name == "same_capacity_same_freshness":
        age_old = {r.ready - r.capture for r in old.values() if r.ready is not None}
        age_new = {r.ready - r.capture for r in new.values() if r.ready is not None}
        require(peak != new_peak or age_old == age_new, "age_requires_capture_and_ready")
    elif name == "expired_sent_anyway":
        r = simulate("deadline_fifo")[0][1]
        require(r.drop != "expired" or r.egress is not None,
                "expiry_precedes_admission_and_dispatch")
    elif name == "masked_ingress_is_loss":
        require(delivery(old[6], 12, False) == "not_seen_with_coverage",
                "ingress_coverage_required")
    elif name == "count_bound_is_byte_bound":
        require(len((3,)) + 1 > 2 or byte_gate((3,), 8)[0] == "fits",
                "byte_budget_required")
    elif name == "autonomous_source_obeys_credit":
        use_credit("autonomous")
    elif name == "queue_exit_is_playout":
        require(not seen(old[6].egress, 9) or seen(old[6].ready, 9),
                "downstream_readiness_required")


CASES = {
    "dequeue_implies_egress": (241, "finish_witness_required"),
    "pending_as_loss": (242, "due_time_required"),
    "denominator_is_accepted": (243, "fixed_plan_denominator_required"),
    "local_drop_as_network": (244, "no_egress_witness"),
    "credit_is_drop": (245, "suppressed_not_produced"),
    "late_relabels_history": (246, "historical_deadline_immutable"),
    "evict_inflight": (247, "only_waiting_items_evictable"),
    "same_empty_end_means_same_quality": (248, "history_not_final_depth"),
    "same_capacity_same_freshness": (249, "age_requires_capture_and_ready"),
    "expired_sent_anyway": (250, "expiry_precedes_admission_and_dispatch"),
    "masked_ingress_is_loss": (251, "ingress_coverage_required"),
    "count_bound_is_byte_bound": (252, "byte_budget_required"),
    "autonomous_source_obeys_credit": (253, "source_gate_contract_required"),
    "queue_exit_is_playout": (254, "downstream_readiness_required"),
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
