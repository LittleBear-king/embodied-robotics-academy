import unittest
from paths import Edge,audit,fixture,has_route

class Evidence(unittest.TestCase):
    def test_reference_is_topology_only(self):
        x=audit(fixture()['reference'])
        self.assertTrue(x['paper_paths_complete'])
        self.assertTrue(x['plate_has_optic_readout'])
        self.assertFalse(x['camera_is_actuator'])
    def test_passive_branch_cannot_fill_missing_transmission(self):
        for k in ('missing_rod','connector_is_not_a_drive'):
            x=audit(fixture()[k])
            self.assertFalse(x['left_drive_reaches_plate'])
            self.assertTrue(x['right_drive_reaches_plate'])
            self.assertFalse(x['paper_paths_complete'])
    def test_reaction_path_not_drive(self):
        x=audit(fixture()['support_missing'])
        self.assertTrue(x['yaw_drive_reaches_carrier'])
        self.assertFalse(x['plate_has_support_to_mount'])
    def test_mislabelled_sensor(self):
        self.assertFalse(audit(fixture()['mislabelled_camera'])['paper_paths_complete'])
    def test_cyclic_graph_terminates(self):
        e=[Edge('x','y','drive'),Edge('y','x','drive')]
        self.assertFalse(has_route(e,'x','z','drive'))
