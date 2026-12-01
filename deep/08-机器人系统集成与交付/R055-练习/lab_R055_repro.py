"""Deterministic offline ledger. No device, bus, network, time or action implementation."""
from dataclasses import dataclass
from fractions import Fraction as Q
from hashlib import sha256
import json
import unittest


@dataclass(frozen=True)
class Manifest:
    version: str="paper-v1"
    speed: Q=Q(2)
    epoch: str="paper-A"
    route: str="ledger"
    each_hardware_path_disconnected: bool=True


data=((0,"intent","paper-1"),(2,"feedback","paper-1"),
      (2,"diagnostic","paper-1"),(6,"feedback","paper-2"))


def reproduce(events, config):
    if config.route!="ledger" or config.each_hardware_path_disconnected is not True:
        raise ValueError("offline analysis only")
    if config.version!="paper-v1" or not config.epoch or config.speed<=0:
        raise ValueError("invalid synthetic manifest")
    if not events or any(t<0 or role not in ("intent","feedback","diagnostic")
                         for t,role,ident in events):
        raise ValueError("invalid synthetic events")
    if any(a[0]>b[0] for a,b in zip(events,events[1:])):
        raise ValueError("undefined original order")
    start=events[0][0]
    result=tuple((tick,str((tick-start)/config.speed),i,role,ident)
                 for i,(tick,role,ident) in enumerate(events))
    body=(config.version,str(config.speed),config.epoch,config.route,result)
    digest=sha256(json.dumps(body,separators=(",",":")).encode()).hexdigest()
    return result,digest


class Checks(unittest.TestCase):
    def test_reproducible_schedule_and_order(self):
        first=reproduce(data,Manifest())
        self.assertEqual(first,reproduce(data,Manifest()))
        self.assertEqual([x[1] for x in first[0]],["0","1","1","3"])
        self.assertEqual([x[3] for x in first[0]],["intent","feedback","diagnostic","feedback"])

    def test_config_changes_playback_not_source(self):
        a,da=reproduce(data,Manifest())
        b,db=reproduce(data,Manifest(speed=Q(1,2)))
        self.assertEqual([x[1] for x in b],["0","4","4","12"])
        self.assertEqual([(x[0],*x[2:]) for x in a],[(x[0],*x[2:]) for x in b])
        self.assertNotEqual(da,db)

    def test_closed_gate_even_without_intent(self):
        for cfg in (Manifest(route="real"),Manifest(each_hardware_path_disconnected=False)):
            with self.assertRaises(ValueError):
                reproduce(data[1:],cfg)

    def test_version_epoch_failure_and_revision(self):
        a=reproduce(data,Manifest())
        b=reproduce(data,Manifest(epoch="paper-B"))
        self.assertEqual(a[0],b[0])
        self.assertNotEqual(a[1],b[1])
        with self.assertRaises(ValueError):
            reproduce(data,Manifest(version="unknown"))

    def test_reject_bad_clock_and_order(self):
        for e,cfg in ((data,Manifest(speed=0)),(tuple(reversed(data)),Manifest())):
            with self.assertRaises(ValueError):
                reproduce(e,cfg)


if __name__=="__main__":
    unittest.main(verbosity=2)
