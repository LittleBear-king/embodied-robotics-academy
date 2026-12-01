"""Purely in-memory mock/replay dispatch; deliberately no real implementation."""
from dataclasses import dataclass
from math import isfinite
import unittest


@dataclass(frozen=True)
class Receipt:
    source: str
    timebase: str
    tick: int
    q: float


class Driver:
    def __init__(self):
        self.mode = "LOCKED"
        self.active = False
        self.epoch = 0
        self.command_audit = []
        self.feedback = None
        self.index = 0

    def select(self, profile, authorization_claim=False):
        # Deliberately untrusted; the fixture has no real transport even if true.
        if self.active:
            return "DEACTIVATE_FIRST"
        self.mode = "LOCKED"
        self.feedback = None
        self.index = 0
        if type(profile) is str and profile in ("MOCK","REPLAY"):
            self.mode=profile
            return "SELECTED_OFFLINE"
        if profile == "REAL":
            return "REAL_UNAVAILABLE_LOCKED"
        return "INVALID_PROFILE_LOCKED"

    def activate(self):
        if self.active or self.mode not in ("MOCK","REPLAY"):
            return "ACTIVATION_REFUSED"
        self.active=True
        self.epoch+=1
        return "ACTIVE_OFFLINE"

    def deactivate(self):
        self.active=False
        self.feedback=None
        self.index=0

    def read(self):
        if not self.active:
            return None
        data = {
            "MOCK": (("synthetic-script","mock-tick",1,.10),
                     ("synthetic-script","mock-tick",2,.12)),
            "REPLAY": (("synthetic-recording","recorded-tick",41,-.15),
                       ("synthetic-recording","recorded-tick",49,-.13)),
        }[self.mode]
        if self.index >= len(data):
            self.feedback=None
            self.active=False
            self.mode="LOCKED"
            return None
        self.feedback=Receipt(*data[self.index])
        self.index+=1
        return self.feedback

    def write(self, target, epoch):
        if (not self.active or self.feedback is None
            or type(epoch) is not int or epoch != self.epoch):
            return "TARGET_REFUSED"
        if type(target) not in (int,float) or not isfinite(target) or abs(target)>.5:
            return "TARGET_REFUSED"
        status={"MOCK":"MOCK_CAPTURE_NO_DEVICE", "REPLAY":"REPLAY_AUDIT_NOT_APPLIED"}[self.mode]
        self.command_audit.append((status,epoch,target))
        return status


def contract_case(mode):
    d=Driver()
    assert d.select(mode)=="SELECTED_OFFLINE"
    assert d.activate()=="ACTIVE_OFFLINE"
    assert d.write(.3,d.epoch)=="TARGET_REFUSED"
    s=d.read()
    assert s is not None
    record=d.write(.3,d.epoch)
    assert d.feedback==s
    t=d.read()
    assert t is not None and t.source==s.source and t.timebase==s.timebase and t.tick>s.tick
    return d,s,t,record


class Checks(unittest.TestCase):
    def test_default_and_explicit_real_never_write(self):
        d=Driver()
        self.assertEqual(d.activate(),"ACTIVATION_REFUSED")
        for flag in (False,True,"yes",None):
            self.assertEqual(d.select("REAL",flag),"REAL_UNAVAILABLE_LOCKED")
            self.assertEqual(d.activate(),"ACTIVATION_REFUSED")
            self.assertIsNone(d.read())
            self.assertEqual(d.write(.1,d.epoch),"TARGET_REFUSED")
        self.assertEqual(d.command_audit,[])

    def test_common_contract_not_common_backend_evidence(self):
        m,s,t,x=contract_case("MOCK")
        r,u,v,y=contract_case("REPLAY")
        self.assertEqual((s.q,t.q),(0.10,0.12))
        self.assertEqual((u.q,v.q),(-.15,-.13))
        self.assertNotEqual(s.timebase,u.timebase)
        self.assertEqual(x,"MOCK_CAPTURE_NO_DEVICE")
        self.assertEqual(y,"REPLAY_AUDIT_NOT_APPLIED")
        self.assertEqual(m.command_audit[0][-1],r.command_audit[0][-1])

    def test_unknown_profile_does_not_fall_back(self):
        d=Driver()
        for token in ("MOCK","REPLAY"):
            d.select(token)
            self.assertEqual(d.select("real "),"INVALID_PROFILE_LOCKED")
            self.assertEqual(d.mode,"LOCKED")

    def test_no_hot_switch_and_old_epoch_not_reused(self):
        d,s,t,x=contract_case("MOCK")
        old=d.epoch
        for profile in ("REAL","REPLAY"):
            self.assertEqual(d.select(profile),"DEACTIVATE_FIRST")
        self.assertEqual(d.mode,"MOCK")
        d.deactivate()
        self.assertEqual(d.select("REPLAY"),"SELECTED_OFFLINE")
        self.assertEqual(d.activate(),"ACTIVE_OFFLINE")
        self.assertIsNotNone(d.read())
        self.assertEqual(d.write(.2,old),"TARGET_REFUSED")
        self.assertEqual(d.write(.2,d.epoch),"REPLAY_AUDIT_NOT_APPLIED")

    def test_replay_eof_is_not_keep_last_feedback(self):
        d,s,t,x=contract_case("REPLAY")
        self.assertIsNone(d.read())
        self.assertIsNone(d.feedback)
        self.assertEqual(d.mode,"LOCKED")
        self.assertEqual(d.write(.3,d.epoch),"TARGET_REFUSED")
        self.assertEqual(len(d.command_audit),1)

    def test_bad_mock_target_does_not_create_receipt(self):
        d,s,t,x=contract_case("MOCK")
        for wrong in (True,.51,".1",float("nan"),float("inf")):
            self.assertEqual(d.write(wrong,d.epoch),"TARGET_REFUSED")
        self.assertEqual(len(d.command_audit),1)

    def test_repeat_common_workflow_deterministically(self):
        for mode in ("MOCK","REPLAY"):
            a=contract_case(mode)
            b=contract_case(mode)
            self.assertEqual(a[0].command_audit,b[0].command_audit)
            self.assertEqual(a[1:],b[1:])


if __name__=="__main__":
    for mode in ("MOCK","REPLAY"):
        d,s,t,receipt=contract_case(mode)
        print("SYNTHETIC",mode,s,t,receipt)
    print("REAL is not implemented and is always locked in this fixture.")
    unittest.main(verbosity=2)
