"""Pure in-memory teaching fixture: media positions and evidence ticks, no timing APIs."""
import argparse
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import product
import json
import sys


class Invalid(ValueError):
    """A named contract rejection, distinct from a test harness failure."""


def need(ok, reason):
    if not ok:
        raise Invalid(reason)


@dataclass(frozen=True)
class Span:
    id: str
    start: int
    stop: int
    deadline: int | None
    generation: int = 7


@dataclass(frozen=True)
class Receipt:
    id: str
    seen: int
    lo: int
    hi: int
    generation: int = 7


PLAN = (
    Span("R0", 0, 30, 42), Span("R1", 30, 50, 62),
    Span("R2", 50, 80, 92), Span("R3", 80, 100, 120),
    Span("R4", 100, 110, None), Span("R5", 110, 150, 155),
    Span("R6", 150, 160, 180),
)
RECEIPTS = (
    Receipt("R0", 35, 23, 25), Receipt("R1", 60, 17, 19),
    Receipt("R2", 86, -1, 1), Receipt("R3", 125, 7, 9),
    Receipt("R5", 152, -3, -1), Receipt("R6", 175, 12, 14),
)
WINDOWS = {
    "startup": (0, 50), "steady": (50, 150), "tail": (150, 160),
    "full": (0, 160), "slice": (10, 140), "mute": (100, 110),
}


def clip(lo, hi, a, b):
    return max(0, min(hi, b) - max(lo, a))


def validate(plan, receipts):
    indexed = {s.id: s for s in plan}
    need(len(indexed) == len(plan), "duplicate_plan")
    need(plan and plan[0].start == 0 and plan[-1].stop == 160
         and all(s.start < s.stop for s in plan)
         and all(a.stop == b.start for a, b in zip(plan, plan[1:])),
         "plan_partition_invalid")
    need(all(s.generation == 7 for s in plan), "generation_mismatch")
    out = {}
    for r in receipts:
        need(r.id in indexed, "unplanned_receipt")
        need(r.id not in out, "duplicate_receipt")
        s = indexed[r.id]
        need(r.generation == s.generation, "generation_mismatch")
        need(s.deadline is not None, "excluded_receipt")
        need(r.lo <= r.hi and r.seen >= 0, "receipt_range_invalid")
        out[r.id] = r
    return out


def limit(lo, hi, k=10):
    if -k <= lo <= hi <= k:
        return "pass"
    if lo > k or hi < -k:
        return "fail"
    return "mixed"


def abs_bounds(lo, hi):
    return (0 if lo <= 0 <= hi else min(abs(lo), abs(hi)), max(abs(lo), abs(hi)))


def sample(span, receipt, h):
    if span.deadline is None:
        status = "excluded"
    elif receipt is not None and receipt.seen <= h:
        status = "known"
    else:
        status = "pending" if h < span.deadline else "unknown"
    known = status == "known"
    return {
        "generation": span.generation, "status": status, "deadline": span.deadline,
        "seen": receipt.seen if known else None,
        "error": [receipt.lo, receipt.hi] if known else None,
        "in_frozen": (receipt.seen <= span.deadline) if known else
                     (False if status == "unknown" else None),
        "local": limit(receipt.lo, receipt.hi) if known else None,
    }


def report(name, h, plan=PLAN, receipts=RECEIPTS):
    a, b = WINDOWS[name]
    index = validate(plan, receipts)
    spans = []
    for s in plan:
        w = clip(s.start, s.stop, a, b)
        if w:
            spans.append({"id": s.id, "media": [s.start, s.stop], "weight": w,
                          **sample(s, index.get(s.id), h)})
    wsum = lambda field, value: sum(p["weight"] for p in spans if p[field] == value)
    known = wsum("status", "known")
    excluded = wsum("status", "excluded")
    unknown = wsum("status", "unknown")
    pending = wsum("status", "pending")
    signed = absolute = None
    if known:
        pts = [(p["weight"], p["error"]) for p in spans if p["status"] == "known"]
        sb = [sum(w * e[i] for w, e in pts) for i in range(2)]
        ab = [sum(w * abs_bounds(*e)[i] for w, e in pts) for i in range(2)]
        signed, absolute = ([str(Fraction(x, known)) for x in nums] for nums in (sb, ab))
    result = {
        "id": name, "media": [a, b], "horizon": h, "generation": 7, "spans": spans,
        "planned": b-a, "eligible": b-a-excluded, "excluded": excluded,
        "known": known, "unknown": unknown, "pending": pending,
        "late": sum(p["weight"] for p in spans if p["status"] == "known"
                    and p["in_frozen"] is False),
        "pass": wsum("local", "pass"), "fail": wsum("local", "fail"),
        "mixed": wsum("local", "mixed"), "signed": signed, "absolute": absolute,
    }
    need(b-a == known + excluded + unknown + pending, "coverage_internal")
    need(known == result["pass"] + result["fail"] + result["mixed"], "threshold_internal")
    result["local_gate"] = (
        "fail" if result["fail"] else "unresolved" if result["mixed"] + unknown + pending else
        "not-applicable" if not result["eligible"] else "pass"
    )
    return result


def union_length(intervals):
    total = 0
    right = None
    for a, b in sorted(intervals):
        need(a < b, "interval_invalid")
        total += b - (a if right is None else max(a, min(right, b)))
        right = b if right is None else max(b, right)
    return total


def oracle_grids():
    # Independent unit-cell enumeration instead of max/min interval intersections.
    endpoints = [(a,b) for a in range(9) for b in range(a+1,10)]
    memberships = 0
    for (a,b),(c,d) in product(endpoints, repeat=2):
        left, right = set(range(a,b)), set(range(c,d))
        need(clip(a,b,c,d) == len(left & right), "grid_clip")
        need(union_length([(a,b),(c,d)]) == len(left | right), "grid_union")
        memberships += 1
    thresholds = 0
    for lo in range(-6,6):
        for hi in range(lo,6):
            magnitudes = {abs(i) for i in range(lo,hi+1)}
            need(abs_bounds(lo,hi) == (min(magnitudes),max(magnitudes)), "grid_absolute")
            for k in (0,1,3,6):
                flags = {n <= k for n in magnitudes}
                expected = "mixed" if len(flags) == 2 else "pass" if True in flags else "fail"
                need(limit(lo,hi,k) == expected, "grid_threshold")
                thresholds += 1
    return memberships, thresholds


def evidence():
    idx = validate(PLAN, RECEIPTS)
    cases = ((119,3),(120,3),(124,3),(125,3),(174,6),(175,6))
    examples = {}
    for h,i in cases:
        s = PLAN[i]
        examples[f"h{h}{s.id}"] = sample(s,idx[s.id],h)
    examples["exactR3"] = sample(PLAN[3],replace(idx["R3"],seen=120),120)
    chunks = [(40,55),(40,55),(55,65)]
    u = union_length(chunks)
    m, t = oracle_grids()
    return {
        "snapshots": {str(h): [report(n,h) for n in WINDOWS] for h in (120,160,180)},
        "samples": examples, "membership_grid": m, "threshold_grid": t,
        "chunk_examples": {"raw_units": len(chunks), "raw_sum_ms": sum(b-a for a,b in chunks),
            "unique_union_ms": u, "overlap_visible_ms": union_length([(35,50),(45,65)]),
            "clipped_ms": union_length([(45,55),(55,65)])},
        # Hypothesis only: every uncovered point is within +/-20 ms.
        "fallback": {"valid_only_upper": "1", "zero_filled_upper": str(Fraction(30,90)),
            "planned_worst_upper": str(Fraction(30+60*20,90))},
    }


def equal_claim(good, claim):
    for k in ("id","media","horizon"):
        need(claim[k] == good[k], "window_contract_mismatch")
    gs, cs = good["spans"], claim["spans"]
    need([p["id"] for p in cs] == [p["id"] for p in gs], "span_ids_mismatch")
    need([p["weight"] for p in cs] == [p["weight"] for p in gs], "weight_ledger_mismatch")
    for k in ("eligible","excluded","known","unknown","pending"):
        need(claim[k] == good[k], "coverage_mismatch")
    need(claim["late"] == good["late"] and
         [p["in_frozen"] for p in cs] == [p["in_frozen"] for p in gs], "frozen_cutoff_mismatch")
    need(claim["local_gate"] == good["local_gate"], "local_gate_mismatch")


REJECTIONS = {
    "closed-right": (241, "span_ids_mismatch"),
    "whole-span": (242, "weight_ledger_mismatch"),
    "frame-count": (243, "weight_ledger_mismatch"),
    "zero-fill": (244, "coverage_mismatch"),
    "future-proof": (245, "coverage_mismatch"),
    "late-rewrite": (246, "frozen_cutoff_mismatch"),
    "wrong-generation": (247, "generation_mismatch"),
    "duplicate-receipt": (248, "duplicate_receipt"),
    "plan-gap": (249, "plan_partition_invalid"),
    "plan-overlap": (250, "plan_partition_invalid"),
    "sum-overlap": (251, "measure_union_mismatch"),
    "posthoc-window": (252, "window_contract_mismatch"),
    "admit-excluded": (253, "coverage_mismatch"),
    "mean-is-gate": (254, "local_gate_mismatch"),
}


def reject(name):
    if name == "wrong-generation":
        validate(PLAN, (replace(RECEIPTS[0],generation=8), *RECEIPTS[1:]))
    elif name == "duplicate-receipt":
        validate(PLAN, (*RECEIPTS,RECEIPTS[0]))
    elif name in ("plan-gap","plan-overlap"):
        shift = 1 if name == "plan-gap" else -1
        validate((PLAN[0],replace(PLAN[1],start=30+shift),*PLAN[2:]), RECEIPTS)
    elif name == "sum-overlap":
        ranges = [(35,50),(45,65)]
        need(sum(b-a for a,b in ranges) == union_length(ranges), "measure_union_mismatch")
    else:
        window, h = {
            "closed-right": ("startup",160), "whole-span": ("slice",160),
            "frame-count": ("slice",160), "zero-fill": ("steady",120),
            "future-proof": ("full",160), "late-rewrite": ("steady",160),
            "posthoc-window": ("full",180), "admit-excluded": ("steady",160),
            "mean-is-gate": ("full",180),
        }[name]
        good, c = report(window,h), report(window,h)
        if name == "closed-right":
            c["spans"].append({"id":"R2","weight":0})
        elif name == "whole-span":
            c["spans"][0]["weight"] = 30
            c["spans"][-1]["weight"] = 40
        elif name == "frame-count":
            for p in c["spans"]:
                p["weight"] = 1
        elif name == "zero-fill":
            c.update(known=90,unknown=0,pending=0)
        elif name == "future-proof":
            c.update(known=150,pending=0)
        elif name == "late-rewrite":
            c["late"] = 0
            next(p for p in c["spans"] if p["id"] == "R3")["in_frozen"] = True
        elif name == "posthoc-window":
            c["media"] = [50,150]
        elif name == "admit-excluded":
            c.update(eligible=100,excluded=0,known=100)
        elif name == "mean-is-gate":
            lo, hi = map(Fraction,c["signed"])
            c["local_gate"] = limit(lo,hi)
        equal_claim(good,c)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=REJECTIONS)
    args = p.parse_args()
    try:
        if args.evidence:
            print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
            return 0
        reject(args.reject)
    except Invalid as exc:
        if args.reject:
            code, why = REJECTIONS[args.reject]
            if str(exc) == why:
                print(f"{args.reject}: {exc}",file=sys.stderr)
                return code
        print(f"UNVERIFIED: {exc}",file=sys.stderr)
        return 70
    print("UNVERIFIED: bad claim was not rejected",file=sys.stderr)
    return 70


if __name__ == "__main__":
    sys.exit(main())
