"""Static teaching timeline only. No hardware, frame, interface, or clock access."""
from dataclasses import dataclass, replace
from itertools import product
from typing import Optional


@dataclass(frozen=True)
class Mark:
    stage: str
    interval: tuple
    key: tuple = ("sample-a", "epoch-1")
    reference: str = "teaching-common"


@dataclass(frozen=True)
class Cycle:
    phase: int = 0
    period: int = 50
    same_tick_allowed: bool = True


@dataclass(frozen=True)
class Evidence:
    mark: Mark
    producer: str = "application-ledger"
    independent: bool = True


POINTS = {
    "prep": ("origin", "submit"),
    "send_wait": ("submit", "tx_first"),
    "serialization": ("tx_first", "tx_end"),
    "leading_propagation": ("tx_first", "rx_first"),
    "trailing_propagation": ("tx_end", "rx_end"),
    "rx_width": ("rx_first", "rx_end"),
    "wire_complete": ("tx_first", "rx_end"),
    "receive_processing": ("rx_end", "ready"),
    "source_to_ready": ("origin", "ready"),
}


def closed(pair):
    if (len(pair) != 2 or any(type(x) is not int or x < 0 for x in pair) or pair[0] > pair[1]):
        raise ValueError("bad classroom time interval")
    return pair


def delta(before, after, key):
    if before is None or after is None:
        return "missing", None
    if before.key != key or after.key != key:
        return "unlinked", None
    if before.reference != "teaching-common" or after.reference != "teaching-common":
        return "clock_unproved", None
    a, b = closed(before.interval), closed(after.interval)
    result = b[0] - a[1], b[1] - a[0]
    if result[1] < 0:
        return "causal_conflict", result
    if result[0] < 0:
        return "causal_order_unproved", result
    return "bounded", result


def next_tick(t, policy):
    point = policy.phase
    if (type(point) is not int or point < 0 or type(policy.period) is not int
            or policy.period <= 0 or type(policy.same_tick_allowed) is not bool):
        raise ValueError("invalid synthetic cycle contract")
    need = max(0, t + int(not policy.same_tick_allowed) - point)
    return point + ((need + policy.period - 1) // policy.period) * policy.period


def schedule_range(ready, key, cycle):
    if (ready is None or ready.key != key or
            ready.reference != "teaching-common"):
        return None
    lo, hi = closed(ready.interval)
    return next_tick(lo, cycle), next_tick(hi, cycle)


def review(marks, key, cycle=Cycle(), independent_adoption=None):
    next_tick(0, cycle)  # validate even if the readiness marker is missing
    by_stage = {m.stage: m for m in marks}
    if len(by_stage) != len(marks):
        raise ValueError("ambiguous duplicate stage")
    result = {name: delta(by_stage.get(a), by_stage.get(b), key)
              for name, (a, b) in POINTS.items()}
    pa, pb = result["leading_propagation"], result["trailing_propagation"]
    if pa[0] != "bounded" or pb[0] != "bounded":
        propagation = "comparison_incomplete"
    elif max(pa[1][0], pb[1][0]) > min(pa[1][1], pb[1][1]):
        propagation = "constant_propagation_conflict"
    else:
        propagation = "compatible_intervals_only"
    opportunity = schedule_range(by_stage.get("ready"), key, cycle)
    adopted = "no_independent_application_report"
    if independent_adoption is not None:
        report = independent_adoption
        m = report.mark
        if (report.independent is not True or report.producer != "application-ledger"
                or m.stage != "adopted" or m.key != key or m.reference != "teaching-common"):
            adopted = "report_not_qualified"
        else:
            lo, hi = closed(m.interval)
            if (lo != hi or lo < cycle.phase or (lo-cycle.phase) % cycle.period
                    or (opportunity and not opportunity[0] <= lo <= opportunity[1])):
                adopted = "report_conflicts_with_model"
            else:
                adopted = "independent_report_only"
    source_to_opportunity = None
    if opportunity:
        planned = Mark("candidate", opportunity, key)
        source_to_opportunity = delta(by_stage.get("origin"), planned, key)
    return result, propagation, opportunity, source_to_opportunity, adopted


def fixture():
    return tuple(Mark(name, (t, t)) for name, t in
                 (("origin", 0), ("submit", 5), ("tx_first", 8), ("tx_end", 28),
                  ("rx_first", 14), ("rx_end", 34), ("ready", 49)))


def check():
    marks = fixture()
    key = marks[0].key
    baseline = review(marks, key)
    proof = Evidence(Mark("adopted", (50, 50)))
    possible = marks[:-1] + (replace(marks[-1], interval=(49, 51)),)
    exact_edge = marks[:-1] + (replace(marks[-1], interval=(50, 50)),)
    checks = [
        (baseline[0]["prep"], ("bounded", (5, 5))),
        (baseline[0]["send_wait"], ("bounded", (3, 3))),
        (baseline[0]["serialization"], ("bounded", (20, 20))),
        (baseline[0]["leading_propagation"], ("bounded", (6, 6))),
        (baseline[0]["trailing_propagation"], ("bounded", (6, 6))),
        (baseline[0]["rx_width"], ("bounded", (20, 20))),
        (baseline[0]["wire_complete"], ("bounded", (26, 26))),
        (baseline[0]["receive_processing"], ("bounded", (15, 15))),
        (baseline[0]["source_to_ready"], ("bounded", (49, 49))),
        (baseline[1:], ("compatible_intervals_only", (50, 50), ("bounded", (50, 50)),
                        "no_independent_application_report")),
        (marks[4].interval[0] < marks[3].interval[0], True),
        (review(marks, key, independent_adoption=proof)[-1], "independent_report_only"),
        (review(marks, key, independent_adoption=replace(proof, independent=False))[-1],
         "report_not_qualified"),
        (review(marks, key, independent_adoption=replace(proof, producer="link"))[-1],
         "report_not_qualified"),
        (review(marks, key, independent_adoption=Evidence(replace(proof.mark, key=("wrong", "epoch-1"))))[-1],
         "report_not_qualified"),
        (review(marks, key, independent_adoption=Evidence(replace(proof.mark, interval=(100, 100))))[-1],
         "report_conflicts_with_model"),
        (review(possible, key)[2:4], ((50, 100), ("bounded", (50, 100)))),
        (review(exact_edge, key)[2], (50, 50)),
        (review(exact_edge, key, Cycle(same_tick_allowed=False))[2], (100, 100)),
        (review(marks[:-1], key)[2], None),
        (review(marks[:-1] + (replace(marks[-1], reference="unknown"),), key)[0]["receive_processing"],
         ("clock_unproved", None)),
        (review(marks[:-1] + (replace(marks[-1], key=("sample-a", "old")),), key)[2], None),
        (review(marks[:5]+(replace(marks[5], interval=(36, 36)),)+marks[6:], key)[1],
         "constant_propagation_conflict"),
        (delta(Mark("x", (15, 15)), Mark("y", (12, 12)), key), ("causal_conflict", (-3, -3))),
        (delta(Mark("x", (10, 15)), Mark("y", (12, 18)), key), ("causal_order_unproved", (-3, 8))),
        (review(marks[:-1], key, independent_adoption=proof)[-1], "independent_report_only"),
    ]
    for n, (result, want) in enumerate(checks, 1):
        assert result == want, (n, result, want)
    bad = (lambda: closed((12, 11)), lambda: review(marks + (marks[0],), key),
           lambda: next_tick(5, Cycle(period=0)))
    for call in bad:
        try:
            call()
        except ValueError:
            pass
        else:
            raise AssertionError("bad synthetic input accepted")
    count = 0
    for period, phase, permit, t in product((4, 7, 9), (0, 1, 2), (False, True), range(20)):
        found = next(x for x in range(phase, 60, period) if x > t or (x == t and permit))
        assert found == next_tick(t, Cycle(phase, period, permit))
        count += 1
    print(f"PASS: {len(checks)+len(bad)} fixed checks and {count} cycle boundary comparisons")
    print("synthetic baseline:", baseline)
    print("straddling readiness:", review(possible, key)[2:4])


if __name__ == "__main__":
    check()
