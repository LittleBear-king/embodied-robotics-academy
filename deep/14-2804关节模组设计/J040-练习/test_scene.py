from copy import deepcopy
from fractions import Fraction as Q
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile
from audit_scene import load, extent, intersection, report, side_svg, HERE
from tempfile import TemporaryDirectory


class SceneTest(unittest.TestCase):
    def setUp(self):
        self.parts,self.allowed=load()
        self.obj={p["id"]:p for p in self.parts}
        self.out=HERE/"工件"

    def test_manual_witness_and_neighbor_faces(self):
        r=report(self.parts,self.allowed)
        self.assertIn(("Panel","Cover","volume",20,False),r)
        self.assertEqual([row for row in r if row[2]=="volume"],[("Panel","Cover","volume",20,False)])
        self.assertIn(("Base","Panel","face",0,True),r)
        self.assertIn(("Base","RotorProxy","face",0,True),r)

    def test_explosion_is_not_the_assembled_ledger(self):
        self.assertTrue(all(row[2]=="separate" for row in report(self.parts,self.allowed,True)))
        self.assertEqual(sum(p["view_offset_z"] for p in self.parts),54)
        self.assertNotEqual(report(self.parts,self.allowed),report(self.parts,self.allowed,True))

    def test_projection_does_not_establish_3d_contact(self):
        a=((0,2),(0,1),(0,2))
        b=((1,3),(2,3),(1,3))
        self.assertEqual(intersection(a,b),("separate",0))
        self.assertEqual(intersection(a,((2,3),(1,2),(0,2))),("edge_or_point",0))

    def test_common_datum_translation_invariance(self):
        c=deepcopy(self.parts)
        for p in c:
            p["origin"]=[x+s for x,s in zip(p["origin"],(18,-2,34))]
        self.assertEqual(report(c,self.allowed),report(self.parts,self.allowed))

    def test_not_released_even_for_synthetic_bounding_touch(self):
        with (self.out/"不放行记录.md").open(encoding="utf-8") as f:
            s=f.read()
        self.assertIn("20 mm³",s)
        self.assertIn("不放行",s)
        base=self.obj["Base"]
        panel=self.obj["Panel"]
        self.assertEqual(intersection(extent(base),extent(panel)),("face",Q(0)))

    def test_svg_reproducibility_and_no_path_claim(self):
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/"audit.svg"
            side_svg(self.parts,f)
            ET.parse(f)
            self.assertEqual(f.read_bytes(),(self.out/"爆炸对照.svg").read_bytes())
            self.assertIn("not a motion path",f.read_text())

    def test_native_files_and_record_match_roles_not_scope_upgrade(self):
        data=json.loads((self.out/"原生检验.json").read_text())
        self.assertEqual(data["gui_up"],0)
        for name,state,role in (("assembled",False,"as-assembled"),("exploded",True,"illustration-no-motion")):
            expect=[list(x) for x in report(self.parts,self.allowed,state)]
            self.assertEqual(data[name],expect)
            with ZipFile(self.out/(name+".FCStd")) as z:
                self.assertIsNone(z.testzip())
                node=z.read("Document.xml").decode()
                ET.fromstring(node)
                self.assertIn(role,node)
