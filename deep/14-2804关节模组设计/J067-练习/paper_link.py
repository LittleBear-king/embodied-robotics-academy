"""Pure local fictional setting ledger. No bus, socket or device APIs."""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class PaperRequest:
    session: str
    request_id: str
    revision: int
    created_tick: int
    expires_tick: int
    value: int


class Ledger:
    def __init__(self, session):
        self.session = session
        self.latest = 0
        self.commits = 0
        self.accepted = {}

    def receive(self, now, row):
        if row.session != self.session:
            return "session_mismatch"
        if (not row.request_id or row.revision <= 0 or
                not row.created_tick <= now <= row.expires_tick):
            return "invalid_or_expired"
        if row.request_id in self.accepted:
            return "already_recorded" if self.accepted[row.request_id] == row else "identity_conflict"
        if row.revision <= self.latest:
            return "obsolete_revision"
        self.accepted[row.request_id] = row
        self.latest = row.revision
        self.commits += 1
        return "recorded_on_paper"

    def readback(self, request_id, observed_value, *, session, fresh):
        if session != self.session or not fresh or request_id not in self.accepted:
            return "readback_unqualified"
        row = self.accepted[request_id]
        if row.revision != self.latest:
            return "readback_superseded"
        return "paper_readback_matches" if observed_value == row.value else "paper_readback_mismatch"


FIRST = PaperRequest("A", "q1", 1, 2, 5, 7)


if __name__ == "__main__":
    print("SYNTHETIC LEDGER ONLY. No transport or actuation.")
    l = Ledger("A")
    print("first", l.receive(3, FIRST), "repeat", l.receive(4, FIRST), "write count", l.commits)
    print("expired", l.receive(6, FIRST))
    print("independent inspector", l.readback("q1", 8, session="A", fresh=True))
    print("changed payload", l.receive(4, replace(FIRST, value=8)))
