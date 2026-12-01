"""J079 offline integrity and explicit replay. Not authenticity or release approval."""
import hashlib
import json
import csv
import io
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

FILES = ("calibration.csv","holdout.csv","mapping.json","paper_model.xml")


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def json_bytes(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode("utf-8")


def manifest(files):
    if set(files) != set(FILES) or any(not isinstance(x,bytes) for x in files.values()):
        raise ValueError("wrong bundle file set")
    return {"format":"j079.bundle.v1","files":{k:sha(files[k]) for k in FILES},
            "entrypoint":"freeze.py", "evidence":"synthetic_only"}


def parse_points(source):
    parser = csv.reader(io.StringIO(source.decode("utf-8")))
    if next(parser,None) != ["tick","urad"]:
        raise ValueError("bad point schema")
    return [tuple(map(int,row)) for row in parser]


def replay(files, expected_manifest):
    if manifest(files) != expected_manifest:
        raise ValueError("manifest mismatch")
    m = json.loads(files["mapping.json"])
    if m != {"schema":"j079.paper-calibration.v1","kind":"synthetic_training_only",
             "channel":"paper_hinge","revision":"paper-r3","tick_unit":"tick","angle_unit":"urad",
             "reference":"paper_datum_A"}:
        raise ValueError("mapping semantic contract mismatch")
    node = ET.fromstring(files["paper_model.xml"])
    if (node.tag,node.get("name"),node.get("kind"),node.get("datum")) != (
            "joint",m["channel"],"synthetic",m["reference"]):
        raise ValueError("model datum or channel differs")
    (x0,y0),(x1,y1) = parse_points(files["calibration.csv"])
    if x0 == x1:
        raise ValueError("degenerate calibration")
    slope = Fraction(y1-y0,x1-x0)
    intercept = y0-slope*x0
    if not slope < 0:
        raise ValueError("wrong direction for paper calibration")
    holdout = parse_points(files["holdout.csv"])
    if len(holdout) != 2 or len({x for x,_ in holdout}) != 2 or {x for x,_ in holdout} & {x0,x1}:
        raise ValueError("holdout is missing or leaked")
    predicted = [slope*x+intercept for x,y in holdout]
    if predicted != [y for x,y in holdout]:
        raise ValueError("held-out replay mismatch")
    return {"revision":m["revision"],"reference":m["reference"],"slope_urad_per_tick":str(slope),
            "offset_urad":str(intercept),"holdout_urad":[int(y) for y in predicted],
            "source_hash":sha(json_bytes(expected_manifest)),"evidence":"synthetic_only"}


if __name__ == "__main__":
    directory = Path(__file__).parent
    files = {p:(directory/p).read_bytes() for p in FILES}
    expected = json.loads((directory/"manifest.json").read_bytes())
    print(json_bytes(replay(files,expected)).decode("utf-8"),end="")
