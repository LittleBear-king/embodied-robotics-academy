"""Rerun the bundled toy evidence; only reads its adjacent fixed files."""
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

HERE=Path(__file__).resolve().parent
FILES={"fixtures.json","oracle.json"}


def load(root):
    meta=json.loads((root/"manifest.json").read_text(encoding="utf-8"))
    if meta["schema"]!="p099-synthetic-1" or set(meta["files"])!=FILES:
        raise ValueError("unsupported teaching bundle manifest")
    loaded={}
    for name in sorted(FILES):
        raw=(root/name).read_bytes()
        if sha256(raw).hexdigest()!=meta["files"][name]:
            raise ValueError(f"bundle byte mismatch: {name}")
        loaded[name]=json.loads(raw)
    return loaded


def squared_segment(a,b,q):
    dx,dy=b[0]-a[0],b[1]-a[1]
    qx,qy=q[0]-a[0],q[1]-a[1]
    dd=dx*dx+dy*dy
    t=max(Q(0),min(Q(1),Q(qx*dx+qy*dy,dd))) if dd else Q(0)
    return (qx-t*dx)**2+(qy-t*dy)**2


def review(c):
    points=c["points"]
    if len(points)<2 or not points[-1]:
        raise ValueError("no terminal point for this teaching schema")
    last=points[-1]==c["goal"]
    if None in points:
        distance=None
        geometry="unknown"
    else:
        distance=min(squared_segment(a,b,c["obstacle"]) for a,b in zip(points,points[1:]))
        geometry="collision" if distance<=Q(*c["radius"])**2 else "clear"
    return {"id":c["id"],"last_position_matches":last,
            "least_squared_distance":str(distance) if distance is not None else None,
            "geometry":geometry,
            "outcome":"counterexample" if not last or geometry=="collision" else
            "unknown" if geometry=="unknown" else "toy_supported"}


def verify(root=HERE):
    batch=load(root)
    cases=batch["fixtures.json"]["cases"]
    if len({c["id"] for c in cases})!=len(cases):
        raise ValueError("repeated case identity")
    found=[review(c) for c in cases]
    if found!=batch["oracle.json"]:
        raise ValueError("does not reproduce independent expected evidence")
    return found


class Test(unittest.TestCase):
    def test_segment_interior_oracle(self):
        self.assertEqual(squared_segment([0,0],[2,0],[1,0]),0)
        self.assertEqual(squared_segment([0,0],[2,0],[1,1]),1)

    def test_all_four_known_outcomes(self):
        rows=verify()
        self.assertEqual(tuple(r["outcome"] for r in rows),
                         ("toy_supported","counterexample","unknown","counterexample"))
        self.assertTrue(rows[2]["last_position_matches"])
        self.assertIsNone(rows[2]["least_squared_distance"])

    def test_copy_with_differing_content_is_detected(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in sorted(FILES|{"manifest.json"}):
                (root/name).write_bytes((HERE/name).read_bytes())
            self.assertEqual(verify(root),verify())
            with (root/"fixtures.json").open("ab") as fp:
                fp.write(b"\n")
            with self.assertRaisesRegex(ValueError,"bundle byte mismatch"):
                verify(root)

    def test_consistent_checksums_do_not_prove_the_result(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in sorted(FILES|{"manifest.json"}):
                (root/name).write_bytes((HERE/name).read_bytes())
            p=root/"oracle.json"
            p.write_text("[]",encoding="utf-8")
            meta=json.loads((root/"manifest.json").read_text(encoding="utf-8"))
            meta["files"]["oracle.json"]=sha256(p.read_bytes()).hexdigest()
            (root/"manifest.json").write_text(json.dumps(meta),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"independent expected evidence"):
                verify(root)


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        print(json.dumps(verify(),indent=2))
    else:
        raise SystemExit("usage: replay_bundle.py [--test]")
