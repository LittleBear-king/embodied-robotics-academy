"""Paper costs and review dependencies only; not actual suppliers, ratings or purchases."""
from fractions import Fraction as F

G = {
    "mag_card": {"flux_evidence", "cost_ledger"},
    "metal_card": {"thermal_evidence", "cost_ledger"},
    "flux_evidence": {"loss_evidence"},
    "loss_evidence": {"thermal_evidence"},
    "thermal_evidence": {"system_evidence"},
    "cost_ledger": {"decision_note"},
    "system_evidence": {"decision_note"},
}


def downstream(start):
    visited = set()
    while start:
        node = start.pop()
        if node not in visited:
            visited.add(node)
            start.extend(G.get(node, ()))
    return visited


def cost(q, setup, nominal, usable_share):
    if None in (q, setup, nominal, usable_share):
        return None
    if q < 0 or setup < 0 or nominal < 0 or not 0 < usable_share <= 1:
        raise ValueError("invalid synthetic cost input")
    return setup + q * F(nominal, 1) / usable_share


def verify():
    chosen = (["mag_card"], ["metal_card"])
    independent = (
        {"mag_card", "flux_evidence", "cost_ledger", "loss_evidence", "thermal_evidence",
         "system_evidence", "decision_note"},
        {"metal_card", "cost_ledger", "thermal_evidence", "system_evidence", "decision_note"},
    )
    assert tuple(downstream(x.copy()) for x in chosen) == independent
    assert downstream(chosen[0] + chosen[1]) == independent[0] | independent[1]
    assert "flux_evidence" not in independent[1]
    # Base: 20 + 4q. Alternative: 26 + 3q. Exact paper crossover q=6.
    for q in (F(0), F(1), F(6), F(7), F(50)):
        base = cost(q, 20, 3, F(3, 4))
        alternate = cost(q, 26, 2, F(2, 3))
        assert alternate - base == 6 - q
        assert (alternate < base) == (q > 6)
    assert cost(F(7), 26, 2, None) is None
    # Same replacement fee; changed usability reverses the earlier calculation at q=7.
    assert cost(F(7), 26, 2, F(1, 2)) > cost(F(7), 20, 3, F(3, 4))
    print("PASS: separately derived review sets, crossover q=6, usability reversal, missing stays unknown")
    print("Fictional units and cards, no real supply, purchase, performance or test claim.")


if __name__ == "__main__":
    verify()
