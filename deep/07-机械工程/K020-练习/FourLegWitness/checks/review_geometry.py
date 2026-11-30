"""Independent FreeCAD CLI readback; no native recompute/write or device use."""
from hashlib import sha256
from math import isclose
from pathlib import Path
import os

import FreeCAD as App
import Part

ROOT=Path(os.environ["K020_ROOT"]).resolve()
source=ROOT/"source/FourLegWitness.FCStd"
doc=App.openDocument(str(source))
try:
    assert doc.Layout.TeachingStatus=="SYNTHETIC_LAYOUT_ONLY_NOT_FOR_MANUFACTURE"
    assert doc.Layout.ParameterSha256==sha256((ROOT/"source/parameters.json").read_bytes()).hexdigest()
    assert doc.BodyOutline.FullyConstrained
    expected={
        "Chassis":(-40,-30,0,40,30,4),
        "LegFrontLeft":(28,21,-20,36,27,0),
        "LegFrontRight":(28,-27,-20,36,-21,0),
        "LegRearLeft":(-36,21,-20,-28,27,0),
        "LegRearRight":(-36,-27,-20,-28,-21,0),
    }
    def limits(shape):
        a=shape.BoundBox
        return tuple(round(v,7) for v in (a.XMin,a.YMin,a.ZMin,a.XMax,a.YMax,a.ZMax))
    assert {o.Name for o in doc.Layout.Group}==set(expected)
    for n,b in expected.items():
        obj=doc.getObject(n)
        assert obj.Shape.isValid() and limits(obj.Shape)==b
        if n!="Chassis":
            assert obj.TypeId=="App::Link" and obj.LinkedObject.Name=="LegMaster"
    x=Part.Shape()
    x.read(str(ROOT/"exports/FourLegWitness.step"))
    assert x.isValid() and len(x.Solids)==5
    assert sorted(limits(s) for s in x.Solids)==sorted(expected.values())
    assert limits(x)==(-40,-30,-20,40,30,4)
    assert isclose(x.Volume,23040,abs_tol=1e-7)
finally:
    App.closeDocument(doc.Name)
print("K020 PASS independent native and STEP readback; four named instances",flush=True)
