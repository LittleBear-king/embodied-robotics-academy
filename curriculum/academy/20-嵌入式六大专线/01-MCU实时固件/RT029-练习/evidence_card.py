from itertools import product
import json
import sys
import unittest


def feasible(retries, cold, busy):
    return not (cold and busy) and (retries != 2 or busy)


def cost(state, units):
    retries, cold, busy = state
    base, step, miss, wait = units
    return base + retries * step + cold * miss + busy * wait


def bound(units):
    base, step, miss, wait = units
    if min(units) < 0:
        raise ValueError("nonnegative costs only")
    return base + max(step, step + miss, 2 * step + wait)


def card(units, sample, threshold, version, sample_version):
    legal = [state for state in product(range(3), range(2), range(2)) if feasible(*state)]
    values = {state: cost(state, units) for state in legal}
    safe_bound = bound(units)
    if version != sample_version or not all(k in values for k in sample):
        disposition = "out_of_scope"
        observed = None
    else:
        observed = max((values[s] for s in sample), default=None)
        disposition = "proven_in_model" if safe_bound <= threshold else (
            "observed_violation" if observed is not None and observed > threshold
            else "not_proven")
    return dict(available=len(legal), observed=observed, analytical=safe_bound,
                witness=[s for s in legal if values[s] == safe_bound],
                disposition=disposition)


def report():
    units = (4, 2, 3, 2)
    sample = ((0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 0, 1))
    return {
        "sample_only": card(units, sample, 9, "toy-v1", "toy-v1"),
        "boundary": card(units, sample, 10, "toy-v1", "toy-v1"),
        "witness": card(units, sample + ((2, 0, 1),), 9, "toy-v1", "toy-v1"),
        "other_version": card(units, sample, 9, "toy-v2", "toy-v1"),
        "relaxed_domain": max(cost(s, units) for s in product(range(3), range(2), range(2))),
    }


class Tests(unittest.TestCase):
    def test_report(self):
        r = report()
        self.assertEqual(r["sample_only"], dict(available=7, observed=8, analytical=10,
                         witness=[(2, 0, 1)], disposition="not_proven"))
        self.assertEqual(r["boundary"]["disposition"], "proven_in_model")
        self.assertEqual(r["witness"]["disposition"], "observed_violation")
        self.assertEqual(r["witness"]["observed"], 10)
        self.assertIsNone(r["other_version"]["observed"])
        self.assertEqual(r["relaxed_domain"], 13)

    def test_grid(self):
        count = 0
        for units in product(range(5), repeat=4):
            values = [cost(s, units) for s in product(range(3), range(2), range(2))
                      if feasible(*s)]
            self.assertEqual(bound(units), max(values))
            count += 1
        self.assertEqual(count, 625)

    def test_reject_and_empty(self):
        with self.assertRaises(ValueError):
            bound((4, -1, 3, 2))
        self.assertEqual(card((4, 2, 3, 2), [(2, 1, 0)], 20, "v", "v")["disposition"],
                         "out_of_scope")
        self.assertIsNone(card((4, 2, 3, 2), [], 10, "v", "v")["observed"])


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
