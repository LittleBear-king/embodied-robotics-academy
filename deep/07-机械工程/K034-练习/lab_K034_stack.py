"""Dimension and graph witnesses for synthetic rings; never assembly instructions."""
from itertools import product
import unittest


def pair(p):
    low,high=p
    if type(low) is not int or type(high) is not int or low>high:
        raise ValueError("ordered integer paper micrometers required")
    return low,high


def plus(a,b):
    a0,a1=pair(a); b0,b1=pair(b)
    return a0+b0,a1+b1


def minus(a,b):
    a0,a1=pair(a); b0,b1=pair(b)
    return a0-b1,a1-b0


SHAFT=(20012,20022)
BORE=(20000,20010)
HOUSING=(40005,40020)
OUTER=(40000,40012)
DEPTH=(16998,17004)
CAP_INTRUSION=(980,984)
STACK_PART=(15990,15996)
SPACER=(15,19)
BAND_IN=(10320,10320)
BAND_OUT=(11800,11800)
RELIEF=(10680,10730)
SHOULDER=(11700,11730)


def overlap(face_out, relief=RELIEF, band_inner=BAND_IN, band_outer=BAND_OUT):
    o=pair(face_out); r=pair(relief)
    u=pair(band_inner); v=pair(band_outer)
    if u[1]>v[0]:
        raise ValueError("invalid paper band edge intervals")
    return min(o[0],v[0])-max(r[1],u[1]), min(o[1],v[1])-max(r[0],u[0])


def paths(graph,start,end,visited=()):
    if start in visited:
        return []
    if start==end:
        return [(*visited,start)]
    return [p for next_ in graph.get(start,()) for p in paths(graph,next_,end,(*visited,start))]


def path_check(graph, start, end):
    possibilities=paths(graph,start,end)
    crosses=[any(n=="rolling_contacts" for n in p) for p in possibilities]
    if not crosses:
        return "NO_ASSERTED_PATH"
    if all(crosses):
        return "ALL_ASSERTED_PATHS_CROSS_ROLLING_CONTACTS"
    if any(crosses):
        return "MIXED_PATHS_NEED_FORCE_SHARE_EVIDENCE"
    return "NO_ROLLING_CONTACT_IN_LISTED_PATHS_ONLY"


BOUNDARY_FORMS={
    "direct_inner":{"input":("inner",),"inner":("shaft_seat",),"shaft_seat":("support",)},
    "through_rollers":{"input":("outer",),"outer":("rolling_contacts",),
                      "rolling_contacts":("inner",),"inner":("shaft_seat",),"shaft_seat":("support",)},
    "direct_outer":{"input":("outer",),"outer":("housing_seat",),"housing_seat":("support",)},
}


class Checks(unittest.TestCase):
    def test_diameters_use_distinct_sign_meanings(self):
        self.assertEqual(minus(SHAFT,BORE),(2,22)) # positive interference
        self.assertEqual(minus(HOUSING,OUTER),(-7,20)) # positive hole clearance

    def test_stack_extreme_independent_corners(self):
        self.assertEqual(minus(DEPTH,CAP_INTRUSION),(16014,16024))
        self.assertEqual(plus(STACK_PART,SPACER),(16005,16015))
        gap=minus(minus(DEPTH,CAP_INTRUSION),plus(STACK_PART,SPACER))
        ref=[d-c-w-s for d,c,w,s in product(DEPTH,CAP_INTRUSION,STACK_PART,SPACER)]
        self.assertEqual(gap,(-1,19))
        self.assertEqual(gap,(min(ref),max(ref)))

    def test_shoulder_overlap_not_entire_face(self):
        self.assertEqual(overlap(SHOULDER),(970,1050))
        self.assertEqual(overlap((10700,10720)),(-30,40))
        self.assertEqual(overlap(SHOULDER), (min(min(o,v)-max(r,u)
         for o,r,u,v in product(SHOULDER,RELIEF,BAND_IN,BAND_OUT)),
         max(min(o,v)-max(r,u) for o,r,u,v in product(SHOULDER,RELIEF,BAND_IN,BAND_OUT))))

    def test_force_path_topology_not_capacity(self):
        self.assertEqual(path_check(BOUNDARY_FORMS["direct_inner"],"input","support"),
                         "NO_ROLLING_CONTACT_IN_LISTED_PATHS_ONLY")
        self.assertEqual(path_check(BOUNDARY_FORMS["through_rollers"],"input","support"),
                         "ALL_ASSERTED_PATHS_CROSS_ROLLING_CONTACTS")
        self.assertEqual(path_check(BOUNDARY_FORMS["direct_outer"],"input","support"),
                         "NO_ROLLING_CONTACT_IN_LISTED_PATHS_ONLY")
        mixed=dict(BOUNDARY_FORMS["through_rollers"],input=("outer","inner"))
        self.assertEqual(path_check(mixed,"input","support"),"MIXED_PATHS_NEED_FORCE_SHARE_EVIDENCE")

    def test_axial_service_paths_are_directional(self):
        plus={"ring":("cover",),"cover":("mount",),"mount":("housing",)}
        minus={"ring":("shoulder",),"shoulder":("housing",)}
        self.assertTrue(paths(plus,"ring","housing"))
        self.assertTrue(paths(minus,"ring","housing"))
        del plus["cover"]
        self.assertEqual(path_check(plus,"ring","housing"),"NO_ASSERTED_PATH")
        self.assertTrue(paths(minus,"ring","housing"))

    def test_bad_dimensions_not_good_fit(self):
        with self.assertRaises(ValueError):
            minus((4,2),(1,1))
        with self.assertRaises(ValueError):
            overlap((True,9))


if __name__=="__main__":
    print("PAPER um interference",minus(SHAFT,BORE),"housing gap",minus(HOUSING,OUTER),
          "axial gap",minus(minus(DEPTH,CAP_INTRUSION),plus(STACK_PART,SPACER)),
          "shoulder overlap",overlap(SHOULDER))
    for n,g in BOUNDARY_FORMS.items():
        print(n,path_check(g,"input","support"))
    unittest.main(verbosity=2)
