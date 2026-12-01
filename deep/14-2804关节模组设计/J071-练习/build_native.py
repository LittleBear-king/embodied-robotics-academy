"""Headless native and STEP roundtrip of original synthetic solids, no real CAD."""
import argparse
import json
from math import pi
from pathlib import Path
import FreeCAD as App
import Part
from expected import ANCHOR, AXIS, FORWARD, ROLES, orient


def make(root):
    if any(root.iterdir()):
        raise FileExistsError("select a new empty synthetic destination")
    d=App.newDocument("J071Paper")
    d.Comment="Course-only solids; no installed joint, no solved mates, no real project."
    fixed=d.addObject("App::Part","Ground")
    moving=d.addObject("App::Part","Moving")
    v=App.Vector
    rs={
        "base":Part.makeBox(16,8,3,v(-6,-2,-3)),
        "pin":Part.makeCylinder(1.5,8,v(*ANCHOR),v(*AXIS)),
        "cap":Part.makeCylinder(2,1,v(*ANCHOR)+8*v(*AXIS),v(*AXIS)),
    }
    for k,shape in rs.items():
        obj=d.addObject("Part::Feature","Paper_"+k)
        obj.Shape=shape
        (fixed if k == "base" else moving).addObject(obj)
        shape.exportStep(str(root/(k+".step")))
    d.recompute()
    d.saveAs(str(root/"刚体示意.FCStd"))
    App.closeDocument(d.Name)


def inspect(root):
    v=App.Vector
    d=App.openDocument(str(root/"刚体示意.FCStd"))
    groups={name: sorted(k.Name for k in d.getObject(name).Group) for name in ("Ground","Moving")}
    if groups != {"Ground":["Paper_base"],"Moving":["Paper_cap","Paper_pin"]}:
        raise AssertionError("native grouping changed")
    App.closeDocument(d.Name)
    expected_volumes={"base":384,"pin":18*pi,"cap":4*pi}
    volumes={}
    for k,expected in expected_volumes.items():
        shape=Part.read(str(root/(k+".step")))
        if len(shape.Solids)!=1 or abs(shape.Volume-expected)>1e-7:
            raise AssertionError("STEP did not preserve expected independent volume")
        volumes[k]=round(shape.Volume,8)
        if k=="pin":
            cylinders=[face.Surface for face in shape.Faces if isinstance(face.Surface,Part.Cylinder)]
            if len(cylinders)!=1:
                raise AssertionError("cannot isolate single paper cylinder")
            surface=cylinders[0]
            raw=surface.Axis
            p=surface.Center
            witness_delta=tuple(v(*FORWARD)-v(*ANCHOR))
            axis=orient(tuple(raw),witness_delta)
            unit=v(*axis)
            projected=p+unit*unit.dot(v(*ANCHOR)-p)
            if (projected-v(*ANCHOR)).Length>1e-8 or (unit-v(*AXIS)).Length>1e-8:
                raise AssertionError("geometric line or sign fails independent reference")
            point=[round(x,9) for x in projected]
    return {"gui_up":int(App.GuiUp),"freecad_version":".".join(App.Version()[:3]),
            "units":"millimetres in synthetic CAD; axis direction unitless",
            "native_groups":groups,"step_roles_declared_separately":ROLES,
            "axis_point_mm":point,"axis_unit":[round(x,9) for x in axis],
            "volumes_mm3":volumes,"joint_proof":"not evaluated; grouping and positive sign are paper declarations"}


if __name__ == '__main__':
    if App.GuiUp:
        raise SystemExit("No graphical runtime accepted")
    p=argparse.ArgumentParser()
    p.add_argument("destination",type=Path)
    p.add_argument("--read-only",action="store_true")
    a=p.parse_args()
    dst=a.destination.resolve()
    if not a.read_only:
        dst.mkdir(exist_ok=True,parents=True)
        make(dst)
    print(json.dumps(inspect(dst),ensure_ascii=False,sort_keys=True,indent=2))
