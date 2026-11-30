"""Read-only checks of the teaching package, using only the Python standard library."""
from hashlib import sha256
from pathlib import Path
import json
import sys

ROOT = Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve()
table = {
    "parameters": ("source/parameters.json",[]),
    "native": ("source/FourLegWitness.FCStd",["parameters","generator"]),
    "step": ("exports/FourLegWitness.step",["native"]),
    "generator": ("checks/build_native.py",[]),
    "geometry_check": ("checks/review_geometry.py",[]),
    "integrity_check": ("checks/review_manifest.py",[]),
    "note": ("docs/layout.md",[]),
    "diagram": ("docs/sheet.svg",[]),
}
settings = json.loads((ROOT/"manifest.json").read_text(encoding="utf-8"))
assert settings["schema"]==1
assert settings["revision"]=="teach-r01" and settings["status"]=="SYNTHETIC_LAYOUT_ONLY"
objects = settings["objects"]
assert len(objects)==len(table) and {x["role"] for x in objects}==set(table)
for e in objects:
    filename, parents = table[e["role"]]
    assert e["path"]==filename and e["from_roles"]==parents
    path = (ROOT/filename).resolve()
    assert path.is_relative_to(ROOT) and path.is_file()
    assert sha256(path.read_bytes()).hexdigest()==e["sha256"], filename
p=json.loads((ROOT/"source/parameters.json").read_text(encoding="utf-8"))
assert p["revision"]==settings["revision"] and p["length_unit"]=="mm"
assert p["project"]==settings["project"]
assert p["body_mm"]==[80,60,4] and p["leg_mm"]==[8,6,20]
assert p["legs_center_xy_mm"]=={"FrontLeft":[32,24],"FrontRight":[32,-24],
                               "RearLeft":[-32,24],"RearRight":[-32,-24]}
print("K020 PASS roles, digest, units, lineage declarations; not geometry or authenticity")
