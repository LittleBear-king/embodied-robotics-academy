"""In-memory paper migration and rollback discriminators. No live writes."""
from dataclasses import dataclass, replace
import unittest
import sys

@dataclass(frozen=True)
class Legacy:
    profile: str
    level: int

@dataclass(frozen=True)
class Current:
    profile: str
    level: int
    note: str | None
    generation: int

OLD=Legacy("paper-a",2)
PAPER_BEHAVIOR=("mode:paper-a","input:probe","result:two")

def migrate(old):
    if not isinstance(old,Legacy) or not old.profile or not 0<=old.level<=4:
        raise ValueError("undescribed legacy state")
    return Current(old.profile,old.level,None,2)

def projected(payload, reader):
    if reader=="old" and isinstance(payload,Legacy):
        return payload.profile,payload.level
    if reader=="new" and isinstance(payload,(Legacy,Current)):
        return payload.profile,payload.level
    raise ValueError("unsupported reader/payload pairing")

def downgrade(current):
    if (not isinstance(current,Current) or current.generation!=2 or current.note is not None
            or not current.profile or not 0<=current.level<=4):
        raise ValueError("no proven lossless paper downgrade")
    return Legacy(current.profile,current.level)

def verify_rollback(old_snapshot,observed,reader,observed_behavior=None):
    if type(observed) is not Legacy or reader!="old":
        return "runtime or state shape not restored"
    if observed!=old_snapshot:
        return "state value not restored"
    if observed_behavior is None:
        return "behavior evidence missing"
    if observed_behavior!=PAPER_BEHAVIOR:
        return "independent behavior disagrees"
    return "synthetic restoration candidate only"

class Checks(unittest.TestCase):
    def test_preserve_independent_shared_semantics(self):
        new=migrate(OLD)
        self.assertEqual(new,Current("paper-a",2,None,2))
        self.assertEqual(projected(OLD,"old"),("paper-a",2))
        self.assertEqual(projected(OLD,"new"),("paper-a",2))
        self.assertEqual(projected(new,"new"),("paper-a",2))
        with self.assertRaises(ValueError): projected(new,"old")
    def test_lossless_subset_distinct_from_lossy(self):
        self.assertEqual(downgrade(migrate(OLD)),OLD)
        with self.assertRaises(ValueError): downgrade(replace(migrate(OLD),note="new-only"))
        with self.assertRaises(ValueError): downgrade(replace(migrate(OLD),generation=3))
    def test_old_program_name_not_restored_state(self):
        self.assertEqual(verify_rollback(OLD,migrate(OLD),"old"),
                         "runtime or state shape not restored")
        self.assertEqual(verify_rollback(OLD,Legacy("paper-a",3),"old"),
                         "state value not restored")
    def test_independent_snapshot_distinguishes_round_trip_and_rollback(self):
        original=OLD
        current=replace(migrate(original),level=3)
        down=downgrade(current)
        self.assertNotEqual(down,original)
        self.assertEqual(verify_rollback(original,down,"old"),"state value not restored")
        self.assertEqual(verify_rollback(original,original,"old",PAPER_BEHAVIOR),
                         "synthetic restoration candidate only")
    def test_restored_state_does_not_guarantee_actual_observation(self):
        self.assertEqual(verify_rollback(OLD,OLD,"old"),"behavior evidence missing")
        self.assertEqual(verify_rollback(OLD,OLD,"old",("different",)),
                         "independent behavior disagrees")

    def test_invalid_source(self):
        with self.assertRaises(ValueError): migrate(Legacy("",2))
        with self.assertRaises(ValueError): migrate(Legacy("paper-a",5))
        with self.assertRaises(ValueError): migrate(migrate(OLD))
        with self.assertRaises(ValueError): downgrade(replace(migrate(OLD),level=8))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        new=migrate(OLD)
        print("old/new projections",projected(OLD,"old"),projected(OLD,"new"),projected(new,"new"))
        print("runtime only",verify_rollback(OLD,new,"old"))
        print("snapshot without trace",verify_rollback(OLD,OLD,"old"))
        print("snapshot with paper trace",verify_rollback(OLD,OLD,"old",PAPER_BEHAVIOR))
        print("paper only; no actual state change")
    else: sys.exit("use --test or no argument")
