"""Independent documentary change review in a toy dataset. No real test approval."""
import sys
import unittest

OLD = {
    "scale": "ticks-v1", "schema": "schema-v1", "run": "r1",
    "event": "command", "timebase": "shared", "window": "w1",
    "scene": "toy-a", "label": "preliminary",
}
PROPOSED = dict(OLD, event="acceptance", window="w2", label="review", scene="toy-b")
CLAIMS = {
    "scale-record": ("scale",),
    "raw-replay": ("schema", "run"),
    "elapsed-result": ("event", "timebase", "window"),
    "scene-result": ("scene", "window"),
}

def review(required, old, new, available):
    if any(not old.get(key) or not new.get(key) for key in required):
        return "unresolved definition"
    changes = {k for k in required if old[k] != new[k]}
    if not changes:
        return "inherit scoped fact"
    if changes <= available:
        return "recompute from named inputs"
    return "old result not applicable; evidence missing"

class Test(unittest.TestCase):
    def test_fixed_document_case(self):
        want = ["inherit scoped fact", "inherit scoped fact",
                "recompute from named inputs", "old result not applicable; evidence missing"]
        self.assertEqual([review(deps, OLD, PROPOSED, {"event","window"}) for deps in CLAIMS.values()],want)
    def test_one_missing_field_does_not_disappear(self):
        lacks_time = dict(PROPOSED, timebase=None)
        self.assertEqual(review(CLAIMS["elapsed-result"],OLD,lacks_time,{"event","window"}),
                         "unresolved definition")
    def test_unrelated_display_edit(self):
        for deps in CLAIMS.values():
            self.assertEqual(review(deps,OLD,dict(OLD,label="different"),set()),"inherit scoped fact")
    def test_controlled_change_with_and_without_input(self):
        deps=CLAIMS["elapsed-result"]
        new=dict(OLD,event="acceptance")
        self.assertEqual(review(deps,OLD,new,{"event"}),"recompute from named inputs")
        self.assertEqual(review(deps,OLD,new,set()),"old result not applicable; evidence missing")
    def test_raw_does_not_imply_scene(self):
        self.assertEqual(review(CLAIMS["scene-result"], OLD, PROPOSED, {"schema","run","window"}),
                         "old result not applicable; evidence missing")

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for key,deps in CLAIMS.items(): print(key, review(deps,OLD,PROPOSED,{"event","window"}))
        print("Paper review only: no new result has been measured or approved.")
    else: sys.exit("use --test or no argument")
