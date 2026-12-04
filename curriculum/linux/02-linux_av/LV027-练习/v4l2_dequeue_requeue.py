"""Finite synthetic dequeue/requeue evidence, never using a device or media."""
import argparse
import copy
import json

SCOPE = ("paper-node", 7, "capture", 3)
BUDGET = 2
CASES = ("round-trip", "budget-yield", "q-retry", "known-error", "ambiguous-dq", "ambiguous-q")
REJECT = {
    "wake-as-frame": (241, "unknown-ticket"),
    "again-as-frame": (242, "absent-frame"),
    "q-wrong-index": (243, "return-index"),
    "q-before-handle": (244, "return-before-handling"),
    "double-return": (245, "unknown-ticket"),
    "retry-redeliver": (246, "processed-twice"),
    "error-as-clean": (247, "error-disposition"),
    "abandon-error": (248, "debt-before-dq"),
    "io-guess": (249, "return-phase"),
    "unknown-retry": (250, "return-phase"),
    "budget-overrun": (251, "dq-budget"),
    "missing-ready": (252, "not-ready"),
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def ev(action, **data):
    return dict(action=action, scope=SCOPE, **data)


def dq(index, seq, fault=False):
    return ev("dq", reply="ok", packet={"index": index, "sequence": seq,
              "timestamp": 100+seq, "data_offset": 1, "bytesused": 5,
              "length": 8, "error_flag": fault})


def done(index):
    return ev("model-ready", index=index)


def handle(ticket, how="use"):
    return ev("handle", ticket=ticket, how=how)


def q(ticket, index, reply="accepted"):
    return ev("q", ticket=ticket, index=index, reply=reply)


def again():
    return ev("dq", reply="EAGAIN", packet=None)


def fixture(name):
    wake = ev("wake")
    if name == "round-trip":
        return [done(1), wake, dq(1, 0), handle(1), q(1, 1), again(),
                done(0), wake, dq(0, 1), handle(2, "drop"), q(2, 0), again()]
    if name == "budget-yield":
        return [done(0), done(1), wake, dq(0, 0), handle(1), q(1, 0),
                done(0), dq(1, 1), handle(2), q(2, 1), ev("yield"), ev("resume"),
                dq(0, 2), handle(3), q(3, 0), again()]
    rows = [done(0), wake]
    if name == "ambiguous-dq":
        return rows + [ev("dq", reply="EIO-no-index", packet=None)]
    if name == "known-error":
        return rows + [dq(0, 0, True), handle(1, "quarantine"), q(1, 0), again()]
    rows += [dq(0, 0), handle(1)]
    if name == "ambiguous-q":
        return rows + [q(1, 0, "unknown")]
    return rows + [q(1, 0, "not-accepted"), q(1, 0), again()]


def blank(step, why):
    return {"step": step, "scope": SCOPE, "kind": "not_observed", "reason": why,
            "index": None, "sequence": None, "timestamp": None, "time_kind": None,
            "ticket": None, "data_offset": None, "bytesused": None, "length": None}


def audit(name, events):
    owners = ["device", "device"]
    state = "WAIT"
    attempts = n_dq = n_q = q_attempts = n_again = ambiguity = 0
    debts = {}
    trace, frames, processing, q_log = [], [], [], []

    def snapshot():
        return {"state": state, "owners": list(owners), "attempts_in_round": attempts,
                "known_dq": n_dq, "confirmed_q": n_q, "q_attempts": q_attempts,
                "again": n_again, "ambiguous_events": ambiguity,
                "open_tickets": sorted(debts)}

    for step, row in enumerate(events):
        check(row["scope"] == SCOPE, "scope")
        before, op = snapshot(), row["action"]
        if op == "model-ready":
            index = row["index"]
            check(state in ("WAIT", "RUN") and 0 <= index < len(owners)
                  and owners[index] == "device", "ready-order")
            owners[index] = "ready"
        elif op in ("wake", "resume"):
            check((op == "wake" and state == "WAIT" and "ready" in owners)
                  or (op == "resume" and state == "YIELDED"), "wake-order")
            state, attempts = "RUN", 0
        elif op == "dq":
            check(state == "RUN", "dq-phase")
            check(not debts, "debt-before-dq")
            check(attempts < BUDGET, "dq-budget")
            attempts += 1
            reply, packet = row["reply"], row["packet"]
            if reply == "EAGAIN":
                check(packet is None, "absent-frame")
                check("ready" not in owners, "empty-contradiction")
                n_again += 1
                frames.append(blank(step, "EAGAIN"))
                state = "WAIT"
            elif reply == "EIO-no-index":
                check(packet is None, "absent-frame")
                frames.append(blank(step, "EIO-identity-unknown"))
                owners = ["unknown"] * len(owners)
                state, ambiguity = "RECONCILE", ambiguity+1
            else:
                check(reply == "ok" and packet is not None, "dq-result")
                i = packet["index"]
                check(0 <= i < len(owners) and owners[i] == "ready", "not-ready")
                start, end, cap = (packet[k] for k in ("data_offset", "bytesused", "length"))
                check(0 <= start < end <= cap == 8 and packet["sequence"] >= 0
                      and packet["timestamp"] >= 0, "frame-metadata")
                n_dq += 1
                debts[n_dq] = {"index": i, "handled": False, "error": packet["error_flag"]}
                owners[i] = "app"
                frames.append(dict(packet, step=step, scope=SCOPE, kind="observed",
                                   ticket=n_dq, time_kind="paper-step"))
        elif op == "handle":
            check(state == "RUN", "handling-phase")
            ticket, how = row["ticket"], row["how"]
            check(ticket in debts, "unknown-ticket")
            item = debts[ticket]
            check(not item["handled"], "processed-twice")
            check(how == "quarantine" if item["error"] else how in ("use","drop"),
                  "error-disposition")
            item["handled"] = True
            processing.append((ticket, how))
        elif op == "q":
            check(state == "RUN", "return-phase")
            ticket, i, reply = row["ticket"], row["index"], row["reply"]
            check(ticket in debts, "unknown-ticket")
            info = debts[ticket]
            check(i == info["index"] and owners[i] == "app", "return-index")
            check(info["handled"], "return-before-handling")
            check(reply in ("accepted","not-accepted","unknown"), "return-reply")
            q_attempts += 1
            q_log.append((ticket, i, reply))
            if reply == "accepted":
                owners[i] = "device"
                del debts[ticket]
                n_q += 1
            elif reply == "unknown":
                owners[i] = "unknown"
                state, ambiguity = "RECONCILE", ambiguity+1
        elif op == "yield":
            check(state == "RUN" and attempts == BUDGET and not debts, "yield-order")
            state = "YIELDED"
        else:
            raise ValueError("unknown-action")
        check(n_dq == n_q + len(debts), "known-conservation")
        trace.append(dict(step=step, action=op, before=before, after=snapshot()))
    check(state in ("WAIT","RECONCILE"), "incomplete-fixture")
    return {"case": name, "result": state, "scope": SCOPE, "owners": owners,
            "known_dq": n_dq, "confirmed_q": n_q, "q_attempts": q_attempts,
            "again": n_again, "unresolved_tickets": sorted(debts), "ambiguous_events": ambiguity,
            "handling": processing, "q_log": q_log, "frames": frames,
            "trace": trace, "raw_steps": events}


def altered(name):
    case = {"retry-redeliver":"q-retry", "error-as-clean":"known-error",
            "abandon-error":"known-error", "io-guess":"ambiguous-dq",
            "unknown-retry":"ambiguous-q", "budget-overrun":"budget-yield"}.get(name,"round-trip")
    e = copy.deepcopy(fixture(case))
    if name == "wake-as-frame":
        e.insert(2, handle(1))
    elif name == "again-as-frame":
        e[5]["packet"] = dq(1, 0)["packet"]
    elif name == "q-wrong-index":
        e[4]["index"] = 0
    elif name == "q-before-handle":
        e.insert(3, q(1, 1))
    elif name == "double-return":
        e.insert(5, q(1, 1))
    elif name == "retry-redeliver":
        e.insert(5, handle(1))
    elif name == "error-as-clean":
        e[3]["how"] = "use"
    elif name == "abandon-error":
        e.pop(4)
    elif name == "io-guess":
        e.append(q(1, 0))
    elif name == "unknown-retry":
        e.append(q(1, 0))
    elif name == "budget-overrun":
        del e[10:12]
    elif name == "missing-ready":
        e[5] = dq(0, 1)
    return case, e


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    options = ap.add_mutually_exclusive_group()
    options.add_argument("--evidence", action="store_true")
    options.add_argument("--reject", choices=REJECT)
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
        print(json.dumps({"schema":"offline-v4l2-return-v1", "budget":BUDGET, "runs":runs},
                         sort_keys=True, indent=2))
    else:
        for r in runs:
            print(f"PASS {r['case']} dq={r['known_dq']} q={r['confirmed_q']}"
                  f" q_attempts={r['q_attempts']} again={r['again']}"
                  f" owed={len(r['unresolved_tickets'])} state={r['result']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
