#!/usr/bin/env python3
"""Offline checks of original fixtures, not a URDF parser or an xacro processor."""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from math import cos, sin, isclose, isfinite
from xml.etree import ElementTree as ET
import unittest

ROOT=Path(__file__).resolve().parent/"duck_synthetic_description"
DATA=json.loads((ROOT/"assets.json").read_text())
TAG="{http://www.ros.org/wiki/xacro}"


def vec(text):
    values = tuple(map(float,text.split()))
    if len(values)!=3 or not all(map(isfinite,values)):
        raise ValueError("expected a finite vector")
    return values


def graph(robot):
    names=[node.attrib["name"] for node in robot.findall("link")]
    joints=robot.findall("joint")
    joint_names=[node.attrib["name"] for node in joints]
    if len(names)!=len(set(names)) or len(joint_names)!=len(set(joint_names)):
        raise ValueError("duplicate names")
    incoming={}
    for j in joints:
        p,c=(j.find(k).attrib["link"] for k in ("parent","child"))
        if p not in names or c not in names or c in incoming:
            raise ValueError("unknown link or multiple incoming edges")
        incoming[c]=p
    for start in names:
        seen=set()
        while start in incoming:
            if start in seen:
                raise ValueError("cycle")
            seen.add(start)
            start=incoming[start]
    if set(names)-incoming.keys()!={"base_link"}:
        raise ValueError("not one tree rooted at base_link")
    return incoming


def local_mesh(uri):
    scheme=f"package://{DATA['asset_package_name']}/"
    if not uri.startswith(scheme):
        raise ValueError("unexpected fixture package")
    relative=PurePosixPath(uri[len(scheme):])
    if relative.is_absolute() or ".." in relative.parts or relative.as_posix()!=DATA["mesh"]["path"]:
        raise ValueError("unapproved fixture path")
    return ROOT/relative


def extent(obj):
    vertices=[vec(line[2:]) for line in obj.read_text().splitlines() if line.startswith("v ")]
    return tuple(max(c)-min(c) for c in zip(*vertices))


class AssetChecks(unittest.TestCase):
    def rows(self):
        for relative,config in DATA["parameters"].items():
            yield ET.parse(ROOT/relative).getroot(),config

    def test_manifest_digest_and_geometry_source(self):
        self.assertEqual(DATA["mesh"]["unit"],"mm")
        for path,digest in DATA["sha256"].items():
            self.assertEqual(sha256((ROOT/path).read_bytes()).hexdigest(),digest)
        source_extent=extent(ROOT/DATA["mesh"]["path"])
        self.assertEqual(source_extent,tuple(DATA["mesh"]["raw_extent"]))
        self.assertEqual(source_extent,(20.,12.,100.))

    def test_xacro_source_is_only_structurally_checked(self):
        root=ET.parse(ROOT/"models/duck_pair.urdf.xacro").getroot()
        defaults={a.get("name"):float(a.get("default")) for a in root.findall(TAG+"arg")}
        self.assertEqual(defaults,{"hip_offset":.045,"upper_length":.1})
        self.assertEqual(len(root.findall(TAG+"macro")),1)
        sides={node.get("side"):node.get("sign") for node in root.findall(TAG+"leg")}
        self.assertEqual(sides,{"left":"1","right":"-1"})

    def test_frozen_tree_and_joint_kinematic_contract(self):
        for robot,config in self.rows():
            self.assertEqual(graph(robot),{"left_upper":"base_link","left_lower":"left_upper",
                                           "right_upper":"base_link","right_lower":"right_upper"})
            self.assertFalse(any(node.tag.startswith(TAG) for node in robot.iter()))
            joints={j.get("name"):j for j in robot.findall("joint")}
            for side,sign in (("left",1),("right",-1)):
                for joint_kind,origin,range_,effort in (
                    ("hip",(0,sign*config["hip_offset_m"],0),(-.7,.7),1.0),
                    ("knee",(0,0,-config["upper_length_m"]),(-.2,1.1),.8)):
                    joint=joints[f"{side}_{joint_kind}_pitch"]
                    self.assertEqual(joint.get("type"),"revolute")
                    self.assertEqual(vec(joint.find("origin").get("xyz")),origin)
                    self.assertEqual(vec(joint.find("origin").get("rpy")),(0,0,0))
                    self.assertEqual(vec(joint.find("axis").get("xyz")),(0,1,0))
                    lim=joint.find("limit")
                    self.assertEqual((float(lim.get("lower")),float(lim.get("upper"))),range_)
                    self.assertEqual((float(lim.get("effort")),float(lim.get("velocity"))),(effort,4))

    def test_mesh_scale_and_collision_share_deliberate_envelope(self):
        for robot,config in self.rows():
            for upper in robot.findall("./link"):
                if not upper.get("name").endswith("_upper"):
                    continue
                shape=upper.find("visual/geometry/mesh")
                observed=tuple(u*s for u,s in zip(extent(local_mesh(shape.get("filename"))),vec(shape.get("scale"))))
                collision=vec(upper.find("collision/geometry/box").get("size"))
                self.assertTrue(all(isclose(x,y,rel_tol=1e-12) for x,y in zip(observed,collision)))
                length=config["upper_length_m"]
                self.assertEqual(collision,(.02,.012,length))
                for key in ("visual","collision","inertial"):
                    self.assertEqual(vec(upper.find(key+"/origin").get("xyz")),(0,0,-length/2))

    def test_mass_and_box_inertias_recomputed(self):
        for robot,config in self.rows():
            links=robot.findall("./link")
            self.assertTrue(isclose(sum(float(u.find("inertial/mass").get("value")) for u in links),.90))
            for link in links:
                x,y,z=vec(link.find("collision/geometry/box").get("size"))
                m=float(link.find("inertial/mass").get("value"))
                row=link.find("inertial/inertia")
                values=tuple(float(row.get(k)) for k in ("ixx","iyy","izz"))
                want=(m*(y*y+z*z)/12,m*(x*x+z*z)/12,m*(x*x+y*y)/12)
                self.assertTrue(all(isclose(a,b,rel_tol=1e-6,abs_tol=5e-13) for a,b in zip(values,want)))
                self.assertTrue(all(x>0 and x<sum(values)-x for x in values))
                self.assertEqual(tuple(float(row.get(k)) for k in ("ixy","ixz","iyz")),(0,0,0))

    def test_signed_pitch_motion_witness_for_aligned_fixture(self):
        # Only for this fixture with zero origin RPY and aligned pitch axes.
        theta, knee_angle = .20, -.15
        for robot,config in self.rows():
            joint_map={j.get("name"):j for j in robot.findall("joint")}
            toes=[]
            for side in ("left","right"):
                hip,knee=(joint_map[f"{side}_{kind}_pitch"] for kind in ("hip","knee"))
                hip_y=vec(hip.find("origin").get("xyz"))[1]
                upper_z=vec(knee.find("origin").get("xyz"))[2]
                lower_z=-vec(robot.find(f"./link[@name='{side}_lower']/collision/geometry/box").get("size"))[2]
                h=theta*vec(hip.find("axis").get("xyz"))[1]
                k=knee_angle*vec(knee.find("axis").get("xyz"))[1]
                toes.append((upper_z*sin(h)+lower_z*sin(h+k),hip_y,
                             upper_z*cos(h)+lower_z*cos(h+k)))
            left,right=toes
            self.assertEqual(left,(right[0],-right[1],right[2]))
            self.assertLess(left[0],0)
            self.assertGreater(left[2],-config["upper_length_m"]-.08)

    def test_in_memory_negative_witnesses(self):
        robot,_=next(self.rows())
        robot.find("./joint/parent").set("link","left_lower")
        with self.assertRaisesRegex(ValueError,"cycle"):
            graph(robot)
        robot,_=next(self.rows())
        robot.findall("joint")[1].find("child").set("link","left_upper")
        with self.assertRaisesRegex(ValueError,"multiple"):
            graph(robot)
        with self.assertRaisesRegex(ValueError,"unapproved"):
            local_mesh(f"package://{DATA['asset_package_name']}/../outside.obj")


if __name__=="__main__":
    unittest.main(verbosity=2)
