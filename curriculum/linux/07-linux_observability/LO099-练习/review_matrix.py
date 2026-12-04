import argparse
import itertools
import json


def check(condition, label):
    if not condition:
        raise ValueError(label)


def verdict(in_scope, support, counter):
    if not in_scope:
        return "outside"
    if support and counter:
        return "conflict"
    if counter:
        return "refuted"
    if support:
        return "supported"
    return "unknown"


def review(demand, evidence):
    check(len({row[0] for row in demand}) == len(demand), "duplicate claim")
    check(set(evidence) <= {row[0] for row in demand}, "unregistered claim")
    rows = {}
    for key, scope, gate in demand:
        yes, no = evidence.get(key, (False, False))
        rows[key] = verdict(scope, yes, no)
    return rows, all(rows[key] == "supported" for key, _, gate in demand if gate)


def report():
    demand = (("replay", True, True), ("counts", True, True),
              ("unique_cause", True, False), ("cleanup_done", True, False),
              ("attachment_review", True, True), ("real_latency", False, False))
    evidence = {"replay": (True, False), "counts": (True, False),
                "unique_cause": (False, True), "cleanup_done": (False, True)}
    rows, gate = review(demand, evidence)
    expected = {"replay": "supported", "counts": "supported", "unique_cause": "refuted",
                "cleanup_done": "refuted", "attachment_review": "unknown",
                "real_latency": "outside"}
    check(rows == expected and gate is False, "base")
    check(review(demand, dict(evidence, attachment_review=(True, False)))[1] is True,
          "closure")
    check(review(demand, dict(evidence, attachment_review=(True, True)))[1] is False,
          "conflict blocks")
    count = 0
    for row in itertools.permutations(demand):
        check(review(row, evidence) == (expected, False), "permutation")
        count += 1
    names = ("unknown", "supported", "refuted", "conflict")
    checks = 0
    for scope, yes, no in itertools.product((False, True), repeat=3):
        expect = names[int(yes) + 2 * int(no)] if scope else "outside"
        check(verdict(scope, yes, no) == expect, "truth table")
        checks += 1
    for bad_demand, bad_evidence, error in (
        (demand + demand[:1], evidence, "duplicate claim"),
        (demand, dict(evidence, unregistered=(True, False)), "unregistered claim"),
    ):
        try:
            review(bad_demand, bad_evidence)
        except ValueError as exc:
            check(str(exc) == error, "wrong rejection")
        else:
            raise ValueError("missing rejection")
    return {"claims": rows, "release_gate": gate, "after_review": True,
            "conflict_releases": False, "permutations": count, "truth_cases": checks,
            "rejects": 2, "real_checks": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", required=True)
    parser.parse_args()
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
