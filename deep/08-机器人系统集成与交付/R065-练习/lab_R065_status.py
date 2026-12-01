"""Classroom status cards only. This program cannot authorize or enable anything."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Card:
    context: str
    value: bool | None
    tick: int


def display(cards, now, context):
    names = ("config", "health", "paper-review", "enable-mark", "supply-mark")
    if set(cards) != set(names):
        raise ValueError("explicit field set required")
    labels = {}
    for name in names:
        item = cards[name]
        if item.value is not None and type(item.value) is not bool:
            raise ValueError("explicit Boolean or missing witness")
        if item.context != context or not 0 <= now-item.tick <= 1 or item.value is None:
            labels[name] = "unknown"
        else:
            labels[name] = "observed-true" if item.value else "observed-false"
    return labels


class Tests(unittest.TestCase):
    card = Card("classroom", True, 10)
    cases = dict.fromkeys(("config", "health", "paper-review", "enable-mark", "supply-mark"), card)

    def test_cannot_infer_review(self):
        cards = self.cases | {"paper-review": replace(self.card, value=None)}
        result = display(cards, 10, "classroom")
        self.assertEqual(result["health"], "observed-true")
        self.assertEqual(result["paper-review"], "unknown")

    def test_enabled_mark_does_not_make_supply_true(self):
        cards = self.cases | {"supply-mark": replace(self.card, value=False)}
        result = display(cards, 10, "classroom")
        self.assertEqual(result["enable-mark"], "observed-true")
        self.assertEqual(result["supply-mark"], "observed-false")

    def test_old_future_wrong_context(self):
        cards = self.cases | {"config": replace(self.card, tick=8),
                              "health": replace(self.card, tick=11),
                              "paper-review": replace(self.card, context="other"),
                              "enable-mark": replace(self.card, tick=9)}
        result = display(cards, 10, "classroom")
        self.assertEqual(tuple(result.values()),
                         ("unknown", "unknown", "unknown", "observed-true", "observed-true"))

    def test_no_aggregate_authority_even_all_true(self):
        result = display(self.cases, 10, "classroom")
        self.assertEqual(set(result), set(self.cases))
        self.assertEqual(set(result.values()), {"observed-true"})

    def test_reject_missing_key_and_numeric_substitute(self):
        cards = self.cases.copy()
        del cards["paper-review"]
        with self.assertRaises(ValueError):
            display(cards, 10, "classroom")
        with self.assertRaises(ValueError):
            display(self.cases | {"config": replace(self.card, value=1)}, 10, "classroom")


if __name__ == "__main__":
    unittest.main(verbosity=2)
