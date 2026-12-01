import unittest
from interface import validate
from fixtures import URDF, CLOSURE


class PaperTreeTest(unittest.TestCase):
    def test_tree_and_nonparallel_world_axis(self):
        r = validate(URDF, CLOSURE)
        self.assertEqual(r["root"], "base")
        self.assertEqual(r["joint_axis_parent"], (-0.6,0.0,0.8))
        self.assertEqual(r["joint_origin_parent_m"], (0.002,0.003,0.004))
        self.assertEqual(r["masses_with_local_com"]["lever"], (0.01,(0.005,0.0,0.0)))
        self.assertFalse(r["closure_enforced"])

    def test_duplicate_joint_names(self):
        more = URDF.replace("</robot>", '<joint name="paper_hinge"/></robot>')
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate(more, CLOSURE)

    def test_loop_added_to_urdf(self):
        extra = '<joint name="return" type="fixed"><parent link="lever"/><child link="base"/></joint>'
        with self.assertRaisesRegex(ValueError, "one root"):
            validate(URDF.replace("</robot>", extra+"</robot>"), CLOSURE)

    def test_missing_axis_and_norm(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            validate(URDF.replace('<axis xyz="0 0.6 0.8"/>',''), CLOSURE)
        with self.assertRaisesRegex(ValueError, "nonunit"):
            validate(URDF.replace("0 0.6 0.8","0 6 8"), CLOSURE)

    def test_inertia_and_nonfinite(self):
        with self.assertRaisesRegex(ValueError, "inertial"):
            validate(URDF.replace('izz="0.0000004"','izz="0.000004"'), CLOSURE)
        with self.assertRaisesRegex(ValueError, "nonfinite"):
            validate(URDF.replace('value="0.01"','value="nan"'), CLOSURE)

    def test_do_not_promote_to_enforced_or_actuated(self):
        with self.assertRaisesRegex(ValueError, "closure"):
            validate(URDF, CLOSURE.replace(": true",": false"))
        with self.assertRaisesRegex(ValueError, "extension"):
            validate(URDF.replace("</robot>","<ros2_control/></robot>"), CLOSURE)

    def test_explicit_sign_reversal(self):
        r = validate(URDF.replace("0 0.6 0.8","0 -0.6 -0.8"), CLOSURE)
        self.assertEqual(r["joint_axis_parent"], (0.6,0.0,-0.8))


if __name__ == "__main__":
    unittest.main()
