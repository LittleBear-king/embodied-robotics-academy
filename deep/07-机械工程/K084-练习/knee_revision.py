"""Fictional evidence routing only, never changes a CAD design, BOM or machine."""
from collections import deque
import sys
import unittest

ROLE = {
    "drawing": "recompute or re-export",
    "fit_check": "remeasure or recalculate",
    "assembly": "verify dependent mate",
    "bom_identity": "review mapping, do not replace",
    "collision_proxy": "recompute or re-export",
    "regression": "rerun fixed paper case",
    "mesh_color": "retain in declared scope",
    "supplier_slot": "unknown binding, ask for evidence",
}
EDGES = {
    "hole_datum": ("drawing","fit_check","supplier_slot"),
    "drawing": ("assembly","bom_identity"),
    "fit_check": ("collision_proxy",),
    "collision_proxy": ("regression",),
    "assembly": ("regression",),
}
EXPECTED={"drawing","fit_check","assembly","bom_identity","collision_proxy","regression","supplier_slot"}

def review(old,new,changed,edges=EDGES):
    if old==new or changed!="hole_datum":
        return None
    queue=deque([(changed,(changed,))])
    seen={changed}
    out={}
    while queue:
        key,path=queue.popleft()
        for child in sorted(edges.get(key,())):
            if child==changed or child not in ROLE: raise ValueError("invalid paper dependency")
            if child not in seen:
                seen.add(child)
                out[child]=(ROLE[child],path+(child,))
                queue.append((child,path+(child,)))
    return out,tuple(sorted(set(ROLE)-out.keys())),False

class Tests(unittest.TestCase):
    def test_independent_hand_set(self):
        out,keep,real=review("r1","r2","hole_datum")
        self.assertEqual(set(out),EXPECTED)
        self.assertEqual(keep,("mesh_color",))
        self.assertFalse(real)
    def test_paths_are_explainable_not_jobs(self):
        out,*_=review("r1","r2","hole_datum")
        self.assertEqual(out["collision_proxy"][1],("hole_datum","fit_check","collision_proxy"))
        self.assertEqual(out["bom_identity"][0],"review mapping, do not replace")
        self.assertIn("unknown",out["supplier_slot"][0])
    def test_missing_dependency_is_a_limitation_not_no_impact(self):
        edited=dict(EDGES,fit_check=())
        out,unused,_=review("r1","r2","hole_datum",edited)
        self.assertIn("collision_proxy",unused)
        self.assertIn("regression",out)
    def test_wrong_change_or_same_version(self):
        self.assertIsNone(review("r1","r1","hole_datum"))
        self.assertIsNone(review("r1","r2","paint"))
    def test_bad_reference(self):
        with self.assertRaises(ValueError):
            review("r1","r2","hole_datum",dict(EDGES,hole_datum=("undefined",)))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        impacted,unused,physical=review("r1","r2","hole_datum")
        for key in sorted(impacted): print(key,impacted[key])
        print("not linked by the declared graph:",unused,"any real change:",physical)
    else: sys.exit("use --test or no argument")
