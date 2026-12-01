"""Synthetic build-identity join. Does not inspect any equipment or files."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Identity:
    unitsn: str
    board: str
    firmware: str
    sensor_mount: str
    mechanical: str


FIELDS = ("board", "firmware", "sensor_mount", "mechanical")


def inspect(target_id, observed, registered):
    direct = [r for r in registered if r.unitsn == target_id]
    if len(direct) != 1:
        return "reference-unresolved", ()
    if observed.unitsn != target_id:
        return "wrong-subject", ()
    expected = direct[0]
    blockers = tuple(k for k in FIELDS if getattr(observed, k) != getattr(expected, k)
                     or not getattr(observed, k) or not getattr(expected, k))
    if blockers:
        return "paper-mismatch", blockers
    return "paper-match", ()


HOME = Identity("duck-1", "b1", "f1", "s-left", "m1")


class Tests(unittest.TestCase):
    def test_exact_match(self):
        self.assertEqual(inspect("duck-1", HOME, [HOME]), ("paper-match", ()))

    def test_one_changed_field_identified(self):
        for field in FIELDS:
            self.assertEqual(inspect("duck-1", replace(HOME, **{field: "different"}), [HOME]),
                             ("paper-mismatch", (field,)))

    def test_same_components_wrong_subject(self):
        self.assertEqual(inspect("duck-1", replace(HOME, unitsn="duck-2"), [HOME]),
                         ("wrong-subject", ()))

    def test_duplicate_or_missing_reference(self):
        for registered in ([], [HOME, HOME], [HOME, replace(HOME, board="b2")]):
            self.assertEqual(inspect("duck-1", HOME, registered), ("reference-unresolved", ()))

    def test_blank_does_not_prove_equality(self):
        row = replace(HOME, sensor_mount="")
        self.assertEqual(inspect("duck-1", row, [row]), ("paper-mismatch", ("sensor_mount",)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
