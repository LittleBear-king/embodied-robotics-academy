"""Optional no-GUI read of the earlier J071 synthetic STEP, no save or export."""
import sys
import json
import FreeCAD as App
import Part


def probe(filename):
    s=Part.read(filename)
    surfaces=[f.Surface for f in s.Faces if isinstance(f.Surface,Part.Cylinder)]
    if len(surfaces)!=1:
        raise ValueError("expected one analytical cylinder")
    c,=surfaces
    xyz=lambda p:[p.x,p.y,p.z]
    return {"axis_point_mm":xyz(c.Center),"axis_unit":xyz(c.Axis),
            "radius_mm":c.Radius,"volume_mm3":s.Volume,
            "evidence":"native_step_read_only","freecad_version":".".join(App.Version()[:3]),"gui_up":App.GuiUp}


if __name__=="__main__":
    print("RESULT",json.dumps(probe(sys.argv[1]),sort_keys=True))
