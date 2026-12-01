"""Paper-only identity binding; no calibration writes, files or equipment."""
from collections import Counter
from dataclasses import dataclass, replace
import csv
import io
import sys
import unittest


PAYLOAD="""device,revision,generation,axis,status
D01,R2,G03,y,qualified
D02,R2,G04,y,qualified
D03,R2,G05,y,pending
D04,R1,G01,y,qualified
D05,R2,G02,x,qualified
D06,R2,G09,y,revoked
D07,R2,G10,y,qualified
D07,R2,G10,y,qualified
"""


@dataclass(frozen=True)
class Need:
    device: str = "D01"
    revision: str = "R2"
    generation: str = "G03"
    axis: str = "y"


def bind(need, rows):
    same=[r for r in rows if r["device"]==need.device]
    if not same:
        return "pending",("device_not_found",)
    keyed=[r for r in same if r["generation"]==need.generation]
    if not keyed:
        return "hold",("generation_mismatch",)
    if len(keyed)!=1:
        return "hold",("identity_collision",)
    r=keyed[0]
    errors=tuple(key+"_mismatch" for key in ("revision","axis")
                 if r[key]!=getattr(need,key))
    if errors:
        return "hold",errors
    if r["status"]=="revoked":
        return "hold",("revoked",)
    if r["status"]!="qualified":
        return "pending",("qualification_unproven",)
    return "candidate",()


def rows(text=PAYLOAD):
    return tuple(csv.DictReader(io.StringIO(text)))


def cases():
    a=Need()
    yield "matching_device_and_generation",a
    yield "known_other_device_same_requested_generation",replace(a,device="D02")
    yield "wrong_generation_same_device",replace(a,generation="G04")
    yield "no_device_record",replace(a,device="D00")
    yield "unproven_qualification",replace(a,device="D03",generation="G05")
    yield "wrong_revision",replace(a,device="D04",generation="G01")
    yield "wrong_axis",replace(a,device="D05",generation="G02")
    yield "revoked_record",replace(a,device="D06",generation="G09")
    yield "ambiguous_duplicate",replace(a,device="D07",generation="G10")


class Test(unittest.TestCase):
    def test_full_matrix(self):
        self.assertEqual(Counter(bind(n,rows())[0] for _,n in cases()),
                         {"candidate":1,"pending":2,"hold":6})

    def test_other_device_and_generation(self):
        self.assertEqual(bind(Need(device="D02"),rows()),("hold",("generation_mismatch",)))
        self.assertEqual(bind(Need(generation="G04"),rows()),("hold",("generation_mismatch",)))

    def test_exact_name_not_numeric_or_case_match(self):
        self.assertEqual(bind(Need(device="D1"),rows()),("pending",("device_not_found",)))
        self.assertEqual(bind(Need(generation="g03"),rows()),("hold",("generation_mismatch",)))

    def test_duplicate_and_scope(self):
        self.assertEqual(bind(Need(device="D07",generation="G10"),rows()),
                         ("hold",("identity_collision",)))
        self.assertEqual(bind(Need(revision="R3",axis="x"),rows()),
                         ("hold",("revision_mismatch","axis_mismatch")))

    def test_revoked_distinct_from_unknown(self):
        self.assertEqual(bind(Need(device="D06",generation="G09"),rows())[1],("revoked",))
        self.assertEqual(bind(Need(device="D03",generation="G05"),rows())[0],"pending")


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for name,n in cases():
            print(name,*bind(n,rows()))
    else:
        raise SystemExit("usage: bind_calibration.py [--test]")
