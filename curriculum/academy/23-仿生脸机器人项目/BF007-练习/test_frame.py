import unittest
from fractions import Fraction as F
from frame import project, unmirror, camera, experiment

class Coordinates(unittest.TestCase):
    def test_body_to_optical_axes(self):
        self.assertEqual(camera((0,F(1,10),F(1,2))),(F(1,10),0,2))
    def test_asymmetric_fixed_markers(self):
        self.assertEqual(experiment()['observations']['A'],{'robot':'robot_left','raw':(340,240),'mirror':(300,240)})
        self.assertEqual(experiment()['observations']['B'],{'robot':'robot_right','raw':(280,240),'mirror':(360,240)})
    def test_up_is_top(self):
        self.assertEqual(project((0,0,F(3,5))),(320,220))
    def test_reflection_is_not_a_rotation(self):
        self.assertEqual(experiment()['rigid_det'],1)
        self.assertEqual(experiment()['display_inverse_sign'],-1)
    def test_mirror_is_an_involution_but_not_relabel(self):
        for sample in experiment()['observations'].values():
            self.assertEqual(unmirror(sample['mirror'][0]),sample['raw'][0])
    def test_no_valid_behind_camera(self):
        with self.assertRaises(ValueError): project((3,0,0))
