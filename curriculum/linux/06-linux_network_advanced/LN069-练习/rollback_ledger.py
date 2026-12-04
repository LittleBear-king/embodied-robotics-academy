from itertools import product

GOOD = (3, 3, 1, 12)
LOPSIDED = (4, 2, 1, 12)

def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def passes(metrics):
    ingress, egress, loss, cost = metrics
    return (3 <= ingress <= 4 and 3 <= egress <= 4
            and 0 <= loss <= min(1, 8 - ingress - egress) and 0 <= cost <= 12)

def evaluate(trial, application, baseline):
    if trial is not None:
        when, gen, metrics = trial
        if gen == "trial" and 0 <= when < 5 and passes(metrics):
            return "KEEP"
    if application is None:
        return "APPLICATION"
    when, gen, target = application
    if not (5 <= when < 8 and gen == "recovery" and target == "reference"):
        return "APPLICATION"
    if baseline is None:
        return "BASELINE"
    received, g, m = baseline
    if when <= received < 10 and g == "recovery" and passes(m):
        return "RESTORED"
    return "BASELINE"

def oracle(trial, application, baseline):
    def accepted(m):
        i, e, loss, cost = m
        return ((i, e) in {(3, 3), (3, 4), (4, 3), (4, 4)}
                and loss in ({0} if i + e == 8 else {0, 1})
                and cost in set(range(13)))
    keep = {(t, "trial") for t in range(5)}
    if trial and trial[:2] in keep and accepted(trial[2]):
        return "KEEP"
    possible = {(t, "recovery", "reference"): set(range(t, 10)) for t in range(5, 8)}
    if application not in possible:
        return "APPLICATION"
    if baseline and baseline[1] == "recovery" and baseline[0] in possible[application] and accepted(baseline[2]):
        return "RESTORED"
    return "BASELINE"

def main():
    t = (4, "trial", GOOD)
    a = (7, "recovery", "reference")
    b = (9, "recovery", GOOD)
    checks = (
        evaluate(t, None, None) == "KEEP",
        evaluate((4, "trial", LOPSIDED), a, b) == "RESTORED",
        evaluate((5, "trial", GOOD), a, b) == "RESTORED",
        evaluate(None, None, b) == "APPLICATION",
        evaluate(None, (8, "recovery", "reference"), b) == "APPLICATION",
        evaluate(None, a, (10, "recovery", GOOD)) == "BASELINE",
        evaluate(None, a, (9, "reference", GOOD)) == "BASELINE",
        evaluate(None, a, (6, "recovery", GOOD)) == "BASELINE",
        evaluate(None, a, (7, "recovery", GOOD)) == "RESTORED",
        evaluate((4, "trial", (3, 3, 0, 13)), a, None) == "BASELINE",
        evaluate((4, "trial", (3, 3, 2, 11)), a, None) == "BASELINE",
        evaluate(None, (7, "recovery", "trial"), b) == "APPLICATION",
        not passes((4, 4, 1, 12)),
    )
    need(all(checks), "fixed contrasts")
    n = 0
    ms = (GOOD, LOPSIDED, (3, 3, 0, 13), (4, 4, 0, 7), (4, 4, 1, 8))
    trials = [None, *product((0, 4, 5), ("trial", "reference"), ms)]
    applications = [None, *product((4, 5, 7, 8), ("reference", "recovery"), ("reference", "trial"))]
    baselines = [None, *product((4, 5, 7, 8, 9, 10), ("reference", "recovery"), ms)]
    for inputs in product(trials, applications, baselines):
        need(evaluate(*inputs) == oracle(*inputs), inputs)
        n += 1
    print("same 6/8 usable and cost12: 3+3 KEEP, 4+2 rollback; effect at7 plus baseline at9 RESTORED")
    print(f"13 fixed checks; {n} independent maintenance comparisons; synthetic only")

if __name__ == "__main__":
    main()
