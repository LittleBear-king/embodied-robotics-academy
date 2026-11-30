"""Run in a FreeCAD 1.1.4 console. Synthetic study plate, never a print/delivery drawing."""
import math
import os
from pathlib import Path

import FreeCAD as App

OUT = Path(os.environ["K014_OUT"]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
TARGET = OUT / "K014-虚构小鸭参数板.FCStd"
PRESETS = {
    "Narrow": (84, 36, 48, 4, 5),
    "Wide": (100, 36, 64, 6, 5),
}
ALIASES = ("BodyWidth", "PlateDepth", "HolePitch", "PlateThickness", "HoleDiameter")


def setup():
    doc = App.newDocument("K014StudyPlate")
    doc.Label = "K014 虚构小鸭参数板"
    params = doc.addObject("Spreadsheet::Sheet", "Params")
    params.Label = "课堂尺寸及修订"
    for i, name in enumerate(ALIASES, 1):
        params.set(f"A{i}", name)
        params.setAlias(f"B{i}", name)
    params.set("A6", "VariantID")
    params.set("A7", "SchemaRevision")
    params.set("B7", "1")
    blank = doc.addObject("Part::Box", "PlateBlank")
    blank.Label = "以原点对称的母板"
    for prop, expression in {
        "Length": "Params.BodyWidth", "Width": "Params.PlateDepth",
        "Height": "Params.PlateThickness",
        "Placement.Base.x": "-Params.BodyWidth / 2",
        "Placement.Base.y": "-Params.PlateDepth / 2",
    }.items():
        blank.setExpression(prop, expression)
    tools = []
    for name, sign in (("LeftTool", "-"), ("RightTool", "")):
        cyl = doc.addObject("Part::Cylinder", name)
        cyl.setExpression("Radius", "Params.HoleDiameter / 2")
        cyl.setExpression("Height", "Params.PlateThickness + 2 mm")
        cyl.setExpression("Placement.Base.x", sign + "Params.HolePitch / 2")
        cyl.setExpression("Placement.Base.z", "-1 mm")
        tools.append(cyl)
    first = doc.addObject("Part::Cut", "FirstBore")
    first.Base, first.Tool = blank, tools[0]
    final = doc.addObject("Part::Cut", "StudyPlate")
    final.Label = "合成参数板 · 不用于制造"
    final.Base, final.Tool = first, tools[1]
    return doc


def apply_variant(doc, version):
    # Validate at the engineering input boundary; a CAD solid alone is not acceptance.
    width, depth, pitch, thick, bore = PRESETS[version]
    if min(width, depth, pitch, thick, bore) <= 0:
        raise ValueError("nonpositive nominal dimension")
    if min((width - pitch - bore) / 2, (depth - bore) / 2, pitch - bore) < 8:
        raise ValueError("synthetic clearance rule violated")
    for row, amount in enumerate(PRESETS[version], 1):
        doc.Params.set(f"B{row}", f"{amount} mm")
    doc.Params.set("B6", version)
    doc.recompute()


def assert_shape(doc, version):
    width, depth, pitch, thick, bore = PRESETS[version]
    shape = doc.StudyPlate.Shape
    box = shape.BoundBox
    assert not shape.isNull() and shape.isValid() and len(shape.Solids) == 1
    assert all(math.isclose(a, b, abs_tol=1e-7) for a, b in zip(
        (box.XMin, box.XMax, box.YMin, box.YMax, box.ZMin, box.ZMax),
        (-width/2, width/2, -depth/2, depth/2, 0, thick),
    ))
    assert math.isclose(shape.Volume, (width*depth-2*math.pi*(bore/2)**2)*thick)
    assert tuple(obj.Placement.Base.x for obj in (doc.LeftTool, doc.RightTool)) == (-pitch/2, pitch/2)
    assert all(not shape.isInside(App.Vector(x, 0, thick/2), 1e-7, False) for x in (-pitch/2, pitch/2))
    assert shape.isInside(App.Vector(0, 0, thick/2), 1e-7, False)
    print(f"K014 PASS {version}: {width} × {depth} × {thick}, pitch {pitch}, axis symmetric", flush=True)


def run():
    doc = setup()
    try:
        apply_variant(doc, "Narrow")
        assert_shape(doc, "Narrow")
        apply_variant(doc, "Wide")
        assert_shape(doc, "Wide")
        PRESETS["Invalid"] = (60, 36, 58, 6, 5)
        try:
            apply_variant(doc, "Invalid")
        except ValueError:
            assert_shape(doc, "Wide")
        else:
            raise AssertionError("out-of-domain variant should not have changed the document")
        apply_variant(doc, "Narrow")
        doc.recompute()
        doc.saveAs(str(TARGET))
    finally:
        App.closeDocument(doc.Name)
    reopened = App.openDocument(str(TARGET))
    try:
        assert_shape(reopened, "Narrow")
        apply_variant(reopened, "Wide")
        assert_shape(reopened, "Wide")
    finally:
        App.closeDocument(reopened.Name)
    print("K014 PASS saved Narrow; reopened and recomputed Wide in memory", flush=True)


if __name__ == "__main__":
    run()
