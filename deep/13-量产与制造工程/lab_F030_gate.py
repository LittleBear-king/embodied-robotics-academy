"""First-lot gate: deterministic synthetic paperwork only; no real action."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Baseline:
    part: str
    revision: str
    source_site: str


@dataclass(frozen=True)
class Packet:
    lot: str
    part: str
    revision: str
    source_site: str
    count: int
    trace_count: int | None
    evidence: frozenset[str]
    inspection: str
    exception: str = "none"


@dataclass(frozen=True)
class Risk:
    key: str
    domain: str
    impact: int
    urgent: bool
    evidence_gap: bool
    check: str


BASE = Baseline("leaf-gauge-demo", "r3", "site-A")
REQUIRED = frozenset({"revision", "process", "receiving", "origin"})
GOOD = Packet("lot-41", BASE.part, BASE.revision, BASE.source_site, 20, 20,
              REQUIRED, "paper-pass")
RISKS = (
    Risk("R01", "supply-continuity", 3, True, True, "confirm alternate-site evidence"),
    Risk("R02", "inspection", 2, True, False, "review repeatability witness"),
    Risk("R03", "traceability", 3, True, False, "reconcile split shipment"),
    Risk("R04", "delivery", 2, False, True, "compare confirmed dates"),
    Risk("R05", "change-control", 3, False, True, "request revision chain for exercise"),
)


def paper_gate(base, p):
    critical, pending = [], []
    if (p.part, p.revision, p.source_site) != (base.part, base.revision, base.source_site):
        critical.append("baseline-mismatch")
    if p.count <= 0:
        critical.append("invalid-count")
    if p.trace_count is None:
        pending.append("trace-count-not-known")
    elif p.trace_count != p.count:
        critical.append("count-not-reconciled")
    for key in sorted(REQUIRED - p.evidence):
        pending.append("missing-" + key)
    if p.inspection == "paper-fail":
        critical.append("known-nonconformance")
    elif p.inspection != "paper-pass":
        pending.append("inspection-not-established")
    if p.exception != "none":
        pending.append("exception-needs-separate-review")
    if critical:
        return "paper-conflict-isolate", tuple(critical + pending)
    if pending:
        return "paper-pending-isolate", tuple(pending)
    return "paper-candidate-only", ()


def rank_risks(items):
    if any(r.impact not in (1, 2, 3) for r in items):
        raise ValueError("impact definition outside teaching rubric")
    return sorted(items, key=lambda r: (-r.impact, -r.urgent, -r.evidence_gap, r.key))


class Lab(unittest.TestCase):
    def test_complete_packet_only_candidates(self):
        self.assertEqual(paper_gate(BASE,GOOD),("paper-candidate-only",()))
        self.assertFalse(any("release" in s for s in paper_gate(BASE,GOOD)[0].split("-")))

    def test_wrong_site_and_revision_not_rescued_by_full_packet(self):
        for p in (replace(GOOD,source_site="site-B"),replace(GOOD,revision="r4")):
            self.assertEqual(paper_gate(BASE,p),("paper-conflict-isolate",("baseline-mismatch",)))

    def test_missing_is_not_measured_failure(self):
        p=replace(GOOD,evidence=REQUIRED-{"origin"},trace_count=None,inspection="unknown")
        self.assertEqual(paper_gate(BASE,p),("paper-pending-isolate",
                        ("trace-count-not-known","missing-origin","inspection-not-established")))
        q=replace(p,inspection="paper-fail",trace_count=19)
        status, reasons=paper_gate(BASE,q)
        self.assertEqual(status,"paper-conflict-isolate")
        self.assertEqual(reasons,("count-not-reconciled","known-nonconformance","missing-origin"))

    def test_exception_is_not_an_override(self):
        p=replace(GOOD,exception="synthetic-needs-review")
        self.assertEqual(paper_gate(BASE,p),("paper-pending-isolate",
                        ("exception-needs-separate-review",)))
        self.assertEqual(paper_gate(BASE,replace(p,inspection="paper-fail"))[0],
                         "paper-conflict-isolate")

    def test_rank_reproducible_and_purpose_separate(self):
        self.assertEqual(tuple(x.key for x in rank_risks(tuple(reversed(RISKS)))),
                         ("R01","R03","R05","R02","R04"))
        r=tuple(replace(x,urgent=False) for x in RISKS)
        self.assertEqual(rank_risks(r)[0].key,"R01")
        self.assertEqual(paper_gate(BASE,GOOD),("paper-candidate-only",()))
        p=replace(GOOD,inspection="paper-fail")
        self.assertEqual(paper_gate(BASE,p)[0],"paper-conflict-isolate")
        with self.assertRaises(ValueError):
            rank_risks((replace(RISKS[0],impact=4),))

    def test_conflicts_accumulate_and_do_not_hide_pending(self):
        p=replace(GOOD,part="other",count=1,trace_count=0,evidence=frozenset())
        status,reasons=paper_gate(BASE,p)
        self.assertEqual(status,"paper-conflict-isolate")
        self.assertEqual(reasons,("baseline-mismatch","count-not-reconciled","missing-origin",
                                  "missing-process","missing-receiving","missing-revision"))


if __name__ == "__main__":
    for p in (GOOD,replace(GOOD,lot="lot-42",inspection="unknown"),
              replace(GOOD,lot="lot-43",revision="r4"),replace(GOOD,lot="lot-44",exception="draft")):
        print(p.lot,*paper_gate(BASE,p),flush=True)
    print("priority for synthetic follow-up only", [r.key for r in rank_risks(RISKS)],
          flush=True)
    unittest.main(verbosity=2)
