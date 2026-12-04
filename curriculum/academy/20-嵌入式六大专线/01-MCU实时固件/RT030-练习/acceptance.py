from dataclasses import dataclass, replace
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Contract:
    version: str
    evidence_version: str
    cost: int
    block: int
    hp: tuple
    period: int
    end_budget: int
    downstream_reserve: int
    upper_evidence: bool = True
    exact_fixture: bool = True

    @property
    def deadline(self):
        return self.end_budget - self.downstream_reserve


def check(model):
    return (model.cost > 0 and model.block >= 0 and model.downstream_reserve >= 0
            and 0 < model.deadline <= model.period
            and all(c > 0 and p > 0 for c, p in model.hp))


def iterate(model):
    w = model.cost + model.block
    chain = [w]
    while w <= model.deadline:
        v = model.cost + model.block + sum(
            ((w + p - 1) // p) * c for c, p in model.hp)
        if v == w:
            return w, chain
        w = v
        chain.append(w)
    return None, chain


def trace(model):
    remaining = model.cost
    pending = [0] * len(model.hp)
    out = []
    for t in range(model.deadline):
        for i, (cost, period) in enumerate(model.hp):
            if t % period == 0:
                pending[i] += cost
        if t < model.block:
            out.append("B")
        elif any(pending):
            i = next(i for i, item in enumerate(pending) if item > 0)
            pending[i] -= 1
            out.append(str(i))
        else:
            out.append("X")
            remaining -= 1
            if remaining == 0:
                return t + 1, out
    return None, out


def assess(model):
    if not check(model):
        return dict(status="unsupported_contract")
    if model.version != model.evidence_version or not model.upper_evidence:
        return dict(status="evidence_missing")
    r, chain = iterate(model)
    if r is not None:
        status = "pass_in_model"
    else:
        status = "fail_in_fixture" if model.exact_fixture else "bound_insufficient"
    return dict(status=status, deadline=model.deadline, response=r, chain=chain)


def fixtures():
    current = Contract("a", "a", 3, 0, ((1, 4), (2, 5)), 12, 14, 2)
    return {
        "baseline": current,
        "reserve": replace(current, downstream_reserve=5),
        "block": replace(current, block=1),
        "upper_only": replace(current, block=1, exact_fixture=False),
        "cost_change": replace(current, block=1, cost=2),
        "sample_only": replace(current, upper_evidence=False),
        "stale": replace(current, version="b"),
        "out_of_scope": replace(current, end_budget=16),
    }


def report():
    return {name: assess(model) for name, model in fixtures().items()}


class Tests(unittest.TestCase):
    def test_fixture(self):
        r = report()
        self.assertEqual(r["baseline"], dict(status="pass_in_model", deadline=12,
                         response=10, chain=[3, 6, 9, 10]))
        self.assertEqual(r["block"]["chain"], [4, 7, 10, 11, 13])
        self.assertEqual(r["block"]["status"], "fail_in_fixture")
        self.assertEqual(trace(fixtures()["block"])[1].count("X"), 2)
        self.assertEqual(r["reserve"]["status"], "fail_in_fixture")
        self.assertEqual(r["upper_only"]["status"], "bound_insufficient")
        self.assertEqual(r["cost_change"]["response"], 10)
        self.assertEqual(r["sample_only"]["status"], "evidence_missing")
        self.assertEqual(r["stale"]["status"], "evidence_missing")
        self.assertEqual(r["out_of_scope"]["status"], "unsupported_contract")

    def test_grid(self):
        count = 0
        for c, b, d, h1, p1, h2, p2 in product(
                range(1, 4), range(3), range(1, 9), range(1, 3),
                range(2, 5), range(1, 3), range(3, 6)):
            m = Contract("m", "m", c, b, ((h1, p1), (h2, p2)), 8, d + 2, 2)
            self.assertEqual(iterate(m)[0], trace(m)[0])
            count += 1
        self.assertEqual(count, 2592)

    def test_intentional_rejections(self):
        m = fixtures()["baseline"]
        for bad in (replace(m, cost=0), replace(m, block=-1), replace(m, period=2),
                    replace(m, downstream_reserve=-1), replace(m, hp=((0, 4),))):
            self.assertEqual(assess(bad)["status"], "unsupported_contract")
        self.assertEqual(assess(replace(m, end_budget=12))["response"], 10)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
