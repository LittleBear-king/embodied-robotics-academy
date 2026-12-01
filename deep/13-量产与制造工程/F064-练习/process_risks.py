"""Six fictional PFMEA-like chains. Not a standard, score, or disposition."""
from dataclasses import dataclass, replace
import sys
import unittest

REVISION = "classroom-v1"


@dataclass(frozen=True)
class Witness:
    chain: str
    purpose: str
    revision: str
    acquisition: str
    result: str = "illustrated"


@dataclass(frozen=True)
class Risk:
    chain: str
    operation: str
    cause: str
    mode: str
    effect: str
    prevention: str
    detection: str
    prevention_witness: Witness | None
    detection_witness: Witness | None


def row(i, op, cause, mode, effect, prevention, detection):
    return Risk(i, op, cause, mode, effect, prevention, detection,
                Witness(i, "prevention", REVISION, "synth-pre-"+i),
                Witness(i, "detection", REVISION, "synth-test-"+i))


RISKS = (
    row("spacer", "join", "ambiguous presentation", "orientation reversed", "offset downstream",
        "orientation cue", "independent orientation comparison"),
    row("lot", "material issue", "bins confused", "wrong lot linked", "reference history invalid",
        "scoped identifiers", "independent lineage comparison"),
    row("config", "configuration record", "name reused", "wrong bundle identity", "function assumption invalid",
        "pinned tuple", "content identity check"),
    row("gauge", "virtual comparison", "reference status drift", "offset measurement", "misclassification",
        "reference state recorded", "known synthetic negative"),
    row("retest", "proof storage", "overwrite only latest", "first attempt lost", "yield biased",
        "immutable event history", "retest-history replay"),
    row("copy", "review", "same acquisition copied", "appearance of second witness", "false confidence",
        "separate acquisition plan", "provenance comparison"),
)


def review(r):
    missing, conflicting = [], []
    for field in ("operation", "cause", "mode", "effect", "prevention", "detection"):
        if not getattr(r, field):
            missing.append(field)
    for purpose, w in (("prevention", r.prevention_witness), ("detection", r.detection_witness)):
        if w is None or not w.acquisition or w.result == "pending":
            missing.append(purpose+"-witness")
        if w is not None and ((w.chain, w.purpose, w.revision) != (r.chain, purpose, REVISION)
                              or w.result not in {"illustrated", "pending"}):
            conflicting.append(purpose+"-witness")
    p, d = r.prevention_witness, r.detection_witness
    if p and d and p.acquisition and p.acquisition == d.acquisition:
        missing.append("separate-witness-acquisitions")
    state = ("training-conflicting" if conflicting else "training-incomplete" if missing
             else "training-chain-reviewable-not-closed")
    return state, tuple(conflicting), tuple(missing)


class Test(unittest.TestCase):
    def test_six_different_risk_chains_no_actual_closure(self):
        self.assertEqual({r.chain for r in RISKS}, {"spacer", "lot", "config", "gauge", "retest", "copy"})
        self.assertTrue(all(review(r) == ("training-chain-reviewable-not-closed", (), ()) for r in RISKS))

    def test_each_detection_witness_required(self):
        for risk in RISKS:
            self.assertEqual(review(replace(risk, detection_witness=None)),
                             ("training-incomplete", (), ("detection-witness",)))

    def test_wrong_source_revision_and_purpose_are_chain_conflicts(self):
        risk = RISKS[2]
        for values in ({"chain": "lot"}, {"revision": "prev"}, {"purpose": "prevention"}, {"result": "contradicted"}):
            bad = replace(risk, detection_witness=replace(risk.detection_witness, **values))
            self.assertEqual(review(bad), ("training-conflicting", ("detection-witness",), ()))

    def test_same_acquisition_not_independent_even_matching_claim(self):
        r = RISKS[-1]
        same = replace(r.detection_witness, acquisition=r.prevention_witness.acquisition)
        self.assertEqual(review(replace(r, detection_witness=same)),
                         ("training-incomplete", (), ("separate-witness-acquisitions",)))

    def test_cause_mode_effect_cannot_be_blank(self):
        r = replace(RISKS[0], mode="", prevention="")
        self.assertEqual(review(r), ("training-incomplete", (), ("mode", "prevention")))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for r in RISKS:
            print(r.chain, r.cause, "->", r.mode, "->", r.effect, review(r))
