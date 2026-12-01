#!/usr/bin/env python3
"""Synthetic TF ownership/graph audit. Not ROS, tf2, DDS or runtime authority discovery."""
from collections import defaultdict
from dataclasses import dataclass, replace
from math import cos, sin, isfinite, pi
import unittest


@dataclass(frozen=True)
class Contract:
    owner: str
    kind: str
    max_age_ms: int | None


@dataclass(frozen=True)
class Event:
    parent: str
    child: str
    owner: str
    kind: str
    stamp_ms: int
    epoch: str = "synthetic-1"
    pose: tuple = (0.,0.,0.,0.)  # parent-frame x,y,z (m), yaw (rad); planar fixture


LEDGER = {
    ("map","odom"): Contract("localizer","dynamic",10),
    ("odom","base_link"): Contract("odometer","dynamic",5),
    ("base_link","left_upper"): Contract("kinematics","dynamic",6),
    ("left_upper","left_lower"): Contract("kinematics","dynamic",6),
    ("base_link","right_upper"): Contract("kinematics","dynamic",6),
    ("right_upper","right_lower"): Contract("kinematics","dynamic",6),
    ("base_link","camera_mount"): Contract("calibration","static",None),
}
QUERY_MS=100


def fixture():
    poses = ((1.,0.,0.,pi/2),(2.,0.,0.,0.),(0.,.045,0.,0.),(0.,0.,-.1,0.),
             (0.,-.045,0.,0.),(0.,0.,-.1,0.),(.1,0.,.05,0.))
    return [Event(p,c,slot.owner,slot.kind,0 if slot.kind=="static" else 98,pose=pose)
            for (p,c),slot,pose in zip(LEDGER,LEDGER.values(),poses)]


def topology(edges, root, required_frames):
    parents, children = defaultdict(set), defaultdict(set)
    for p,c in edges:
        parents[c].add(p)
        children[p].add(c)
    problems = set()
    if parents[root]:
        problems.add("root-has-parent")
    if any(len(s)>1 for s in parents.values()):
        problems.add("multi-parent")

    def walk(start, trail):
        if start in trail:
            return True
        return any(walk(child,trail|{start}) for child in children[start])

    if any(walk(f,set()) for f in set(children)|set(parents)):
        problems.add("cycle")
    pending=[root]
    seen=set()
    while pending:
        f=pending.pop()
        if f not in seen:
            seen.add(f)
            pending.extend(children[f])
    if not set(required_frames)<=seen:
        problems.add("disconnected")
    return problems


def audit(events, at=QUERY_MS, epoch="synthetic-1", root="map", ledger=LEDGER):
    required_frames={f for edge in ledger for f in edge}
    problems=set()
    groups=defaultdict(list)
    for event in events:
        if event.epoch != epoch:
            problems.add("wrong-epoch")
            continue
        key=(event.parent,event.child)
        groups[key].append(event)
    problems |= topology(set(ledger),root,required_frames)
    problems |= topology(set(groups),root,required_frames)
    if set(ledger)-set(groups):
        problems.add("missing-edge")
    for key, rows in groups.items():
        spec=ledger.get(key)
        if spec is None:
            problems.add("unexpected-edge")
            continue
        owners={r.owner for r in rows}
        if len(owners)>1:
            problems.add("owner-conflict")
        if owners != {spec.owner}:
            problems.add("owner-mismatch")
        if {r.kind for r in rows} != {spec.kind}:
            problems.add("kind-mismatch")
        values=defaultdict(set)
        past=[]
        for r in rows:
            if len(r.pose)!=4 or not all(map(isfinite,r.pose)):
                problems.add("invalid-pose")
                continue
            if r.stamp_ms<=at:
                past.append(r)
            else:
                problems.add("future-stamp")
            values[None if spec.kind=="static" else r.stamp_ms].add(r.pose)
        if any(len(v)>1 for v in values.values()):
            problems.add("value-conflict")
        if spec.max_age_ms is not None and (not past or at-max(r.stamp_ms for r in past)>spec.max_age_ms):
            problems.add("stale-edge")
    return problems


def compose(a,b):
    """A<-B composed with B<-C, fixture translation and yaw only."""
    x,y,z,q=a
    dx,dy,dz,r=b
    return x+cos(q)*dx-sin(q)*dy,y+sin(q)*dx+cos(q)*dy,z+dz,q+r


class LedgerChecks(unittest.TestCase):
    def test_contract_and_fresh_graph(self):
        self.assertEqual(audit(fixture()),set())
        self.assertEqual(len({r.child for r in fixture()}),7)

    def test_second_owner_even_when_values_equal_and_wrong_single_owner(self):
        rows=fixture()
        rogue=replace(rows[1],owner="unassigned")
        self.assertEqual(audit(rows+[rogue]),{"owner-conflict","owner-mismatch"})
        self.assertEqual(audit([rows[0],rogue,*rows[2:]]),{"owner-mismatch"})

    def test_second_parent_is_not_the_same_as_second_owner(self):
        rows=fixture()
        extra=replace(rows[-1],parent="odom")
        self.assertEqual(audit(rows+[extra]),{"multi-parent","unexpected-edge"})

    def test_cycle_in_seen_graph_and_a_missing_branch(self):
        rows=fixture()
        loop=Event("left_lower","left_upper","kinematics","dynamic",98)
        self.assertIn("cycle",audit(rows+[loop]))
        self.assertEqual(audit(rows[:1]+rows[2:]),{"missing-edge","disconnected"})
        self.assertEqual(topology({("map","base_link"),("x","y"),("y","x")},
                                  "map",{"map","base_link","x","y"}),{"cycle","disconnected"})

    def test_mode_and_record_value_conflicts(self):
        rows=fixture()
        extra=replace(rows[-1],stamp_ms=20,pose=(0.,0.,0.,0.))
        self.assertEqual(audit(rows+[extra]),{"value-conflict"})
        self.assertEqual(audit(rows[:-1]+[replace(rows[-1],kind="dynamic")]),{"kind-mismatch"})
        extra=replace(rows[1],pose=(2.1,0.,0.,0.))
        self.assertEqual(audit(rows+[extra]),{"value-conflict"})
        extra=replace(extra,stamp_ms=99)
        self.assertEqual(audit(rows+[extra]),set())

    def test_query_clocks_and_owner_history_are_separate(self):
        rows=fixture()
        self.assertEqual(audit([rows[0],replace(rows[1],stamp_ms=95),*rows[2:]]),set())
        self.assertEqual(audit([rows[0],replace(rows[1],stamp_ms=94),*rows[2:]]),{"stale-edge"})
        self.assertEqual(audit([rows[0],replace(rows[1],stamp_ms=101),*rows[2:]]),{"future-stamp","stale-edge"})
        extra=replace(rows[1],owner="old_owner",epoch="synthetic-old")
        self.assertEqual(audit(rows+[extra]),{"wrong-epoch"})

    def test_invalid_root_and_nonfinite_transform_are_separate(self):
        rows=fixture()
        damaged=replace(rows[-1],pose=(float("nan"),0.,0.,0.))
        self.assertEqual(audit(rows[:-1]+[damaged]),{"invalid-pose"})
        self.assertEqual(topology({("x","map"),("map","base_link")},
                                  "map",{"map","base_link"}),{"root-has-parent"})

    def test_parent_to_child_composition_not_translation_only(self):
        rows=fixture()
        total=compose(compose(rows[0].pose,rows[1].pose),rows[-1].pose)
        for x,y in zip(total,(1.,2.1,.05,pi/2)):
            self.assertAlmostEqual(x,y)


if __name__=="__main__":
    unittest.main(verbosity=2)
