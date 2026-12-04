"""Offline, fictitious board-identity admission lab; no devices or network."""
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class Observation:
    event: str
    sn: str
    pn: str
    fixture: str

class Gate:
    def __init__(self):
        self.units = {}
        self.events = {}
        self.fixtures = {}
        self.catalog = {"PN-DUCK-CTRL", "PN-DUCK-PWR"}

    def admit(self, x):
        if x.event in self.events:
            return "REPLAY" if self.events[x.event] == x else "EVENT_CONFLICT"
        if not re.fullmatch(r"SN-[0-9]{8}", x.sn, re.ASCII):
            return "BAD_SERIAL"
        if x.pn not in self.catalog:
            return "UNKNOWN_PART"
        if x.sn in self.units and self.units[x.sn] != x.pn:
            return "IDENTITY_CONFLICT"
        if x.sn in self.fixtures and self.fixtures[x.sn] != x.fixture:
            return "OCCUPIED"
        self.events[x.event] = x
        self.units[x.sn] = x.pn
        self.fixtures[x.sn] = x.fixture
        return "ACCEPT"

def run():
    gate = Gate()
    def check(e, s, p, f, expected):
        old = (gate.units.copy(), gate.events.copy(), gate.fixtures.copy())
        outcome = gate.admit(Observation(e, s, p, f))
        assert outcome == expected, (expected, outcome)
        if outcome != "ACCEPT":
            assert old == (gate.units, gate.events, gate.fixtures)
        print(e, outcome)
    s,p,f="SN-00000012","PN-DUCK-CTRL","A"
    check("01",s,p,f,"ACCEPT")
    check("01",s,p,f,"REPLAY")
    check("01",s,p,"B","EVENT_CONFLICT")
    check("02",p,p,f,"BAD_SERIAL")
    check("03","SN-００００００１２",p,f,"BAD_SERIAL")
    check("04",s,s,f,"UNKNOWN_PART")
    check("05",s,"PN-DUCK-PWR",f,"IDENTITY_CONFLICT")
    check("06",s,p,"B","OCCUPIED")
    check("07","SN-00000013",p,"B","ACCEPT")
    assert len(gate.units) == 2 and len(gate.events)==2
if __name__ == "__main__":
    run()
