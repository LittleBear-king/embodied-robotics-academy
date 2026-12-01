"""Paper classification only. No hardware, torque or command interfaces."""
from dataclasses import dataclass, replace
from fractions import Fraction as F


@dataclass(frozen=True)
class Evidence:
    session: str = "paper-A"
    supply_ok: bool = True
    fault_seen: bool = False
    independent_clear: bool = False
    asset_matches: bool = True
    direction_verified: bool = True
    current_witness: bool = True
    witness_event: int = 0
    event: int = 0
    branches: tuple = (F(5, 16),)


class Review:
    def __init__(self, session):
        if not session:
            raise ValueError("paper session required")
        self.session = session
        self.pending = False
        self.last_event = -1

    def evaluate(self, row):
        if row.session != self.session:
            return "wrong_paper_session"
        if type(row.event) is not int or row.event <= self.last_event:
            return "paper_event_not_current"
        self.last_event = row.event
        if row.fault_seen or not row.supply_ok:
            self.pending = True
            return "paper_event_pending"
        if self.pending:
            if not row.independent_clear:
                return "paper_event_pending"
            self.pending = False
            return "paper_requalification_required"
        if not row.asset_matches or not row.direction_verified:
            return "paper_calibration_unqualified"
        if not row.current_witness or row.witness_event != row.event:
            return "paper_position_unverified"
        if (len(row.branches) != 1 or any(not isinstance(q, F) or not 0 <= q < 1 for q in row.branches)):
            return "paper_position_unverified"
        return "paper_position_review_satisfied"


if __name__ == "__main__":
    o = Review("paper-A")
    x = Evidence()
    seq = (replace(x, branches=(F(1,16),F(5,16))),
           x, replace(x, fault_seen=True, independent_clear=True), x,
           replace(x, independent_clear=True), replace(x, current_witness=False), x)
    print("PAPER ONLY. No torque permission.")
    for i, r in enumerate(seq):
        print(o.evaluate(replace(r, event=i, witness_event=i)))
