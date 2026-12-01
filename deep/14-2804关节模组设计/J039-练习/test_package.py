from dataclasses import replace
from fractions import Fraction as Q
import json
from pathlib import Path
import unittest
from package import RECORDS,BOXES,START,END,HALF,verify_manifest,review,overlaps_along_segment


class PackageChecks(unittest.TestCase):
    def test_four_deliverables_not_same_revision_string(self):
        self.assertEqual(verify_manifest(RECORDS),"references_align_only")
        self.assertEqual(verify_manifest(RECORDS[:-1]+(RECORDS[0],)),"missing_or_duplicate_artifact")
        self.assertEqual(verify_manifest(RECORDS[:-1]+(replace(RECORDS[-1],geometry_ref="stale"),)),
                         "mixed_or_unstated_geometry_or_datum")

    def test_local_four_artifacts_match_declared_scope(self):
        root=Path(__file__).parent/"样件包"
        self.assertEqual(len(list(root.iterdir())),4)
        asset=json.loads((root/"02-CAD中立表示.json").read_text(),parse_float=Q)
        self.assertEqual(asset["unit"],"mm")
        self.assertEqual(asset["geometry_ref"],RECORDS[1].geometry_ref)
        self.assertEqual([(o["identity"],tuple(map(Q,o["lo"])),tuple(map(Q,o["hi"])))
                          for o in asset["represented_obstacles"]],
                         [(o.name,tuple(map(Q,o.lo)),tuple(map(Q,o.hi))) for o in BOXES])
        for path in root.glob("*.md"):
            s=path.read_text()
            self.assertIn("housing-demo-R3",s)
            self.assertIn("base-A2",s)

    def test_endpoint_and_sweep_report_opposite(self):
        self.assertEqual(review(END,END,HALF,BOXES)["window"],"clear_in_represented_sweep_only")
        r=review(START,END,HALF,BOXES)
        self.assertEqual(r["window"],"blocked_witness")
        # Expanded x interval [5-0.8, 5.6+0.8] divided by stroke 10.
        self.assertEqual(r["blockers"],[("cross-path panel",(Q(".42"),Q(".64")))])

    def test_removed_needs_a_named_state_and_unknown_not_absent(self):
        r=(replace(BOXES[0],state="removed"),BOXES[1])
        self.assertEqual(review(START,END,HALF,r)["window"],"insufficient_scene")
        self.assertEqual(review(START,END,HALF,r,{"cross-path panel"})["window"],
                         "clear_in_represented_sweep_only")
        r=(replace(r[0],state="unknown"),r[1])
        self.assertEqual(review(START,END,HALF,r,{"cross-path panel"})["window"],"insufficient_scene")

    def test_closed_boundary_touch_and_zero_motion(self):
        h=(".8",".5",".5")
        self.assertEqual(overlaps_along_segment(START,END,(3,".5",-1),(4,1,1),h),
                         (Q(".22"),Q(".48")))
        self.assertIsNone(overlaps_along_segment(START,END,(3,".501",-1),(4,1,1),h))

    def test_general_diagonal_not_union_aabb(self):
        a,b=(0,0,0),(10,10,0)
        self.assertIsNone(overlaps_along_segment(a,b,(2,7,-1),(3,9,1),HALF))
        self.assertEqual(overlaps_along_segment(a,b,(4,4,-1),(5,5,1),HALF),
                         (Q(".35"),Q(".55")))

    def test_reverse_path_and_common_coordinate_translation(self):
        e=BOXES[0]
        self.assertEqual(overlaps_along_segment(END,START,e.lo,e.hi,HALF),(Q(".36"),Q(".58")))
        def offset(v):
            return tuple(Q(x)+y for x,y in zip(v,(20,-4,3)))
        self.assertEqual(overlaps_along_segment(offset(START),offset(END),offset(e.lo),offset(e.hi),HALF),
                         (Q(".42"),Q(".64")))

    def test_geometry_inputs_refuse(self):
        with self.assertRaises(ValueError):
            overlaps_along_segment(START,END,(3,1,0),(2,3,0),HALF)
        with self.assertRaises(ValueError):
            review(START,END,HALF,())
