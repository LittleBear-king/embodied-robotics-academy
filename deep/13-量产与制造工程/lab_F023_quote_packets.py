"""Paper quote-readiness checks for three entirely synthetic supplier packets."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Doc:
    kind: str
    revision: str
    fields: frozenset


RULES = {
    "pcb": {"outline", "stack", "fabrication", "finish", "test_scope"},
    "harness": {"connector_view", "pin_to_pin", "wire", "length_rule", "test_scope"},
    "case": {"units", "material", "datums", "critical_dims", "test_scope"},
}


def review(kind, rev, docs):
    exact = [d for d in docs if d.kind == kind and d.revision == rev]
    if len(exact) != 1:
        return "missing" if not exact else "duplicate", ()
    gap = tuple(sorted(RULES[kind] - exact[0].fields))
    return ("hold" if gap else "ready_for_quote_only"), gap


pcb = Doc("pcb","R2",frozenset(RULES["pcb"]))
harness = Doc("harness","R2",frozenset(RULES["harness"]-{"connector_view"}))
case_old = Doc("case","R1",frozenset(RULES["case"]))
docs = (pcb,harness,case_old)
assert review("pcb","R2",docs) == ("ready_for_quote_only", ())
assert review("harness","R2",docs) == ("hold", ("connector_view",))
assert review("case","R2",docs) == ("missing", ())
assert review("pcb","R2",docs+(pcb,)) == ("duplicate", ())
print("PASS 1 | scope, cable view ambiguity, old version, and duplicates")

def compare_quote(a,b):
    # These are normalized paper offers in the same currency, revision and delivery scope.
    key = ("revision","board_build","harness_test","housing_check","units")
    if any(a[k] != b[k] for k in key):
        return "incomparable"
    return "a" if a["cost"] < b["cost"] else "b" if a["cost"] > b["cost"] else "tie"


a = dict(revision="R2", board_build="bare", harness_test="each", housing_check="datums", units=10, cost=90)
b = a | {"cost":110,"board_build":"assembled"}
assert compare_quote(a,b) == "incomparable"
assert compare_quote(a,b | {"board_build":"bare"}) == "a"
print("PASS 2 | bare and assembled offers are not ranked by price")
