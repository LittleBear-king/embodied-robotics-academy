"""Portable, offline state/replay fixture. No real controllers or services."""
from fractions import Fraction
import argparse
import hashlib
import json
from pathlib import Path
import unittest

BASE = Path(__file__).resolve().parent
EXPECTED = "duck-fixture/1"
POLICY = "cancel-before-ack/1"
ORDER = {"request":0,"cancel":1,"ack":2,"observe":3}


def read_fixture():
    payload=(BASE/"fixture.json").read_bytes()
    f=json.loads(payload)
    if (f["schema"],f["clock"],f["policy"])!=(EXPECTED,"synthetic-ticks",POLICY):
        raise ValueError("incompatible fixture contract")
    ids=[e["id"] for e in f["data"]]
    if len(ids)!=len(set(ids)) or any(e["kind"] not in ORDER for e in f["data"]):
        raise ValueError("duplicate event ID or unsupported event kind")
    return f,hashlib.sha256(payload).hexdigest()


def replay(events, *, wrong_order=False):
    order={"request":0,"ack":1,"cancel":2,"observe":3} if wrong_order else ORDER
    state="idle"
    rows=[]
    for e in sorted(events,key=lambda e:(e["at"],order[e["kind"]],e["id"])):
        action=None
        if e["kind"]=="request" and state=="idle":
            state="pending"
        elif e["kind"]=="cancel" and state in ("pending","granted"):
            state="cancelled"
        elif e["kind"]=="ack" and state=="pending":
            state="granted"
            action="preview-intent"
        rows.append((e["id"],state,action))
    return rows


def first_difference(ref, other, atol):
    if atol<0:
        raise ValueError("negative tolerance")
    for i,(a,b) in enumerate(zip(ref,other)):
        if abs(Fraction(a)-Fraction(b))>atol:
            return ("outside",i,b-a)
    if len(ref)!=len(other):
        return ("missing",min(len(ref),len(other)),None)
    return None


def sample(seed, stream, index):
    # Versioned, reproducible teaching sequence; not a physical noise model.
    token=f"teaching-v1|{seed}|{stream}|{index}".encode("ascii")
    return int.from_bytes(hashlib.sha256(token).digest()[:4],"big")


def obs_noise(seed, diagnostic_calls, wrong=False):
    return tuple(sample(seed,"obs",i+(diagnostic_calls if wrong else 0)) for i in range(6))


def report():
    f,digest=read_fixture()
    x=f["measurement"]
    expected=replay(f["data"])
    wrong=replay(f["data"],wrong_order=True)
    observable_first=next((i,a,b) for i,(a,b) in enumerate(zip(expected,wrong)) if a!=b)
    seq0=obs_noise(f["seed"],0)
    seq1=obs_noise(f["seed"],3)
    leak=obs_noise(f["seed"],3,wrong=True)
    return {"identity":{"digest":digest,"schema":f["schema"],"clock":f["clock"],"policy":f["policy"],"seed":f["seed"]},
            "paths":{"nominal":expected,"fault":wrong,"first_difference":observable_first},
            "tolerance":{"within":first_difference(x["reference"],x["within"],x["atol"]),
                         "outside":first_difference(x["reference"],x["outside"],x["atol"])},
            "random":{"isolated":seq0==seq1,"leak_detected":seq0!=leak,"noise":seq0}}


class ReplayTests(unittest.TestCase):
    def test_manually_readable_nominal_and_ignored_input_order(self):
        f,_=read_fixture()
        nominal=[("req","pending",None),("x","cancelled",None),
                 ("ack","cancelled",None),("v","cancelled",None)]
        self.assertEqual(replay(f["data"]),nominal)
        self.assertEqual(replay(reversed(f["data"])),nominal)

    def test_look_at_intent_even_when_terminal_state_matches(self):
        rep=report()["paths"]
        self.assertEqual(rep["nominal"][-1],rep["fault"][-1])
        self.assertEqual(rep["first_difference"],
                         (1,("x","cancelled",None),("ack","granted","preview-intent")))

    def test_tolerance_endpoints_and_missing_are_separate(self):
        rep=report()["tolerance"]
        self.assertIsNone(rep["within"])
        self.assertEqual(rep["outside"],("outside",1,-2))
        self.assertEqual(first_difference([12,8],[12],1),("missing",1,None))

    def test_diagnostic_interference_reference_and_fault(self):
        f,_=read_fixture()
        a=obs_noise(f["seed"],0)
        b=obs_noise(f["seed"],9)
        other=obs_noise(f["seed"],9,wrong=True)
        self.assertEqual(a,b)
        self.assertNotEqual(a,other)
        self.assertNotEqual(sample(f["seed"],"obs",0),sample(f["seed"],"diagnostic",0))

    def test_run_identity_preserves_raw_bytes(self):
        f,digest=read_fixture()
        self.assertEqual(report()["identity"]["digest"],digest)
        self.assertNotEqual(hashlib.sha256(json.dumps(f).encode()).hexdigest(),digest)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args()
    if args.json:
        print(json.dumps(report(),ensure_ascii=False,sort_keys=True))
    else:
        unittest.main(argv=["runner"],verbosity=2)
