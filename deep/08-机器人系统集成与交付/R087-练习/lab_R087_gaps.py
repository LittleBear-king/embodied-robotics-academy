"""Offline comparison of five fictional Sim2Real provenance cards, never deployment."""
from dataclasses import dataclass, replace
import unittest


FIELDS = ("friction", "latency", "actuator_family", "scale", "controller")


@dataclass(frozen=True)
class Note:
    topic: str
    scope: str
    unit: str
    simulated_label: str | None
    physical_label: str | None
    physical_source: str


def inventory(expected, cards):
    results = {}
    for topic in FIELDS:
        found = [c for c in cards if c.topic == topic and c.scope == expected]
        if len(found) != 1:
            results[topic] = "reference-unresolved"
            continue
        c = found[0]
        if c.physical_source != "fictional-reference" or not c.physical_label or not c.simulated_label:
            results[topic] = "unobserved"
        elif c.unit != f"paper-{topic}":
            results[topic] = "non-comparable"
        elif c.simulated_label == c.physical_label:
            results[topic] = "paper-same"
        else:
            results[topic] = "paper-gap"
    return results


CARDS = [Note(t, "scope-a", f"paper-{t}", "a", "a", "fictional-reference") for t in FIELDS]


class Tests(unittest.TestCase):
    def test_independent_axes(self):
        for ix, topic in enumerate(FIELDS):
            rows = CARDS.copy()
            rows[ix] = replace(rows[ix], physical_label="b")
            got = inventory("scope-a", rows)
            self.assertEqual([key for key, value in got.items() if value == "paper-gap"], [topic])

    def test_no_physical_observation_even_with_matching_label(self):
        rows = [replace(x, physical_source="planned") for x in CARDS]
        self.assertEqual(set(inventory("scope-a", rows).values()), {"unobserved"})

    def test_mismatched_units_refuse_comparison(self):
        c = replace(CARDS[1], unit="paper-arrival-instead-of-age")
        self.assertEqual(inventory("scope-a", [CARDS[0], c, *CARDS[2:]])["latency"],
                         "non-comparable")

    def test_wrong_scope_and_duplicate_not_silently_selected(self):
        wrong = replace(CARDS[0], scope="old")
        self.assertEqual(inventory("scope-a", [wrong, *CARDS[1:]])["friction"],
                         "reference-unresolved")
        self.assertEqual(inventory("scope-a", [*CARDS, CARDS[0]])["friction"],
                         "reference-unresolved")

    def test_all_equal_is_not_real_claim(self):
        self.assertEqual(set(inventory("scope-a", CARDS).values()), {"paper-same"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
