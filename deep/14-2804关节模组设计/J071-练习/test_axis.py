import json
from math import pi
from pathlib import Path
from unittest import TestCase
from expected import ANCHOR, AXIS, orient

HERE=Path(__file__).parent


class AxisTest(TestCase):
    def test_native_archive_artifact_and_limitations(self):
        r=json.loads((HERE/"原生读回.json").read_text())
        self.assertEqual(r["gui_up"],0)
        self.assertEqual(r["axis_point_mm"],list(ANCHOR))
        self.assertEqual(r["axis_unit"],list(AXIS))
        self.assertIn("not evaluated",r["joint_proof"])
        self.assertEqual(r["native_groups"]["Moving"],["Paper_cap","Paper_pin"])
        self.assertTrue(all((HERE/"工件"/name).stat().st_size>100
                            for name in ("刚体示意.FCStd","base.step","pin.step","cap.step")))

    def test_reverse_kernel_axis_is_same_witnessed_direction(self):
        self.assertEqual(orient((0,-3,-4),(0,3,4)),AXIS)

    def test_orthogonal_witness_or_bad_axis_cannot_set_sign(self):
        for a,w in (((0,0,0),(0,3,4)), (AXIS,(1,0,0))):
            with self.assertRaises(ValueError):
                orient(a,w)

    def test_reported_volume_against_independent_geometry(self):
        r=json.loads((HERE/"原生读回.json").read_text())
        for name, value in (("base",16*8*3),("pin",pi*1.5**2*8),("cap",pi*2**2)):
            self.assertAlmostEqual(r["volumes_mm3"][name],value,places=7)

    def test_geometric_witness_unit_and_collinearity(self):
        for a,b in zip(orient((0,3,4),(0,3,4)),AXIS):
            self.assertAlmostEqual(a,b)

    def test_handoff_table_geometric_fields_are_not_ambient_assumptions(self):
        import csv
        with (HERE/"刚体轴向交接表.csv").open() as f:
            rows = list(csv.DictReader(f))
        a, b, c = rows
        self.assertEqual([r["artifact"] for r in rows], ["base.step","pin.step","cap.step"])
        self.assertEqual([r["role"] for r in rows], ["fixed_reference","rigid_output","rigid_output"])
        self.assertEqual(tuple(float(b[f"anchor_{k}_mm"]) for k in "xyz"), ANCHOR)
        self.assertEqual(tuple(float(b[f"axis_{k}"]) for k in "xyz"), AXIS)
        self.assertFalse(a["anchor_x_mm"] or c["anchor_x_mm"])
        self.assertIn("unverified", b.keys())
