from dataclasses import replace
from itertools import product
import unittest

from recovery import Context, Backup, Authority, evaluate

MATRIX = frozenset((("A", "old", "c1", "k1", "p1"),
                    ("A", "old", "c2", "k2", "p2")))
CURRENT = Context("paper-duck", "trial-x", 10, "A", "c2", "k2", "p1")
GOOD = Backup("paper-duck", "trial-x", 9, "c1", "k1", True)
ACTOR = Authority("paper-duck", "trial-x", "old")


class RecoveryTests(unittest.TestCase):
    def test_component_membership_does_not_prove_tuple(self):
        self.assertEqual(evaluate(MATRIX, CURRENT, "old", None, ACTOR, True),
                         ("blocked", "no_compatible_route"))
        self.assertEqual(evaluate(MATRIX, CURRENT, "old", GOOD, ACTOR, True),
                         ("ready_for_review", "snapshot_candidate"))
        self.assertEqual(evaluate(MATRIX, replace(CURRENT, peer="p2"), "old", None, ACTOR, True),
                         ("ready_for_review", "direct_candidate"))

    def test_wrong_backup_never_repairs_compatibility(self):
        for bad in (replace(GOOD, subject="other"), replace(GOOD, change="old-change"),
                    replace(GOOD, captured=10), replace(GOOD, inspected=False),
                    replace(GOOD, calibration="k2")):
            with self.subTest(bad=bad):
                self.assertEqual(evaluate(MATRIX, CURRENT, "old", bad, ACTOR, True),
                                 ("blocked", "no_compatible_route"))

    def test_role_and_artifact_independent(self):
        self.assertEqual(evaluate(MATRIX, CURRENT, "old", GOOD, None, True),
                         ("await_authority", "snapshot_candidate"))
        self.assertEqual(evaluate(MATRIX, CURRENT, "old", GOOD, replace(ACTOR, image="rev2"), True),
                         ("await_authority", "snapshot_candidate"))
        self.assertEqual(evaluate(MATRIX, CURRENT, "old", GOOD, ACTOR, False),
                         ("blocked", "artifact_unverified"))

    def test_invalid_shapes(self):
        for table, ctx, target, backup, auth, verified in [
            (MATRIX, replace(CURRENT, change_tick=True), "old", GOOD, ACTOR, True),
            (MATRIX, CURRENT, "old", replace(GOOD, inspected=1), ACTOR, True),
            (MATRIX, CURRENT, "old", GOOD, ACTOR, 1),
            (frozenset((("A", "old"),)), CURRENT, "old", GOOD, ACTOR, True),
        ]:
            with self.subTest(ctx=ctx, backup=backup, verified=verified), self.assertRaises(ValueError):
                evaluate(table, ctx, target, backup, auth, verified)

    def test_independent_grid(self):
        checks = 0
        for c, k, p, auth, accept, snap in product(range(1, 3), range(1, 3), range(1, 3),
                                                  (False, True), (False, True), range(3)):
            who = ACTOR if auth else None
            backup = (None, GOOD, replace(GOOD, subject="foreign"))[snap]
            ctx = replace(CURRENT, config=f"c{c}", calibration=f"k{k}", peer=f"p{p}")
            if not accept:
                expected = ("blocked", "artifact_unverified")
            else:
                route = ("direct_candidate" if c == k == p else
                         "snapshot_candidate" if p == 1 and snap == 1 else None)
                expected = (("blocked", "no_compatible_route") if route is None else
                            ("ready_for_review" if auth else "await_authority", route))
            self.assertEqual(evaluate(MATRIX, ctx, "old", backup, who, accept), expected)
            checks += 1
        self.assertEqual(checks, 96)


if __name__ == "__main__":
    unittest.main(verbosity=2)
