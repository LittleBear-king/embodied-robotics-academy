"""Run only under the FreeCAD CLI; in a fresh directory containing source/parameters.json."""
from hashlib import sha256
from math import isclose
from pathlib import Path
import json
import os

import FreeCAD as App
import Part
import Import
import Sketcher

ROOT = Path(os.environ["K020_ROOT"]).resolve()
PARAMS = ROOT/"source/parameters.json"
NATIVE = ROOT/"source/FourLegWitness.FCStd"
STEP = ROOT/"exports/FourLegWitness.step"
assert not NATIVE.exists() and not STEP.exists()
p = json.loads(PARAMS.read_text(encoding="utf-8"))
assert (p["project"], p["revision"], p["length_unit"]) == (
    "K020_SYNTHETIC_FOUR_LEG", "teach-r01", "mm")
V = App.Vector
prefix = "Leg"
doc = App.newDocument("K020Witness")
try:
    assembly = doc.addObject("App::Part", "Layout")
    body = doc.addObject("PartDesign::Body", "Chassis")
    assembly.addObject(body)
    w,d,h = p["body_mm"]
    sketch = doc.addObject("Sketcher::SketchObject", "BodyOutline")
    body.addObject(sketch)
    xy = [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]
    for i,(a,b) in enumerate(zip(xy,xy[1:]+xy[:1])):
        sketch.addGeometry(Part.LineSegment(V(*a,0),V(*b,0)),False)
        sketch.addConstraint(Sketcher.Constraint("Block",i))
    plate = body.newObject("PartDesign::Pad","BodyPad")
    plate.Profile = sketch
    plate.Length = h
    body.Tip = plate

    lx,ly,lz = p["leg_mm"]
    master=doc.addObject("Part::Box","LegMaster")
    master.Length, master.Width, master.Height = lx,ly,lz
    nodes=[]
    for tag,(x,y) in p["legs_center_xy_mm"].items():
        node=doc.addObject("App::Link",prefix+tag)
        node.setLink(master)
        assembly.addObject(node)
        node.LinkPlacement=App.Placement(V(x-lx/2,y-ly/2,-lz),App.Rotation())
        nodes.append(node)
    doc.recompute()
    assert sketch.FullyConstrained
    shapes=[body.Shape]+[node.Shape for node in nodes]
    assert all(s.isValid() and len(s.Solids)==1 for s in shapes)
    assert all(isclose(s.BoundBox.ZMax,0) and isclose(s.BoundBox.ZMin,-20) for s in shapes[1:])
    with open(PARAMS,"rb") as stream:
        fingerprint=sha256(stream.read()).hexdigest()
    assembly.addProperty("App::PropertyString","ParameterSha256","Teaching")
    assembly.ParameterSha256=fingerprint
    assembly.addProperty("App::PropertyString","TeachingStatus","Teaching")
    assembly.TeachingStatus="SYNTHETIC_LAYOUT_ONLY_NOT_FOR_MANUFACTURE"
    doc.recompute()
    doc.saveAs(str(NATIVE))
    # World-space readback from explicit shape selection; no prototype shape or hidden project objects.
    Import.export([body, *nodes], str(STEP))
finally:
    App.closeDocument(doc.Name)
print("K020 built native and STEP from synthetic parameters",flush=True)
