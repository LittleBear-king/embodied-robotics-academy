"""Audit fixed synthetic stop-budget notes only, not deployment or action selection."""
from fractions import Fraction as F
import numpy as np

THERMAL = (F(3), F(3))
WITNESS = {
    "dual_even": (("dual", "dual"), (F(2), F(2))),
    "single_even": (("single", "dual"), (F(2), F(2))),
    "single_phased": (("single", "dual"), (F(3, 2), F(5, 2))),
    "single_wait": (("single", "dual"), (F(0), F(4))),
    "single_both": (("single", "single"), (F(3, 2), F(3, 2))),
    "contact_lost": (("lost", "dual"), (F(0), F(3))),
    "contact_unknown": (("unknown", "dual"), (F(0), F(3))),
}
EXPECTED = {
    "dual_even": (None, (), F(2), (F(2), F(0))),
    "single_even": (None, (0,), F(2), (F(2), F(0))),
    "single_phased": (None, (), F(5, 2), (F(5, 2), F(0))),
    "single_wait": (None, (1,), F(4), (F(4), F(0))),
    "single_both": (None, (), F(3, 2), (F(5, 2), F(1))),
    "contact_lost": ("lost", (), None, ()),
    "contact_unknown": ("unknown", (), None, ()),
}

def check(condition, label):
    if not condition:
        raise RuntimeError(label)

def exact(phases, ledger):
    amount = F(4)
    remains, violations = [], []
    for i, (phase, term, thermal) in enumerate(zip(phases, ledger, THERMAL, strict=True)):
        if phase not in ("single", "dual"):
            return phase, (), None, ()
        contact_cap = F(4) if phase == "dual" else F(3, 2)
        if term > min(thermal, contact_cap):
            violations.append(i)
        amount -= term
        remains.append(amount)
    return None, tuple(violations), max(ledger), tuple(remains)

def numeric(phases, ledger):
    row = np.asarray(phases)
    indexed = np.flatnonzero(~np.isin(row, ("single", "dual")))
    if len(indexed):
        return str(row[indexed[0]]), (), None, ()
    contact = np.where(row == "single", 1.5, 4.0)
    joint = np.minimum(contact, np.asarray(THERMAL, float))
    term = np.asarray(ledger, float)
    remaining = 4.0 - np.cumsum(term)
    return None, tuple(np.flatnonzero(term > joint)), float(np.max(term)), tuple(remaining)

def main():
    for name, input_record in WITNESS.items():
        result = exact(*input_record)
        check(result == numeric(*input_record) == EXPECTED[name], name)
        invalid, viol, peak, left = result
        verdict = (("blocked_" + invalid) if invalid else "envelope_exceeded" if viol else
                   "full_toy_dose" if left[-1] == 0 and min(left) >= 0 else "insufficient_toy_dose")
        print(f"{name}: {verdict} breach={viol} peak={peak} remaining={','.join(map(str,left)) or '-'}")
    check(sum(min(x, F(3, 2)) for x in THERMAL) < 4, "capacity upper bound")
    print("checks=same_thermal_event,phase_changes_envelope,peak_vs_dose,lost_vs_unknown")

if __name__ == "__main__":
    main()
