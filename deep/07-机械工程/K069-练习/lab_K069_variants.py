"""Paper BOM variant cross-check; no files, vendors, purchase, or printing."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Item:
    role: str
    variant: str
    route: str
    drawing: str | None = None
    mesh: str | None = None
    spec: str | None = None


def audit(items, variant):
    roles = [x.role for x in items]
    if set(roles) != {"cover", "pin", "seal"} or len(roles) != 3:
        raise ValueError("missing, duplicate or unknown paper role")
    issues = {}
    for x in items:
        if x.route not in ("print", "purchase", "pending"):
            raise ValueError("unknown paper route")
        if x.variant != variant:
            issues[x.role] = "foreign"
        elif x.route == "pending":
            issues[x.role] = "pending"
        elif x.route == "print" and not (x.drawing and x.mesh):
            issues[x.role] = "missing-paper-asset"
        elif x.route == "print" and not all(
            name.startswith(f"{variant}-{x.role}-") for name in (x.drawing, x.mesh)
        ):
            issues[x.role] = "paper-asset-mismatch"
        elif x.route == "purchase" and not x.spec:
            issues[x.role] = "missing-paper-spec"
    return issues


A = (Item("cover", "A", "print", "A-cover-d1", "A-cover-m1"),
     Item("pin", "A", "purchase", spec="toy-pin-s1"),
     Item("seal", "A", "pending"))
B = (Item("cover", "B", "print", "B-cover-d1"),
     Item("pin", "B", "purchase"),
     Item("seal", "B", "pending"))
C = (Item("cover", "C", "print", "C-cover-d1", "C-cover-m1"),
     Item("pin", "C", "purchase", spec="toy-pin-s3"),
     Item("seal", "C", "pending"))


class Tests(unittest.TestCase):
    def test_three_variants(self):
        self.assertEqual(audit(A, "A"), {"seal": "pending"})
        self.assertEqual(audit(B, "B"), {"cover": "missing-paper-asset", "pin": "missing-paper-spec",
                                         "seal": "pending"})
        self.assertEqual(audit(C, "C"), {"seal": "pending"})

    def test_foreign_cover_even_with_all_assets(self):
        self.assertEqual(audit((C[0], *A[1:]), "A"), {"cover": "foreign", "seal": "pending"})

    def test_pending_not_filled_from_unverified_spec(self):
        self.assertEqual(audit((*A[:2], replace(A[2], spec="unsourced")), "A")["seal"], "pending")

    def test_no_order_created(self):
        a = (*A[:2], replace(A[2], route="purchase", spec="toy-seal"))
        self.assertEqual(audit(a, "A"), {})

    def test_assets_not_crossed_even_when_item_label_is_current(self):
        self.assertEqual(audit((replace(A[0], mesh=C[0].mesh), *A[1:]), "A")["cover"],
                         "paper-asset-mismatch")

    def test_duplicate_and_unknown_rejected(self):
        for rows in ((*A, A[0]), A[:-1], (replace(A[0], route="unknown"), *A[1:])):
            with self.assertRaises(ValueError):
                audit(rows, "A")


if __name__ == "__main__":
    unittest.main(verbosity=2)
