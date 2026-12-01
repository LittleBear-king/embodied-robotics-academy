"""Immutable toy schema migration; no files, runtime writes, or applications."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Old:
    interval_seconds: int


@dataclass(frozen=True)
class New:
    interval_milliseconds: int
    clock: str


def old_valid(row):
    return type(row) is Old and type(row.interval_seconds) is int and 1 <= row.interval_seconds <= 5


def new_valid(row):
    return (type(row) is New and type(row.interval_milliseconds) is int
            and 1000 <= row.interval_milliseconds <= 5000 and row.clock in {"synthetic", "alternate"})


def upgrade(row):
    if not old_valid(row):
        raise ValueError("source-invalid")
    return New(row.interval_seconds * 1000, "synthetic")


def downgrade(row):
    if not new_valid(row):
        raise ValueError("source-invalid")
    seconds, fraction = divmod(row.interval_milliseconds, 1000)
    if fraction or row.clock != "synthetic":
        raise ValueError("not-exactly-representable")
    return Old(seconds)


def reconcile(current, expected, candidate):
    """Only return an alternate paper value; does not change any running state."""
    if current != expected:
        return current, "stale-plan"
    try:
        draft = (upgrade if type(current) is Old else downgrade)(candidate)
    except ValueError as error:
        return current, str(error)
    if candidate != current:
        return current, "candidate-not-source"
    return draft, "paper-preview"


class Tests(unittest.TestCase):
    def test_exact_roundtrip(self):
        for i in range(1, 6):
            self.assertEqual(downgrade(upgrade(Old(i))), Old(i))

    def test_invalid_source_keeps_current(self):
        current = Old(2)
        self.assertEqual(reconcile(current, current, Old(0)), (current, "source-invalid"))

    def test_reject_fraction_or_alternate(self):
        for current in (New(2500, "synthetic"), New(2000, "alternate")):
            self.assertEqual(reconcile(current, current, current),
                             (current, "not-exactly-representable"))

    def test_stale_even_when_candidate_valid(self):
        self.assertEqual(reconcile(Old(3), Old(2), Old(2)), (Old(3), "stale-plan"))

    def test_valid_but_unrelated_candidate(self):
        self.assertEqual(reconcile(Old(3), Old(3), Old(2)), (Old(3), "candidate-not-source"))

    def test_success_only_preview(self):
        current = Old(3)
        self.assertEqual(reconcile(current, current, current), (New(3000, "synthetic"), "paper-preview"))
        self.assertEqual(current, Old(3))


if __name__ == "__main__":
    unittest.main(verbosity=2)
