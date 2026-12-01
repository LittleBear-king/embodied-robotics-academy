"""Pure synthetic one-module change review and immutable baseline preview."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Design:
    module: str
    frame: str
    local_zero: int
    model: str


@dataclass(frozen=True)
class Card:
    module: str
    stage: str
    result: str


def proposal(original, changed, manifest, evidence, rollback):
    if original != rollback:
        return original, "rollback-baseline-mismatch"
    delta = {k for k in ("module", "frame", "local_zero", "model")
             if getattr(original, k) != getattr(changed, k)}
    if not delta or delta != set(manifest) or "module" not in delta:
        return original, "undeclared-change"
    for stage in ("frame", "zero", "model"):
        matches = [c for c in evidence if c.module == changed.module and c.stage == stage]
        if len(matches) != 1 or matches[0].result != "paper-ok":
            return original, f"hold-{stage}"
    return changed, "paper-preview"


OLD = Design("part-1", "frame-a", 3, "model-a")
NEW = Design("part-2", "frame-b", 4, "model-b")
MANIFEST = {"module", "frame", "local_zero", "model"}
CARDS = [Card("part-2", stage, "paper-ok") for stage in ("frame", "zero", "model")]


class Tests(unittest.TestCase):
    def test_all_supported_preview_and_original_retained(self):
        self.assertEqual(proposal(OLD, NEW, MANIFEST, CARDS, OLD), (NEW, "paper-preview"))
        self.assertEqual(OLD.local_zero, 3)

    def test_module_alone_does_not_prove_regression(self):
        updated = replace(OLD, module="part-2")
        self.assertEqual(proposal(OLD, updated, {"module"}, [], OLD), (OLD, "hold-frame"))

    def test_actual_changes_must_match_manifest(self):
        self.assertEqual(proposal(OLD, NEW, {"module"}, CARDS, OLD), (OLD, "undeclared-change"))

    def test_old_revision_or_conflict_cannot_fill_zero(self):
        for cards in ([CARDS[0], replace(CARDS[1], module="part-1"), CARDS[2]],
                      [*CARDS, replace(CARDS[1], result="paper-fail")]):
            self.assertEqual(proposal(OLD, NEW, MANIFEST, cards, OLD), (OLD, "hold-zero"))

    def test_rollback_must_match_whole_baseline(self):
        self.assertEqual(proposal(OLD, NEW, MANIFEST, CARDS, replace(OLD, local_zero=5)),
                         (OLD, "rollback-baseline-mismatch"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
