"""Exact two-dimensional motion relations for a synthetic offline geometry fixture."""
from dataclasses import dataclass
from fractions import Fraction as Q
import unittest


@dataclass(frozen=True)
class Pose:
    c: Q
    s: Q
    x: Q
    y: Q

    def __post_init__(self):
        if self.c * self.c + self.s * self.s != 1:
            raise ValueError("rotation is not in SO(2)")

    def rotate(self, point):
        x, y = point
        return self.c*x-self.s*y, self.s*x+self.c*y

    def act(self, point):
        x, y = self.rotate(point)
        return x+self.x, y+self.y

    def compose(self, inner):
        x,y=self.act((inner.x,inner.y))
        return Pose(self.c*inner.c-self.s*inner.s,
                    self.s*inner.c+self.c*inner.s,x,y)

    def inv(self):
        return Pose(self.c,-self.s,-self.c*self.x-self.s*self.y,
                    self.s*self.x-self.c*self.y)


IDENTITY = Pose(1, 0, 0, 0)
ROBOT = Pose(0, 1, 2, -1)
TARGET = Pose(1, 0, 3, 1)
GLOBAL = Pose(Q(3,5), Q(4,5), 7, -2)


def to_body(robot, world_point):
    return robot.inv().act(world_point)


def relative(robot, target):
    return robot.inv().compose(target)


def joint_change(implementation, anchor, point, changes):
    base = implementation(anchor,point)
    for i, g in enumerate(changes):
        observed = implementation(g.compose(anchor),g.act(point))
        if observed != base:
            return i, base, observed
    return None


def target_shift_relation(implementation, anchor, point, body_delta):
    dx,dy = anchor.rotate(body_delta)
    base = implementation(anchor,point)
    observed = implementation(anchor,(point[0]+dx,point[1]+dy))
    expected = tuple(x+y for x,y in zip(base,body_delta))
    return observed == expected


def wrong_inverse(robot, point):
    return robot.act(point)


def reverse_delta(robot, point):
    return tuple(-z for z in to_body(robot, point))


def stale_world_origin(robot, point):
    return robot.inv().rotate(point)


def constant(robot, point):
    return (0,0)


class Relations(unittest.TestCase):
    def test_exact_asymmetric_hand_anchor(self):
        self.assertEqual(to_body(ROBOT,(3,1)),(2,-1))
        self.assertEqual(relative(ROBOT,TARGET),Pose(0,-1,2,-1))
        self.assertEqual(relative(ROBOT,TARGET).act((1,0)),(2,-2))
        self.assertEqual(GLOBAL.act((3,1)),(8,1))
        moved=GLOBAL.compose(ROBOT)
        self.assertEqual((moved.x,moved.y),(9,-1))
        self.assertEqual((moved.c,moved.s),(Q(-4,5),Q(3,5)))

    def test_same_world_motion_preserves_relative_pose_and_point(self):
        for g in (IDENTITY, Pose(1,0,1,2), Pose(0,-1,0,0), GLOBAL, GLOBAL.inv()):
            self.assertEqual(relative(g.compose(ROBOT),g.compose(TARGET)),relative(ROBOT,TARGET))
            self.assertIsNone(joint_change(to_body,ROBOT,(3,1),(g,)))

    def test_forward_instead_of_inverse_and_missing_translation_are_detected(self):
        diff = joint_change(wrong_inverse,ROBOT,(3,1),(IDENTITY,GLOBAL))
        self.assertIsNotNone(diff)
        self.assertEqual(diff,(1,(1,2),(2,3)))
        self.assertIsNotNone(joint_change(stale_world_origin,ROBOT,(3,1),(GLOBAL,)))

    def test_constant_and_sign_mutants_survive_first_but_not_shift(self):
        for mutant in (constant,reverse_delta):
            self.assertIsNone(joint_change(mutant,ROBOT,(3,1),(GLOBAL,)))
            self.assertFalse(target_shift_relation(mutant,ROBOT,(3,1),(1,2)))
        self.assertTrue(target_shift_relation(to_body,ROBOT,(3,1),(1,2)))

    def test_bias_survives_two_relations_but_not_origin_anchor(self):
        def biased(robot,point):
            x,y=to_body(robot,point)
            return x+2,y-3
        self.assertIsNone(joint_change(biased,ROBOT,(3,1),(GLOBAL,)))
        self.assertTrue(target_shift_relation(biased,ROBOT,(3,1),(1,2)))
        self.assertEqual(to_body(ROBOT,(ROBOT.x,ROBOT.y)),(0,0))
        self.assertNotEqual(biased(ROBOT,(ROBOT.x,ROBOT.y)),(0,0))

    def test_action_on_vector_excludes_translation(self):
        v = (2,3)
        zero = GLOBAL.act((0,0))
        p = GLOBAL.act(v)
        self.assertEqual(tuple(a-b for a,b in zip(p,zero)),GLOBAL.rotate(v))
        self.assertNotEqual(GLOBAL.rotate(v),p)

    def test_moving_target_only_is_not_joint_change(self):
        self.assertNotEqual(relative(ROBOT,GLOBAL.compose(TARGET)),relative(ROBOT,TARGET))

    def test_composition_order_is_noncommuting_on_asymmetric_case(self):
        translation=Pose(1,0,1,2)
        turn=Pose(0,1,0,0)
        v=(3,2)
        self.assertEqual(turn.compose(translation).act(v),(-4,4))
        self.assertEqual(translation.compose(turn).act(v),(-1,5))

    def test_reject_unmodeled_rotation_not_normalize_silently(self):
        with self.assertRaisesRegex(ValueError,"SO"):
            Pose(1,1,0,0)

if __name__=="__main__":
    unittest.main(verbosity=2)
