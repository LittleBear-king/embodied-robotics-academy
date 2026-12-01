"""Pure synthetic traceability check; no project release authority."""
from dataclasses import dataclass, replace
from fractions import Fraction
import sys
import unittest


@dataclass(frozen=True)
class Item:
    key: str
    priority: bool
    residual: str


@dataclass(frozen=True)
class Proof:
    item: str
    role: str
    fixture: str
    revision: str
    verdict: str


ITEMS = (
    Item("time", True, "Synthetic time only"),
    Item("common input", True, "No independent reference outside fixture"),
    Item("old confirmation", True, "No concurrency measurement"),
    Item("plot label", False, "Offline presentation only"),
)
EVIDENCE = (
    Proof("time", "positive", "deadline boundary", "r2", "verified"),
    Proof("time", "negative", "deadline miss", "r2", "verified"),
    Proof("common input", "positive", "known alarm", "r2", "verified"),
    Proof("common input", "negative", "shared stale", "r1", "verified"),
    Proof("old confirmation", "positive", "new confirmation", "r2", "verified"),
    Proof("old confirmation", "negative", "old confirmation ignored", "r2", "missing"),
    Proof("plot label", "positive", "text", "r2", "verified"),
    Proof("plot label", "negative", "wrong label", "r2", "verified"),
)


def review(items, proofs, revision):
    keys = [it.key for it in items]
    if len(set(keys)) != len(keys):
        raise ValueError("ambiguous item identity")
    if len({(p.item,p.role,p.fixture,p.revision) for p in proofs}) != len(proofs):
        raise ValueError("duplicate evidence identity")
    if any(p.item not in keys or p.role not in ("positive","negative")
           or p.verdict not in ("verified","missing","failed") for p in proofs):
        raise ValueError("bad evidence")
    output = {}
    for it in items:
        current = [p for p in proofs if p.item == it.key and p.revision == revision]
        roles = {p.role for p in current if p.verdict == "verified"}
        gaps = {"positive","negative"} - roles
        failed = tuple(p.fixture for p in current if p.verdict == "failed")
        # Two roles must use distinguishable recorded stimuli.
        fixtures = {p.fixture for p in current if p.verdict == "verified"}
        status = ("pending" if gaps or failed or len(fixtures)<2 or not it.residual.strip()
                  else "ready for paper review only")
        output[it.key] = (status, tuple(sorted(gaps)), failed, it.residual)
    blockers = tuple(it.key for it in items if it.priority and output[it.key][0] == "pending")
    n = len([p for p in proofs if p.verdict == "verified"])
    return output, blockers, Fraction(n,len(proofs)) if proofs else None


class Checks(unittest.TestCase):
    def test_oracle(self):
        o, blocks, naive = review(ITEMS,EVIDENCE,"r2")
        self.assertEqual(blocks, ("common input","old confirmation"))
        self.assertEqual(naive,Fraction(7,8))
        self.assertEqual(o["time"][0],"ready for paper review only")
        self.assertEqual(o["common input"][1],("negative",))
        self.assertIn("No independent",o["common input"][3])

    def test_more_irrelevant_green_cannot_cover(self):
        extras = tuple(Proof("plot label","positive",f"cosmetic-{i}","r2","verified")
                       for i in range(100))
        _, blocks, fraction = review(ITEMS,EVIDENCE+extras,"r2")
        self.assertGreater(fraction,Fraction(99,100))
        self.assertEqual(blocks,("common input","old confirmation"))

    def test_residual_and_snapshot(self):
        revised = tuple(replace(p,revision="r2",verdict="verified") for p in EVIDENCE)
        self.assertFalse(review(ITEMS,revised,"r2")[1])
        empty_residual = tuple(replace(i,residual="") if i.key=="time" else i for i in ITEMS)
        self.assertEqual(review(empty_residual,revised,"r2")[1],("time",))
        self.assertEqual(review(ITEMS,revised,"r3")[1],("time","common input","old confirmation"))

    def test_failed_and_same_input_not_hidden(self):
        p = (Proof("time","positive","same","r2","verified"),
             Proof("time","negative","same","r2","verified"))
        self.assertIn("time",review(ITEMS,p,"r2")[1])
        bad = Proof("time","negative","additional failure","r2","failed")
        self.assertIn("time",review(ITEMS,EVIDENCE+(bad,),"r2")[1])

    def test_wrong_identity_rejected(self):
        with self.assertRaises(ValueError):
            review(ITEMS,EVIDENCE+EVIDENCE[:1],"r2")
        with self.assertRaises(ValueError):
            review(ITEMS,(replace(EVIDENCE[0],item="typo"),),"r2")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv) == 1:
        entries, blocks, naive = review(ITEMS,EVIDENCE,"r2")
        print("synthetic naive evidence-row pass fraction", naive)
        for item, result in entries.items():
            print(item,result)
        print("priority review pending", blocks)
    else:
        sys.exit("use --test or no argument")
