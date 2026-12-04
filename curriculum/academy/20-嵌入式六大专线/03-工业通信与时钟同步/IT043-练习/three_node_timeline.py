"""Synthetic three-node time geometry. No frame/byte values, network, clocks, or I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
from typing import Optional


def exact(x):
    return type(x) in (int, Q)


def closed(x):
    if len(x) != 2 or any(not exact(n) or n < 0 for n in x) or x[0] > x[1]:
        raise ValueError("invalid classroom interval")
    return tuple(map(Q, x))


@dataclass(frozen=True)
class Scenario:
    units: int = 100
    prefix_units: int = 20
    start: Q = Q(0)
    inbound_flight: Q = Q(5)
    outbound_flight: Q = Q(11)
    input_per_unit: Q = Q(2)
    output_per_unit: Q = Q(1)
    method_cost: Q = Q(7)
    free: Optional[tuple] = (125, 125)
    integrity: Optional[bool] = True
    common_reference: Optional[bool] = True


def explain(s, method):
    if method not in ("store", "cut"):
        raise ValueError("unknown classroom method")
    if (type(s.units) is not int or type(s.prefix_units) is not int
            or not 0 < s.prefix_units <= s.units):
        raise ValueError("bad abstract count")
    quantities = (s.start, s.inbound_flight, s.outbound_flight,
                  s.input_per_unit, s.output_per_unit, s.method_cost)
    if (any(not exact(x) or x < 0 for x in quantities) or
            min(s.input_per_unit, s.output_per_unit) <= 0):
        raise ValueError("bad abstract timing")
    if s.common_reference is not True:
        return "clock_unproved", {}
    left_width = s.units*s.input_per_unit
    right_width = s.units*s.output_per_unit
    ingress_first = s.start + s.inbound_flight
    ingress_last = ingress_first + left_width
    prefix_seen = ingress_first + s.prefix_units*s.input_per_unit
    if method == "store":
        if s.integrity is not True:
            return ("store_check_failed" if s.integrity is False else "store_check_unproved"), {}
        logic = ingress_last + s.method_cost
        supply = ingress_last
    else:
        logic = prefix_seen + s.method_cost
        supply = ingress_first + max(0, left_width-right_width)
    eligible = max(logic, supply)
    result = {
        "source_output": (s.start, s.start+left_width),
        "ingress": (ingress_first, ingress_last),
        "prefix_seen": prefix_seen,
        "logic_ready": logic,
        "supply_ready": supply,
        "eligible": eligible,
    }
    if s.free is None:
        return "queue_scope_unproved", result
    a, b = closed(s.free)
    out = max(eligible, a), max(eligible, b)
    tail = tuple(t + right_width for t in out)
    result.update({
        "output_first": out, "output_last": tail,
        "queue_wait": tuple(t - eligible for t in out),
        "destination_first": tuple(t + s.outbound_flight for t in out),
        "destination_last": tuple(t + s.outbound_flight for t in tail),
        "output_first_minus_ingress_last": tuple(t - ingress_last for t in out),
        "ingress_check": ("given_pass" if s.integrity is True else
                          "given_failure_not_validity" if s.integrity is False else "unknown"),
        "application": "not_observed",
    })
    return "model_only", result


def check():
    s = Scenario()
    store, cut = explain(s, "store")[1], explain(s, "cut")[1]
    both_store = explain(replace(s, free=(230, 230)), "store")[1]
    both_cut = explain(replace(s, free=(230, 230)), "cut")[1]
    cases = [
        (store["source_output"], (0, 200)),
        (store["ingress"], (5, 205)),
        (store["prefix_seen"], 45),
        (store["logic_ready"], 212),
        (store["queue_wait"], (0, 0)),
        (store["destination_last"], (323, 323)),
        (cut["logic_ready"], 52),
        (cut["supply_ready"], 105),
        (cut["eligible"], 105),
        (cut["queue_wait"], (20, 20)),
        (cut["output_first_minus_ingress_last"], (-80, -80)),
        (cut["destination_first"], (136, 136)),
        (cut["destination_last"], (236, 236)),
        (both_store["destination_last"], (341, 341)),
        (both_cut["destination_last"], (341, 341)),
        (both_cut["queue_wait"], (125, 125)),
        (both_store["queue_wait"], (18, 18)),
        (explain(replace(s, free=(0, 0)), "cut")[1]["destination_last"], (216, 216)),
        (explain(replace(s, free=(110, 130)), "cut")[1]["destination_last"], (221, 241)),
        (explain(replace(s, output_per_unit=Q(2), free=(0, 0)), "cut")[1]["destination_last"],
         (263, 263)),
        (explain(replace(s, output_per_unit=Q(3), free=(0, 0)), "cut")[1]["eligible"], 52),
        (explain(replace(s, free=None), "cut")[0], "queue_scope_unproved"),
        ("destination_last" in explain(replace(s, free=None), "cut")[1], False),
        (explain(replace(s, common_reference=None), "cut")[0], "clock_unproved"),
        (explain(replace(s, integrity=False), "store")[0], "store_check_failed"),
        (explain(replace(s, integrity=None), "store")[0], "store_check_unproved"),
        (explain(replace(s, integrity=False), "cut")[1]["ingress_check"], "given_failure_not_validity"),
        (explain(replace(s, integrity=None), "cut")[1]["application"], "not_observed"),
    ]
    for i, (got, expected) in enumerate(cases, 1):
        assert got == expected, (i, got, expected)
    malformed = (
        lambda: explain(replace(s, prefix_units=101), "cut"),
        lambda: explain(replace(s, input_per_unit=Q(0)), "store"),
        lambda: explain(replace(s, outbound_flight=Q(-1)), "cut"),
        lambda: explain(replace(s, free=(130, 110)), "cut"),
        lambda: explain(s, "estimate_from_rate"),
    )
    for call in malformed:
        try:
            call()
        except ValueError:
            pass
        else:
            raise AssertionError("bad synthetic input accepted")
    comparisons = 0
    for size, prefix, a, b, proc in product((5, 9), (1, 3),
                                            (1, 2, 4), (1, 2, 4), (0, 2)):
        test = replace(s, units=size, prefix_units=prefix, input_per_unit=a,
                       output_per_unit=b, method_cost=proc, free=(0, 0))
        _, row = explain(test, "cut")
        i = row["ingress"][0]
        answer = next(t for t in range(int(i), int(row["ingress"][1])+proc+1)
                      if t >= i+prefix*a+proc
                      and all(t+x*b >= i+x*a for x in range(size+1)))
        assert row["eligible"] == answer, (test, row, answer)
        comparisons += 1
    print(f"PASS: {len(cases)+len(malformed)} fixed checks and {comparisons} supply-envelope comparisons")
    print("store:", store)
    print("cut:", cut)


if __name__ == "__main__":
    check()
