"""Independent synthetic I/O schema and vector witnesses, not a model runner."""
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from math import acos, degrees, isclose, sqrt
import json
import unittest
import sys


@dataclass(frozen=True)
class Term:
    name:str
    width:int
    unit:str
    frame:str
    transform:str
    epoch:str


@dataclass(frozen=True)
class Contract:
    version:str
    dtype:str
    inputs:tuple[Term,...]
    outputs:tuple[Term,...]


BASE=Contract("paper-actor-v1","float32",
              (Term("imu_dir",3,"ratio","body","attitude-gravity","capture-k"),
               Term("history",2,"ratio","joint-order-A","previous-action","apply-k-1")),
              (Term("command",2,"ratio","joint-order-A","policy-target","decision-k"),))


def io_shape(c):
    return c.dtype,sum(x.width for x in c.inputs),sum(x.width for x in c.outputs)


def fingerprint(c):
    for xs in (c.inputs,c.outputs):
        if not xs or len({t.name for t in xs})!=len(xs) or any(
                type(t.width) is not int or t.width<1 or not all(
                    (t.name,t.unit,t.frame,t.transform,t.epoch)) for t in xs):
            raise ValueError("invalid semantic terms")
    blob=json.dumps(asdict(c),sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    return sha256(blob).hexdigest()


def compare(a,b):
    return {"shape_equal":io_shape(a)==io_shape(b),
            "exact_semantic_match":fingerprint(a)==fingerprint(b)}


def identity_case(accel):
    if len(accel)!=3:
        raise ValueError("paper vector must have 3 entries")
    n=sqrt(sum(x*x for x in accel))
    # Constant body==world identity witness only; no simulator or private code.
    projected=(0.0,0.0,-1.0)
    alternate=projected if n<=0.1 else tuple(-x/n for x in accel)
    dot=sum(x*y for x,y in zip(projected,alternate))
    return {"projected":projected,"proxy":alternate,"same_size":True,
            "proxy_fallback":n<=0.1,"angle_deg":degrees(acos(max(-1.0,min(1.0,dot))))}


def with_input(index=0,**change):
    return replace(BASE,inputs=tuple(replace(x,**change) if i==index else x
                                    for i,x in enumerate(BASE.inputs)))


class Tests(unittest.TestCase):
    def test_schema_equality(self):
        self.assertEqual(compare(BASE,BASE),{"shape_equal":True,"exact_semantic_match":True})
        self.assertEqual(compare(BASE,with_input(width=4)),
                         {"shape_equal":False,"exact_semantic_match":False})

    def test_semantic_mutations(self):
        for ch in ({"unit":"m/s^2"},{"frame":"sensor"},{"transform":"normalized-negative-acc"},
                   {"epoch":"appearance-k"},{"name":"alias-unapproved"}):
            self.assertEqual(compare(BASE,with_input(**ch)),
                             {"shape_equal":True,"exact_semantic_match":False})
        for changed in (replace(BASE,inputs=BASE.inputs[::-1]),
                        replace(BASE,version="paper-actor-v2"),
                        replace(BASE,outputs=(replace(BASE.outputs[0],frame="joint-order-B"),))):
            self.assertEqual(compare(BASE,changed),{"shape_equal":True,"exact_semantic_match":False})

    def test_invalid_schema(self):
        for c in (with_input(width=0),with_input(unit=""),
                  replace(BASE,inputs=(BASE.inputs[0],)*2)):
            with self.assertRaises(ValueError):
                fingerprint(c)

    def test_static_and_boundary(self):
        for a,fallback in (((0,0,9.81),False),((0,0,0),True),((0.1,0,0),True)):
            x=identity_case(a)
            self.assertEqual(x["projected"],x["proxy"])
            self.assertEqual(x["proxy_fallback"],fallback)
        self.assertFalse(identity_case((0.1001,0,0))["proxy_fallback"])

    def test_dynamic(self):
        x=identity_case((3,0,4))
        self.assertEqual(x["proxy"],(-0.6,0.0,-0.8))
        self.assertTrue(isclose(x["angle_deg"],36.86989764584401,abs_tol=1e-9))
        self.assertTrue(isclose(sum(v*v for v in x["proxy"]),1))

    def test_pythagorean_oracle(self):
        for k in range(1,16):
            a=identity_case((3*k,0,4*k))
            b=identity_case((0,3*k,4*k))
            self.assertAlmostEqual(a["angle_deg"],b["angle_deg"])
            self.assertEqual(a["proxy"],(-0.6,0.0,-0.8))
            self.assertEqual(b["proxy"],(0.0,-0.6,-0.8))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-io-check-v1","fingerprint":fingerprint(BASE),
                          "semantic_mismatch":compare(BASE,with_input(transform="normalized-negative-acc")),
                          "static":identity_case((0,0,9.81)),
                          "dynamic":identity_case((3,0,4)),"fallback":identity_case((0,0,0)),
                          "onnx_or_device_run":False},sort_keys=True))
    else:
        unittest.main()
