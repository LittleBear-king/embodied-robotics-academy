"""Toy conduction ledger and abstract gate evidence. No hardware outputs."""
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Slice:
    weight: F
    switches: tuple


RESISTANCE = {"UH": F(2, 100), "UL": F(3, 100), "VH": F(2, 100),
              "VL": F(3, 100), "WH": F(2, 100), "WL": F(3, 100)}
DEMO = (
    Slice(F(1, 2), (("UH", F(2)), ("VL", F(2)))),
    Slice(F(1, 4), (("VH", F(3)), ("WL", F(3)))),
    Slice(F(1, 4), (("WH", F(1)), ("UL", F(1)))),
)


def conduction_loss(rows, resistances):
    if set(resistances) != set(RESISTANCE) or any(
            not isinstance(r, F) or r <= 0 for r in resistances.values()):
        raise ValueError("positive paper resistances required")
    if not rows or any(not isinstance(s.weight, F) or s.weight <= 0 for s in rows):
        raise ValueError("positive duration fractions required")
    if sum(s.weight for s in rows) != 1:
        raise ValueError("whole synthetic window missing")
    loss = dict.fromkeys(resistances, F(0))
    for s in rows:
        names = [name for name, _ in s.switches]
        if (len(set(names)) != len(names) or not set(names) <= set(loss)
                or any(leg+"H" in names and leg+"L" in names for leg in "UVW")):
            raise ValueError("contradictory channel model")
        for name, current in s.switches:
            if not isinstance(current, F):
                raise ValueError("signed rational paper current required")
            loss[name] += s.weight * current**2 * resistances[name]
    return loss


def gate_claim(*, driver_supply_record, reset_held, independent_inhibit_seen, request_seen):
    """Returns evidence labels only, not a gate drive or firing pattern."""
    if not independent_inhibit_seen:
        return "default_off_unverified"
    if reset_held or not driver_supply_record:
        return "abstract_inhibit_evidence"
    if not request_seen:
        return "no_request_evidence"
    return "request_not_an_actuation_claim"


if __name__ == "__main__":
    losses = conduction_loss(DEMO, RESISTANCE)
    print("PAPER ONLY", losses, "total W", sum(losses.values()))
    for supply, reset, independent, request in (
        (False, True, True, True), (True, True, False, False),
        (True, False, True, False), (True, False, True, True),
    ):
        print(gate_claim(driver_supply_record=supply, reset_held=reset,
                         independent_inhibit_seen=independent, request_seen=request))
