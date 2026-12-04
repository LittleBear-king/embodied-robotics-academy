"""Exact arithmetic on fixed, synthetic frame metadata only (no device or media)."""
import argparse
import copy
import json
from fractions import Fraction

SCOPE = ("paper-node", 7, 1, 4, "capture", "paper-format", 12, 6)
HZ = 30000
JITTER_LIMIT = 20
CASES = ("fractional", "jitter", "gap", "clock-mixed", "stepwise", "continuous", "no-set")
REJECT = {
    "fps-reciprocal": (241, "actual-not-enumerated"),
    "off-grid-actual": (242, "actual-not-enumerated"),
    "closed-early": (243, "enum-end"),
    "range-as-list": (244, "enum-form"),
    "bad-rational": (245, "rational"),
    "layout-scope": (246, "scope"),
    "missing-cap": (247, "set-order"),
    "contract-readback": (248, "readback"),
    "wrong-clock": (249, "finish-class"),
    "hidden-gap": (250, "finish-class"),
    "mean-only": (251, "finish-class"),
    "nonmonotonic-time": (252, "time-order"),
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def ratio(x):
    n, d = x
    check(type(n) is int and type(d) is int and n > 0 and d > 0, "rational")
    return Fraction(n, d)


def ev(action, after, **kwargs):
    return dict(action=action, after=after, scope=SCOPE, **kwargs)


def fixture(case):
    mode = case if case in ("stepwise", "continuous") else "discrete"
    if mode == "discrete":
        catalog = [(0, (1, 25)), (1, (1001, 30000)), (2, (1, 30))]
        terminal = (3, "EINVAL")
        request, effective = (1, 30), (1001, 30000)
    elif mode == "stepwise":
        catalog, terminal = [(0, ((1, 60), (1, 30), (1, 120)))], None
        request, effective = (7, 240), (1, 40)
    else:
        catalog, terminal = [(0, ((1, 60), (1, 24), (1, 1)))], None
        request = effective = (7, 240)
    support = case != "no-set"
    rows = [ev("enum", "CATALOG", mode=mode, catalog=catalog, terminal=terminal),
            ev("get-capability", "CAN_SET" if support else "OBSERVE_ONLY", can_set=support)]
    if not support:
        return rows
    rows += [ev("set", "SET_REPLIED", request=request, actual=effective),
             ev("readback", "CONFIGURED", actual=(2002, 60000) if mode == "discrete" else effective)]
    if mode != "discrete":
        return rows
    plans = {
        "fractional": ((0, 1, 2, 3), (9000, 10001, 11002, 12003), "STABLE"),
        "jitter": ((0, 1, 2, 3), (9000, 9951, 11002, 12003), "JITTER"),
        "gap": ((0, 1, 3, 4), (9000, 10001, 12003, 13004), "GAPS"),
        "clock-mixed": ((0, 1, 2, 3), (9000, 10001, 11002, 12003), "CLOCK_UNKNOWN"),
    }
    seq, times, end_state = plans[case]
    rows.append(ev("start", "OBSERVING"))
    for i, (identity, tick, delivered) in enumerate(zip(seq, times, (30000, 31050, 32050, 33003))):
        clock = "foreign-stamp" if case == "clock-mixed" and i == 3 else "paper-source"
        rows.append(ev("frame", "OBSERVING", sample={"sequence": identity, "source_tick": tick,
                       "source_clock": clock, "stamp_kind": "paper-sample",
                       "delivery_tick": delivered, "delivery_clock": "paper-delivery"}))
    rows.append(ev("finish", end_state))
    return rows


def membership(rule):
    mode, rows, terminal = (rule[k] for k in ("mode", "catalog", "terminal"))
    if mode == "discrete":
        check(0 < len(rows) <= 8 and [i for i, _ in rows] == list(range(len(rows))), "enum-form")
        check(terminal == (len(rows), "EINVAL"), "enum-end")
        values = tuple(ratio(v) for _, v in rows)
        return lambda x: x in values
    check(mode in ("stepwise", "continuous") and len(rows) == 1 and rows[0][0] == 0
          and terminal is None, "enum-form")
    lower, upper, step = (ratio(v) for v in rows[0][1])
    check(lower <= upper, "enum-range")
    if mode == "continuous":
        check(step == 1, "continuous-marker")
        return lambda x: lower <= x <= upper
    return lambda x: lower <= x <= upper and ((x-lower)/step).denominator == 1


def absent(step):
    return {"kind": "not_observed", "step": step, "scope": SCOPE, "sequence": None,
            "source_tick": None, "source_clock": None, "stamp_kind": None,
            "delivery_tick": None, "delivery_clock": None}


def pair(a, b):
    step = b["sequence"] - a["sequence"]
    check(step > 0, "sequence-order")
    check(a["delivery_clock"] == b["delivery_clock"] == "paper-delivery"
          and b["delivery_tick"] > a["delivery_tick"], "delivery-order")
    delivered = b["delivery_tick"]-a["delivery_tick"]
    value = None
    if a["source_clock"] == b["source_clock"] == "paper-source" and             a["stamp_kind"] == b["stamp_kind"] == "paper-sample":
        value = b["source_tick"] - a["source_tick"]
        check(value > 0, "time-order")
    kind = "unknown" if value is None else ("adjacent" if step == 1 else "gap")
    return {"left": a["sequence"], "right": b["sequence"], "kind": kind,
            "source_delta": value, "delivery_delta": delivered, "sequence_step": step}


def audit(case, records):
    state = "FORMAT_BOUND"
    admissible = requested = effective = expected = None
    enum_mode = None
    frames, pairs, trace = [], [], []
    previous = None
    for step, row in enumerate(records):
        check(row["scope"] == SCOPE, "scope")
        before, action = state, row["action"]
        if action == "enum":
            check(state == "FORMAT_BOUND", "enum-order")
            admissible = membership(row)
            enum_mode = row["mode"]
            state = "CATALOG"
            frames.append(absent(step))
        elif action == "get-capability":
            check(state == "CATALOG", "capability-order")
            state = "CAN_SET" if row["can_set"] else "OBSERVE_ONLY"
        elif action == "set":
            check(state == "CAN_SET", "set-order")
            requested, effective = row["request"], ratio(row["actual"])
            ratio(requested)
            check(admissible(effective), "actual-not-enumerated")
            expected = effective * HZ
            state = "SET_REPLIED"
        elif action == "readback":
            check(state == "SET_REPLIED" and ratio(row["actual"]) == effective, "readback")
            state = "CONFIGURED"
        elif action == "start":
            check(state == "CONFIGURED", "start-order")
            state = "OBSERVING"
        elif action == "frame":
            check(state == "OBSERVING", "frame-order")
            s = row["sample"]
            check(all(type(s[k]) is int and s[k] >= 0 for k in
                      ("sequence", "source_tick", "delivery_tick")), "frame-metadata")
            if previous is not None:
                pairs.append(pair(previous, s))
            frames.append(dict(s, kind="observed", step=step, scope=SCOPE))
            previous = s
        elif action == "finish":
            check(state == "OBSERVING" and pairs, "finish-order")
            usable = [p["source_delta"] for p in pairs if p["kind"] == "adjacent"]
            if any(p["kind"] == "unknown" for p in pairs):
                state = "CLOCK_UNKNOWN"
            elif any(p["kind"] == "gap" for p in pairs):
                state = "GAPS"
            elif max(abs(t-expected) for t in usable) > JITTER_LIMIT:
                state = "JITTER"
            else:
                state = "STABLE"
            check(state == row["after"], "finish-class")
        else:
            raise ValueError("unknown-action")
        check(state == row["after"], "state-claim")
        trace.append(dict(step=step, action=action, before=before, after=state, scope=SCOPE))
    usable = [p["source_delta"] for p in pairs if p["kind"] == "adjacent"]
    maximum = max(abs(t-expected) for t in usable) if usable else None
    mean = Fraction(sum(usable), len(usable)) if usable else None
    return {"case": case, "result": state, "enum_mode": enum_mode, "request": requested,
            "effective": str(effective) if effective is not None else None,
            "expected_ticks": str(expected) if expected is not None else None,
            "mean_adjacent_ticks": str(mean) if mean is not None else None,
            "max_error_ticks": str(maximum) if maximum is not None else None,
            "frames": frames, "pairs": pairs, "trace": trace, "raw_steps": records}


def altered(name):
    case = {"off-grid-actual": "stepwise", "range-as-list": "continuous", "missing-cap": "no-set",
            "wrong-clock": "clock-mixed", "hidden-gap": "gap", "mean-only": "jitter"}.get(name, "fractional")
    rows = copy.deepcopy(fixture(case))
    if name == "fps-reciprocal":
        rows[2]["actual"] = (30000, 1001)
    elif name == "off-grid-actual":
        rows[2]["actual"] = (7, 240)
    elif name == "closed-early":
        rows[0]["terminal"] = (3, "paper-EIO")
    elif name == "range-as-list":
        rows[0]["catalog"].append((1, rows[0]["catalog"][0][1]))
    elif name == "bad-rational":
        rows[2]["actual"] = (1001, 0)
    elif name == "layout-scope":
        rows[2]["scope"] = SCOPE[:-2]+(10, 6)
    elif name == "missing-cap":
        rows.append(fixture("fractional")[2])
    elif name == "contract-readback":
        rows[3]["actual"] = (1, 30)
    elif name in ("wrong-clock", "hidden-gap", "mean-only"):
        rows[-1]["after"] = "STABLE"
    elif name == "nonmonotonic-time":
        rows[6]["sample"]["source_tick"] = 8900
    return case, rows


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
        print(json.dumps({"schema": "offline-v4l2-interval-v1", "runs": runs,
                         "source_ticks_per_second": HZ, "jitter_limit_ticks": JITTER_LIMIT},
                         sort_keys=True, indent=2))
    else:
        for r in runs:
            frames = sum(f["kind"] == "observed" for f in r["frames"])
            comparable = sum(p["kind"] == "adjacent" for p in r["pairs"])
            print(f"PASS {r['case']} effective={r['effective'] or '-'} frames={frames}"
                  f" comparable={comparable} max_error={r['max_error_ticks'] or '-'} state={r['result']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
