from itertools import product

STAGES = ("INIT", "PREOP", "SAFEOP", "OP")
CONTRACT = {
    ("INIT", "PREOP"): ("mailbox",),
    ("PREOP", "SAFEOP"): ("map", "timing"),
    ("SAFEOP", "OP"): ("prime",),
}


def review(stage, goal, node, era, start, limit, cut, proof, observations):
    if (stage, goal) not in CONTRACT or not start <= limit:
        return "INVALID"
    need = CONTRACT[stage, goal]
    known = {}
    accepted = []
    refused = []
    for n, e, t, tag, value in proof:
        if (n, e) == (node, era) and start <= t <= min(cut, limit) and tag in need:
            known.setdefault(tag, set()).add(value)
    if any(len(v) > 1 for v in known.values()):
        return "CONFLICT"
    if any(v == {False} for v in known.values()):
        return "BLOCKED"
    for n, e, t, state, error in observations:
        if (n, e) == (node, era) and start <= t <= min(cut, limit):
            if state == stage and error:
                refused.append(t)
            if state == goal and not error:
                accepted.append(t)
    if refused and accepted:
        return "CONFLICT"
    if refused:
        return "REJECTED"
    if all(known.get(tag) == {True} for tag in need) and accepted:
        ready = max(min(t for n, e, t, k, v in proof
                        if (n, e) == (node, era)
                        and start <= t <= min(cut, limit) and k == tag and v)
                    for tag in need)
        if any(t >= ready for t in accepted):
            return "CONFIRMED"
    return "UNKNOWN_AT_LIMIT" if cut >= limit else "PENDING"


def p(k, v=True, t=3, n="A", e=7):
    return n, e, t, k, v


def o(s="OP", t=5, n="A", e=7, err=False):
    return n, e, t, s, err


def main():
    def q(ps=(), os=(), cut=8, stage="SAFEOP", goal="OP"):
        return review(stage, goal, "A", 7, 2, 8, cut, ps, os)

    checks = [
        (q([p("prime")], [o()]), "CONFIRMED"),
        (q([p("prime")], [o(t=8)]), "CONFIRMED"),
        (q([p("prime")], [o(t=9)]), "UNKNOWN_AT_LIMIT"),
        (q([], [o()]), "UNKNOWN_AT_LIMIT"),
        (q([p("prime")], [], 7), "PENDING"),
        (q([p("prime", False)], [o()]), "BLOCKED"),
        (q([p("prime"), p("prime", False)], [o()]), "CONFLICT"),
        (q([p("prime"), p("prime")], [o()]), "CONFIRMED"),
        (q([p("prime", t=6)], [o()]), "UNKNOWN_AT_LIMIT"),
        (q([p("prime", t=5)], [o()]), "CONFIRMED"),
        (q([p("prime", t=1)], [o()]), "UNKNOWN_AT_LIMIT"),
        (q([p("prime", n="B")], [o()]), "UNKNOWN_AT_LIMIT"),
        (q([p("prime", e=6)], [o()]), "UNKNOWN_AT_LIMIT"),
        (q([p("prime")], [o(e=6)]), "UNKNOWN_AT_LIMIT"),
        (q([p("prime")], [o(n="B")]), "UNKNOWN_AT_LIMIT"),
        (q([p("prime")], [o("SAFEOP", err=True)]), "REJECTED"),
        (q([p("prime")], [o("SAFEOP", err=True), o()]), "CONFLICT"),
        (q([p("prime")], [o("SAFEOP")]), "UNKNOWN_AT_LIMIT"),
        (q([p("prime")], [o(err=True)]), "UNKNOWN_AT_LIMIT"),
        (q([p("mailbox")], [o("PREOP")], stage="INIT", goal="PREOP"), "CONFIRMED"),
        (q([], [o("OP")], stage="INIT"), "INVALID"),
        (q([p("map"), p("timing")], [o("SAFEOP")], stage="PREOP", goal="SAFEOP"), "CONFIRMED"),
        (q([p("timing")], [o("SAFEOP")], stage="PREOP", goal="SAFEOP"), "UNKNOWN_AT_LIMIT"),
        (q([p("map", False), p("timing")], [o("SAFEOP")], stage="PREOP", goal="SAFEOP"), "BLOCKED"),
    ]
    for i, (got, expected) in enumerate(checks, 1):
        if got != expected:
            raise AssertionError((i, got, expected))

    grid = 0
    for pt, ot, cut, pe, oe, pn, on in product(range(10), range(10), range(11),
                                                (6, 7), (6, 7), ("A", "B"), ("A", "B")):
        seen = {"proof": set(range(2, 9)) & set(range(cut+1)),
                "observe": set(range(2, 9)) & set(range(cut+1))}
        legal = {(x,y) for x in seen["proof"] for y in seen["observe"] if x <= y}
        same = (pe, pn, oe, on) == (7, "A", 7, "A")
        expected = ("CONFIRMED" if same and (pt, ot) in legal else
                    "UNKNOWN_AT_LIMIT" if cut >= 8 else "PENDING")
        got = q([p("prime", t=pt, n=pn, e=pe)], [o(t=ot, n=on, e=oe)], cut)
        if got != expected:
            raise AssertionError((pt, ot, cut, pe, oe, pn, on, got, expected))
        grid += 1
    print("SYNTHETIC ONLY: paper transition audit; no hardware, clock, or interface")
    print(f"PASS: {len(checks)} fixed cases; {grid} independent finite-grid contrasts")


if __name__ == "__main__":
    main()
