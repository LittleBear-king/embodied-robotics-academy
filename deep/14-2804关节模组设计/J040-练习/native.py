"""Use FreeCAD native App/Part only. No GUI, no Assembly constraints or real assets."""
import argparse
import json
from pathlib import Path
import sys
import FreeCAD as App
import Part
from audit_scene import load,extent,report


def build(parts,destination,exploded):
    d=App.newDocument("J040_Exploded" if exploded else "J040_Assembled")
    d.CreatedBy="J040 paper-only example"
    d.Comment="Synthetic; no manufacturing approval; no solved Assembly constraints"
    group=d.addObject("App::Part","AuditAssembly")
    group.Label="Exploded annotation only" if exploded else "Synthetic assembled suspect pose"
    group.addProperty("App::PropertyString","GeometryReference","Audit")
    group.GeometryReference="j040-course-r1"
    group.addProperty("App::PropertyString","PoseRole","Audit")
    group.PoseRole="illustration-no-motion" if exploded else "as-assembled"
    for p in parts:
        feature=d.addObject("Part::Feature",p["id"])
        feature.Shape=Part.makeBox(*p["size"])
        x,y,z=p["origin"]
        feature.Placement.Base=App.Vector(x,y,z+(p["view_offset_z"] if exploded else 0))
        group.addObject(feature)
    d.recompute()
    d.saveAs(str(destination))
    App.closeDocument(d.Name)


def readback(parts,allowed,asset,exploded):
    d=App.openDocument(str(asset))
    group=d.getObject("AuditAssembly")
    if group.PoseRole!=("illustration-no-motion" if exploded else "as-assembled"):
        raise AssertionError("pose identity lost")
    if sorted(x.Name for x in group.Group)!=sorted(x["id"] for x in parts):
        raise AssertionError("native object hierarchy lost")
    for p in parts:
        b=d.getObject(p["id"]).Shape.BoundBox
        got=((b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax))
        if got!=extent(p,exploded):
            raise AssertionError(("different native extents",p["id"],got))
    rows=[]
    for a,b,kind,v,face_ok in report(parts,allowed,exploded):
        got=d.getObject(a).Shape.common(d.getObject(b).Shape).Volume
        if abs(got-float(v))>1e-8:
            raise AssertionError(("native interference disagreement",a,b,got,v))
        rows.append([a,b,kind,float(v),face_ok])
    App.closeDocument(d.Name)
    return rows


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest",type=Path)
    p.add_argument("--read-only",action="store_true")
    args=p.parse_args()
    if getattr(App,"GuiUp",1):
        raise SystemExit("refusing GUI runtime")
    parts,allowed=load()
    if not args.read_only:
        args.dest.mkdir(parents=True,exist_ok=True)
    result={"freecad_version":".".join(App.Version()[:3]),"gui_up":App.GuiUp}
    for name,state in (("assembled",False),("exploded",True)):
        path=(args.dest/(name+".FCStd")).resolve()
        if not args.read_only:
            if path.exists():
                raise FileExistsError("use a fresh output directory")
            build(parts,path,state)
        result[name]=readback(parts,allowed,path,state)
    print(json.dumps(result,indent=2))
