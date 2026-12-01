"""Synthetic CAD provenance graph and in-memory lazy cache; no CAD tool or deployment."""
from dataclasses import dataclass, replace
import hashlib
import json
import unittest


@dataclass(frozen=True)
class Artifact:
    identity: str
    content: str
    payload: int | str


@dataclass(frozen=True)
class Rule:
    deps: tuple[str, ...]
    revision: str
    produce: object


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),
                                     allow_nan=False).encode("utf-8")).hexdigest()


RULES={
    "mapping":Rule(("axis",),"map-1",lambda d:d["axis"]),
    "kinematics":Rule(("length","axis"),"kin-1",lambda d:d["length"]*d["axis"]),
    "encoder_zero":Rule(("mapping","encoder_mount"),"zero-1",lambda d:d["mapping"]*d["encoder_mount"]),
    "tip_calibration":Rule(("kinematics","encoder_zero","marker_mount"),"tip-1",
                       lambda d:d["kinematics"]+d["marker_mount"]),
    "collision_proxy":Rule(("length",),"collision-1",lambda d:d["length"]-2),
    "inertia_proxy":Rule(("length","mass"),"inertia-1",lambda d:d["mass"]*d["length"]**2),
    "visual":Rule(("length","paint"),"visual-1",lambda d:f'{d["length"]}:{d["paint"]}'),
    "sim_bundle":Rule(("kinematics","collision_proxy","inertia_proxy","tip_calibration"),
                      "bundle-1",lambda d:digest(d)),
}
V1={"length":70,"axis":1,"encoder_mount":3,"marker_mount":5,"paint":"gray","mass":2}
LEAF=set(V1)


class Build:
    def __init__(self, inputs, cache=None, rules=None):
        if inputs.keys()!=LEAF or any(type(v) not in (int,str) for v in inputs.values()):
            raise ValueError("bad synthetic root set")
        self.inputs=dict(inputs)
        self.cache={} if cache is None else cache
        self.rules=RULES if rules is None else rules
        self.rebuilt=[]
        self.reused=[]

    def artifact(self, name, parents=()):
        if name in parents:
            raise ValueError("cycle")
        if name in self.inputs:
            v=self.inputs[name]
            return Artifact(digest(("root",name,v)),digest(v),v)
        if name not in self.rules:
            raise ValueError("unlisted dependency")
        rule=self.rules[name]
        if len(rule.deps)!=len(set(rule.deps)):
            raise ValueError("duplicate dependency")
        inputs={k:self.artifact(k,(*parents,name)) for k in rule.deps}
        key=digest((name,rule.revision,[(k,v.identity,v.content) for k,v in inputs.items()]))
        saved=self.cache.get(key)
        if saved is not None:
            if saved.identity!=key or saved.content!=digest(saved.payload):
                raise ValueError("stale/tampered content does not match cached provenance")
            self.reused.append(name)
            return saved
        value=rule.produce({k:v.payload for k,v in inputs.items()})
        a=Artifact(key,digest(value),value)
        self.cache[key]=a
        self.rebuilt.append(name)
        return a


def compare(old,new):
    return {n for n in RULES if old.artifact(n).identity!=new.artifact(n).identity}


def independent_tip_witness(build, datum_distance):
    # Separately tabulated virtual pivot-to-tip distance; not derived from the graph.
    return abs(build.artifact("kinematics").payload)==datum_distance


class Checks(unittest.TestCase):
    def test_length_closure_keeps_axis_map_and_encoder_zero(self):
        a=Build(V1)
        b=Build(V1 | {"length":74})
        self.assertEqual(compare(a,b),{"kinematics","tip_calibration","collision_proxy",
                                     "inertia_proxy","visual","sim_bundle"})
        self.assertEqual(b.artifact("kinematics").payload,74)
        self.assertTrue(independent_tip_witness(b,74))

    def test_axis_mount_visual_only_have_different_descendants(self):
        for inputs,expected in (({"axis":-1},{"mapping","kinematics","encoder_zero",
                                               "tip_calibration","sim_bundle"}),
             ({"marker_mount":7},{"tip_calibration","sim_bundle"}),
             ({"encoder_mount":6},{"encoder_zero","tip_calibration","sim_bundle"}),
             ({"paint":"amber"},{"visual"})):
            self.assertEqual(compare(Build(V1),Build(V1|inputs)),expected)

    def test_cache_laziness_reuse_and_content_guard(self):
        a=Build(V1)
        old=a.artifact("sim_bundle")
        self.assertNotIn("visual",a.rebuilt)
        b=Build(V1|{"length":74},a.cache)
        self.assertNotEqual(b.artifact("sim_bundle").identity,old.identity)
        self.assertIn("encoder_zero",b.reused)
        c=Build(V1,a.cache)
        self.assertEqual(c.artifact("sim_bundle"),old)
        self.assertEqual(c.rebuilt,[])
        a.cache[old.identity]=replace(old,payload="wrong")
        with self.assertRaisesRegex(ValueError,"stale"):
            Build(V1,a.cache).artifact("sim_bundle")

    def test_dependency_omission_can_escape_hash_and_requires_other_witness(self):
        bad=RULES | {"kinematics":Rule(("axis",),"kin-broken-1",lambda d:70*d["axis"])}
        a=Build(V1,rules=bad)
        old=a.artifact("kinematics")
        b=Build(V1|{"length":74},a.cache,bad)
        self.assertEqual(old,b.artifact("kinematics"))
        self.assertIn("kinematics",b.reused)
        self.assertFalse(independent_tip_witness(b,74))

    def test_producer_version_is_input_even_if_output_same(self):
        a=Build(V1)
        b=Build(V1,a.cache,RULES|{"mapping":replace(RULES["mapping"],revision="map-2")})
        self.assertEqual(a.artifact("mapping").content,b.artifact("mapping").content)
        self.assertNotEqual(a.artifact("mapping").identity,b.artifact("mapping").identity)
        self.assertNotEqual(a.artifact("sim_bundle").identity,b.artifact("sim_bundle").identity)

    def test_structural_negative_cases(self):
        for ds in (("missing",),("mapping",),("axis","axis")):
            a=Build(V1,rules=RULES|{"mapping":replace(RULES["mapping"],deps=ds)})
            with self.assertRaises(ValueError):
                a.artifact("sim_bundle")


if __name__=="__main__":
    print("PAPER SYNTHETIC reference length 70 -> 74:",sorted(compare(Build(V1),Build(V1|{"length":74}))))
    print("PAPER SYNTHETIC paint only:",sorted(compare(Build(V1),Build(V1|{"paint":"amber"}))))
    unittest.main(verbosity=2)
