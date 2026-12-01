"""Portfolio replay, synthetic fixture only; no navigation or actual device."""
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


ROOT=Path(__file__).resolve().parent
DATA={"project_cases.json","expected.json"}
FIELDS=["case","group","map","sensor_contract","terminal_position","terminal_heading",
        "min_squared_distance","geometry","status","reason"]


def load(root):
    m=json.loads((root/"manifest.json").read_text(encoding="utf-8"))
    if m["schema"]!="p100-portfolio-toy-1" or set(m["files"])!=DATA:
        raise ValueError("wrong synthetic portfolio format")
    data={}
    for name in sorted(DATA):
        raw=(root/name).read_bytes()
        if sha256(raw).hexdigest()!=m["files"][name]:
            raise ValueError("content differs from frozen manifest")
        data[name]=json.loads(raw)
    return m,data


def split_check(m,maps,cases):
    roles=m["split"]
    assert_roles={"development","validation","calibration","known","unseen"}
    if set(roles)!=assert_roles or any(not v or len(set(v))!=len(v) for v in roles.values()):
        raise ValueError("bad evaluation roster")
    existing=set(roles["development"]) | set(roles["validation"]) | set(roles["calibration"])
    if (set(roles["unseen"]) & (existing|set(roles["known"]))
        or not set(roles["known"])<=set(roles["development"])):
        raise ValueError("declared unseen map is not isolated from development")
    if set(maps)!=set(roles["known"])|set(roles["unseen"]) or len({c["id"] for c in cases})!=len(cases):
        raise ValueError("unexpected map or duplicate case")
    if any(c["group"] not in {"known","unseen"} or c["map"] not in roles[c["group"]] for c in cases):
        raise ValueError("case crossed its fixed evaluation role")


def segment_d2(a,b,c):
    dx,dy=b[0]-a[0],b[1]-a[1]
    x,y=c[0]-a[0],c[1]-a[1]
    den=dx*dx+dy*dy
    t=min(Q(1),max(Q(0),Q(x*dx+y*dy,den))) if den else Q(0)
    return (x-t*dx)**2+(y-t*dy)**2


def review(c,m):
    lead=[c[k] for k in ("id","group","map")]
    if c["frame"]!=m["frame"] or c["units"]!="toy_u":
        reason="frame_mismatch" if c["frame"]!=m["frame"] else "units_unverified"
        return lead+["unknown",None,None,None,"unknown","unknown",reason]
    t=c["trace"]
    pos=None if not t or t[-1] is None else t[-1]==m["goal"]
    yaw=None if c["yaw"] is None else c["yaw"]%4==m["quarter_yaw"]
    distance=(min(segment_d2(a,b,q) for a,b in zip(t,t[1:]) for q in m["obstacles"])
              if len(t)>=2 and None not in t else None)
    geom="unknown" if distance is None else "collision" if distance<=Q(*c["radius"])**2 else "clear"
    if geom=="collision":
        status,reason="counterexample","continuous_overlap"
    elif pos is False or yaw is False:
        status,reason="counterexample","terminal_pose_mismatch"
    elif geom=="unknown":
        status,reason="unknown","missing_trace_sample"
    elif pos is None or yaw is None:
        status,reason="unknown","missing_terminal_pose"
    else:
        status,reason="toy_evidence_complete","all_scope_checks"
    return lead+["support",pos,yaw,str(distance) if distance is not None else None,geom,status,reason]


def execute(root=ROOT):
    m,d=load(root)
    pack=d["project_cases.json"]
    split_check(m,pack["maps"],pack["cases"])
    results=[review(c,pack["maps"][c["map"]]) for c in pack["cases"]]
    if {"fields":FIELDS,"rows":results}!=d["expected.json"]:
        raise ValueError("does not reproduce frozen independent oracle")
    summary={group:{st:sum(r[1]==group and r[8]==st for r in results)
                    for st in ("toy_evidence_complete","counterexample","unknown")}
             for group in ("known","unseen")}
    return {"fields":FIELDS,"rows":results,"summary":summary}


class Test(unittest.TestCase):
    def test_frozen_two_domain_summary(self):
        r=execute()
        self.assertEqual(r["summary"],{"known":{"toy_evidence_complete":1,"counterexample":2,"unknown":1},
                                      "unseen":{"toy_evidence_complete":1,"counterexample":1,"unknown":2}})

    def test_independent_geometry_for_known_and_unseen(self):
        self.assertEqual(segment_d2([0,0],[3,0],[1,1]),1)
        self.assertEqual(segment_d2([0,0],[1,1],[1,1]),0)
        self.assertEqual(segment_d2([0,1],[0,3],[-1,2]),1)
        rows={r[0]:r for r in execute()["rows"]}
        self.assertEqual(rows["u-contact"][6:10],["1","collision","counterexample","continuous_overlap"])

    def test_unknown_frame_or_registration_is_not_motion_failure(self):
        rows={r[0]:r for r in execute()["rows"]}
        self.assertEqual(rows["u-gap"][4:9],[True,True,None,"unknown","unknown"])
        for k in ("k-frame","u-unit"):
            self.assertEqual(rows[k][3:9],["unknown",None,None,None,"unknown","unknown"])

    def test_unseen_role_leak_is_rejected_even_if_bytes_are_valid(self):
        m, data=load(ROOT)
        p=data["project_cases.json"]
        m["split"]["calibration"].append("unseen-entry")
        with self.assertRaisesRegex(ValueError,"not isolated"):
            split_check(m,p["maps"],p["cases"])


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        print(json.dumps(execute(),indent=2))
    else:
        raise SystemExit("usage: review_bundle.py [--test]")
