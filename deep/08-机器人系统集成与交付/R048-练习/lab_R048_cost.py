"""Inert byte-accounting model. No message I/O, networking or benchmarking."""
from dataclasses import dataclass
from fractions import Fraction as Q
import unittest


@dataclass(frozen=True)
class Case:
    label: str
    payload: int
    encoded: int
    serialization: int
    copies: int
    transfer: int
    wait: int

    @property
    def total(self):
        return self.serialization + self.copies + self.transfer + self.wait


def budget(payload, mode, wait=4):
    if not isinstance(payload, int) or payload <= 0 or wait < 0:
        raise ValueError("invalid synthetic input")
    if mode == "encoded":
        b=payload+64
        return Case(mode,payload,b,2+b//64+(b%64>0),2*((b+127)//128),1+(b+63)//64,wait)
    if mode == "one_copy_less":
        b=payload+64
        return Case(mode,payload,b,2+b//64+(b%64>0),(b+127)//128,1+(b+63)//64,wait)
    if mode == "shared_handle":
        return Case(mode,payload,0,0,0,2,wait)
    raise ValueError("unknown course mode")


def immutable_lease(start, held, pool, messages):
    if pool < 1 or held < 1:
        raise ValueError("invalid lease")
    end, accepted, rejected = [], [], []
    for tick in messages:
        if tick < start:
            raise ValueError("before model")
        end = [t for t in end if t > tick]
        if len(end)==pool:
            rejected.append(tick)
        else:
            accepted.append(tick)
            end.append(tick+held)
    return tuple(accepted),tuple(rejected)


class Checks(unittest.TestCase):
    def test_stage_math(self):
        e=budget(960,"encoded")
        self.assertEqual((e.encoded,e.serialization,e.copies,e.transfer,e.wait,e.total),
                         (1024,18,16,17,4,55))
        self.assertEqual(e.serialization,2+int(Q(e.encoded,64)))
        self.assertEqual(e.total-e.wait,51)

    def test_per_copy_not_end_to_end(self):
        e=budget(960,"encoded")
        n=budget(960,"one_copy_less")
        self.assertEqual((n.total,e.total-n.total),(47,8))
        self.assertEqual((e.serialization,e.transfer,e.wait),(n.serialization,n.transfer,n.wait))
        self.assertEqual(budget(960,"one_copy_less",0).total,43)

    def test_boundary(self):
        self.assertEqual(budget(961,"encoded").total-budget(960,"encoded").total,4)
        self.assertEqual((budget(1,"encoded").encoded,budget(1,"encoded").total),(65,13))

    def test_handle_not_zero_latency(self):
        h=budget(960,"shared_handle")
        self.assertEqual((h.encoded,h.total),(0,6))

    def test_pool_lifetime(self):
        self.assertEqual(immutable_lease(0,3,2,(0,1,2,3)), ((0,1,3),(2,)))
        self.assertEqual(immutable_lease(0,2,2,(0,1,2,3)), ((0,1,2,3),()))

    def test_negative(self):
        for args in ((0,"encoded"),(1,"magic"),(4,"encoded",-1)):
            with self.assertRaises(ValueError):
                budget(*args)


if __name__ == "__main__":
    unittest.main(verbosity=2)
