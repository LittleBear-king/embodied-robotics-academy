"""Local lifecycle/ownership teaching fixture. Not ROS, hardware, or an actuator."""
from dataclasses import dataclass
from math import isfinite
from numbers import Real
import unittest


@dataclass(frozen=True)
class Sample:
    q: float       # mock measured rad
    tick: int      # synthetic integer clock
    seq: int       # per synthetic measurement session


@dataclass(frozen=True)
class Command:
    target: float  # mock requested rad, never dispatched outside memory
    tick: int
    epoch: int
    owner: str


def numeric(x, limit):
    return isinstance(x, Real) and not isinstance(x, bool) and isfinite(x) and abs(x) <= limit


def counter(x):
    return type(x) is int and x >= 0


class Adapter:
    def __init__(self):
        self.state = "NEW"
        self.epoch = 0
        self.owner = None
        self.measured = None
        self.pending = None
        self.receipts = []
        self.reason = None

    def configure(self):
        if self.state != "NEW":
            raise ValueError("not new")
        self.state = "INACTIVE"

    def fresh(self, now):
        return (counter(now) and self.measured is not None
                and 0 <= now-self.measured.tick <= 3)

    def read(self, data, now):
        if self.state not in ("INACTIVE","ACTIVE"):
            return "NOT_AVAILABLE"
        prev = self.measured
        good = (isinstance(data, Sample) and counter(now)
                and numeric(data.q, 1.) and counter(data.tick) and counter(data.seq)
                and 0 <= now-data.tick <= 3
                and (prev is None or (data.seq > prev.seq and data.tick >= prev.tick)))
        if not good:
            return self.fail("READ_INVALID")
        self.measured = data
        return "MEASURED"

    def activate(self, owner, now):
        if (self.state != "INACTIVE" or not isinstance(owner,str)
                or not owner or not self.fresh(now)):
            return "ACTIVATION_REFUSED"
        self.state = "ACTIVE"
        self.owner = owner
        self.epoch += 1
        return "ACTIVE"

    def stage(self, command, now):
        if self.state != "ACTIVE":
            return "NOT_AVAILABLE"
        if (not isinstance(command,Command) or command.owner != self.owner
                or type(command.epoch) is not int or command.epoch != self.epoch
                or not numeric(command.target, .8) or not counter(command.tick)
                or not counter(now) or not 0 <= now-command.tick <= 2):
            return "COMMAND_REFUSED_NO_REPLACEMENT"
        if self.pending is not None:
            return "PENDING_OCCUPIED"
        self.pending = command
        return "STAGED"

    def write(self, now, paper_sink_ok=True):
        if self.state != "ACTIVE":
            return "NOT_AVAILABLE"
        if not self.fresh(now):
            return self.fail("STATE_STALE")
        p = self.pending
        self.pending = None
        if p is None:
            return "NO_PENDING"
        if not 0 <= now-p.tick <= 2:
            return "COMMAND_EXPIRED"
        if paper_sink_ok is not True:
            return self.fail("WRITE_FAILED")
        self.receipts.append(("MOCK_ACCEPTED_NOT_MEASURED", p.target, p.epoch))
        return self.receipts[-1][0]

    def revoke(self):
        self.owner = self.pending = self.measured = None

    def deactivate(self):
        if self.state != "ACTIVE":
            raise ValueError("not active")
        self.revoke()
        self.state = "INACTIVE"

    def fail(self, reason):
        self.revoke()
        self.state, self.reason = "FAULT", reason
        return "ERROR_STOP_REQUESTED"

    def acknowledge_fault(self):
        if self.state != "FAULT":
            raise ValueError("no fault to clear")
        self.reason = None
        self.state = "INACTIVE"


def ready():
    a=Adapter()
    a.configure()
    a.read(Sample(.1,10,1),10)
    a.activate("demo",10)
    return a


class Checks(unittest.TestCase):
    def test_activation_gate_requires_fresh_state(self):
        a=Adapter()
        a.configure()
        self.assertEqual(a.activate("demo",10),"ACTIVATION_REFUSED")
        self.assertEqual(a.stage(Command(.3,10,1,"demo"),10),"NOT_AVAILABLE")
        self.assertEqual(a.read(Sample(.1,10,1),10),"MEASURED")
        self.assertEqual(a.activate("demo",14),"ACTIVATION_REFUSED")
        self.assertEqual(a.activate("demo",13),"ACTIVE")
        self.assertEqual(a.write(13),"NO_PENDING")

    def test_command_receipt_is_not_feedback(self):
        a=ready()
        self.assertEqual(a.stage(Command(.4,10,a.epoch,"demo"),10),"STAGED")
        self.assertEqual(a.write(11),"MOCK_ACCEPTED_NOT_MEASURED")
        self.assertEqual(a.measured.q,.1)
        self.assertEqual(a.write(11),"NO_PENDING")
        self.assertEqual(len(a.receipts),1)

    def test_wrong_owner_generation_type_and_nonfinite(self):
        a=ready()
        for c in (Command(.2,10,a.epoch,"other"),Command(.2,10,True,"demo"),
                  Command(float("nan"),10,a.epoch,"demo"),Command(.9,10,a.epoch,"demo")):
            self.assertEqual(a.stage(c,10),"COMMAND_REFUSED_NO_REPLACEMENT")
        self.assertEqual(a.write(10),"NO_PENDING")

    def test_stale_and_future_command_is_not_replayed(self):
        a=ready()
        self.assertEqual(a.stage(Command(.3,11,a.epoch,"demo"),10),
                         "COMMAND_REFUSED_NO_REPLACEMENT")
        a.stage(Command(.3,10,a.epoch,"demo"),10)
        self.assertEqual(a.write(13),"COMMAND_EXPIRED")
        self.assertEqual(a.write(13),"NO_PENDING")

    def test_measurement_fault_invalidates_pending(self):
        a=ready()
        a.stage(Command(.4,10,a.epoch,"demo"),10)
        self.assertEqual(a.read(Sample(.2,11,1),11),"ERROR_STOP_REQUESTED")
        self.assertEqual(a.reason,"READ_INVALID")
        self.assertIsNone(a.measured)
        self.assertEqual(a.write(11),"NOT_AVAILABLE")
        self.assertEqual(a.receipts,[])

    def test_write_failure_and_explicit_recovery(self):
        a=ready()
        old=Command(.5,10,a.epoch,"demo")
        a.stage(old,10)
        self.assertEqual(a.write(10,paper_sink_ok=False),"ERROR_STOP_REQUESTED")
        self.assertEqual(a.reason,"WRITE_FAILED")
        self.assertEqual(a.receipts,[])
        self.assertEqual(a.activate("demo",10),"ACTIVATION_REFUSED")
        a.acknowledge_fault()
        self.assertEqual(a.activate("demo",10),"ACTIVATION_REFUSED")
        a.read(Sample(.1,11,1),11)
        self.assertEqual(a.activate("demo",11),"ACTIVE")
        self.assertEqual(a.stage(old,11),"COMMAND_REFUSED_NO_REPLACEMENT")

    def test_deactivate_and_state_timeout(self):
        a=ready()
        a.stage(Command(.4,11,a.epoch,"demo"),11)
        self.assertEqual(a.write(14),"ERROR_STOP_REQUESTED")
        self.assertEqual(a.reason,"STATE_STALE")
        self.assertIsNone(a.pending)
        b=ready()
        b.stage(Command(.2,10,b.epoch,"demo"),10)
        b.deactivate()
        self.assertEqual(b.write(10),"NOT_AVAILABLE")
        self.assertEqual(b.receipts,[])
        self.assertIsNone(b.measured)


if __name__ == "__main__":
    a=ready()
    print("SYNTHETIC ONLY:",a.state,a.stage(Command(.5,10,a.epoch,"demo"),10),a.write(11),
          "feedback still",a.measured.q,"target receipt",a.receipts[-1][1])
    unittest.main(verbosity=2)
