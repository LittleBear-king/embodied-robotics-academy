"""Offline lesson fixture. Names, times and permissions are invented."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Lot:
    serial: str
    batch: str
    part: str
    revision: str
    discrepancy: str
    evidence: str
    isolated: bool = True


@dataclass(frozen=True)
class Permit:
    permit_id: str
    batch: str
    part: str
    revision: str
    discrepancy: str
    allowed_serials: frozenset[str]
    begin: int
    end_exclusive: int
    maximum: int
    purpose: str
    decision: str


@dataclass(frozen=True)
class Request:
    tick: int
    serial: str
    purpose: str
    scanned_bin: str
    line_clear: bool


class Fixture:
    def __init__(self, lots, permit):
        self.lots = {lot.serial: lot for lot in lots}
        if len(self.lots) != len(lots):
            raise ValueError("duplicate local serial census")
        self.permit = permit
        self.used = set()
        self.audit = []

    def request(self, req, expected_bin):
        lot = self.lots.get(req.serial)
        p = self.permit
        reason = self.check(p, lot, req, expected_bin)
        if reason == "paper-move":
            self.lots[lot.serial] = replace(lot, isolated=False)
            self.used.add(lot.serial)
        self.audit.append((p.permit_id, req.serial, req.tick, reason))
        return reason

    def check(self, p, lot, req, expected_bin):
        if lot is None:
            return "unknown-serial"
        if lot.serial in self.used:
            return "already-recorded"
        if not lot.isolated:
            return "state-mismatch"
        if lot.evidence != "verified-teaching-record":
            return "evidence-missing"
        if req.scanned_bin != expected_bin or not req.line_clear:
            return "mixing-control"
        if p.decision != "approved-synthetic":
            return "permit-not-approved"
        if not p.begin <= req.tick < p.end_exclusive:
            return "outside-time-window"
        actual = lot.batch, lot.part, lot.revision, lot.discrepancy, req.purpose
        intended = p.batch, p.part, p.revision, p.discrepancy, p.purpose
        if actual != intended or lot.serial not in p.allowed_serials:
            return "out-of-scope"
        if len(self.used) >= p.maximum:
            return "quota-exhausted"
        return "paper-move"


A = Lot("A-01", "B-17", "shoe-gauge-demo", "r3", "mark-location-D",
        "verified-teaching-record")
A2 = replace(A, serial="A-02")
A3 = replace(A, serial="A-03")
B = replace(A, serial="B-01", batch="B-18")
P = Permit("P-1", "B-17", A.part, "r3", A.discrepancy,
           frozenset({"A-01", "A-02", "B-01"}), 100, 120, 1,
           "dry-demo", "approved-synthetic")
R = Request(100, A.serial, "dry-demo", "hold-bin-4", True)


class Lab(unittest.TestCase):
    def expect_hold(self, fixture, req, expected):
        self.assertEqual(fixture.request(req, "hold-bin-4"), expected)
        self.assertTrue(fixture.lots[req.serial].isolated)
        self.assertEqual(fixture.audit[-1][-1], expected)

    def test_time_bounds(self):
        for t, expectation in ((99, False), (100, True), (119, True), (120, False)):
            fix = Fixture([A], P)
            req = replace(R, tick=t)
            if expectation:
                self.assertEqual(fix.request(req, "hold-bin-4"), "paper-move")
                self.assertFalse(fix.lots[A.serial].isolated)
            else:
                self.expect_hold(fix, req, "outside-time-window")

    def test_other_lot_even_when_serial_in_list(self):
        fix = Fixture([A,B], P)
        self.expect_hold(fix, replace(R,serial="B-01"), "out-of-scope")
        self.assertEqual(fix.used,set())

    def test_identical_batch_but_not_serial_purpose_revision_or_defect(self):
        fix = Fixture([A3], P)
        self.expect_hold(fix, replace(R,serial="A-03"), "out-of-scope")
        for lot, req in ((replace(A,revision="r4"), R),
                         (replace(A,discrepancy="other"), R),
                         (A, replace(R,purpose="production"))):
            self.expect_hold(Fixture([lot],P), req, "out-of-scope")

    def test_bin_clearance_missing_evidence_and_draft(self):
        self.expect_hold(Fixture([A],P), replace(R,scanned_bin="hold-bin-9"), "mixing-control")
        self.expect_hold(Fixture([A],P), replace(R,line_clear=False), "mixing-control")
        self.expect_hold(Fixture([replace(A,evidence="missing")],P), R, "evidence-missing")
        self.expect_hold(Fixture([A],replace(P,decision="draft")), R, "permit-not-approved")

    def test_quota_and_duplicate_do_not_release_second_piece(self):
        fix = Fixture([A,A2],P)
        self.assertEqual(fix.request(R,"hold-bin-4"), "paper-move")
        self.assertEqual(fix.request(R,"hold-bin-4"), "already-recorded")
        self.expect_hold(fix, replace(R,serial="A-02"), "quota-exhausted")
        self.assertEqual(fix.used, {"A-01"})
        self.assertEqual(len(fix.audit),3)

    def test_unknown_and_duplicate_inventory(self):
        fix = Fixture([A],P)
        self.assertEqual(fix.request(replace(R,serial="U"),"hold-bin-4"),"unknown-serial")
        self.assertTrue(fix.lots["A-01"].isolated)
        with self.assertRaises(ValueError):
            Fixture([A,A],P)


if __name__ == "__main__":
    f = Fixture([A,A2,A3,B],P)
    for label,q in (
        ("early", replace(R,tick=99)),
        ("wrong batch", replace(R,serial="B-01")),
        ("wrong bin", replace(R,scanned_bin="hold-bin-9")),
        ("valid synthetic rehearsal",R),
        ("replay",R),
        ("quota exhausted",replace(R,serial="A-02")),
        ("expiry",replace(R,serial="A-02",tick=120)),
    ):
        print(label, f.request(q,"hold-bin-4"), flush=True)
    print("still isolated", sorted(k for k,v in f.lots.items() if v.isolated), flush=True)
    unittest.main(verbosity=2)
