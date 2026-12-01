"""Inspect classroom JSON declarations only; no ROS imports, launch or robot I/O."""
import json
import sys
import unittest

TEACHING_RECIPE = r'''
{
  "fixtures": ["frozen_map", "tf_snapshot", "local_observation"],
  "nodes": {
    "planner": {"plugin_id":"demo_grid", "class":"training::Grid",
                "requires":["frozen_map","tf_snapshot"], "provides":"paper_path"},
    "controller": {"plugin_id":"demo_follow", "class":"training::Counter",
                   "requires":["paper_path","local_observation","tf_snapshot"], "provides":"paper_trace"},
    "behavior": {"plugin_id":"demo_diagnose", "class":"training::Notes",
                 "requires":["paper_trace"], "provides":"paper_review"}
  },
  "order": ["planner","controller","behavior"]
}
'''
EXTERNAL_FIXTURES = frozenset({"frozen_map", "tf_snapshot", "local_observation"})
EXPECTED = {
    "planner": ("demo_grid", "training::Grid", frozenset({"frozen_map", "tf_snapshot"}), "paper_path"),
    "controller": ("demo_follow", "training::Counter",
                   frozenset({"paper_path", "local_observation", "tf_snapshot"}), "paper_trace"),
    "behavior": ("demo_diagnose", "training::Notes", frozenset({"paper_trace"}), "paper_review"),
}


def objects_with_unique_keys(pairs):
    d = {}
    for key, val in pairs:
        if key in d:
            raise ValueError("duplicate object key")
        d[key] = val
    return d


def audit(data):
    try:
        d = json.loads(data, object_pairs_hook=objects_with_unique_keys) if isinstance(data, str) else data
    except ValueError:
        return "training-recipe-invalid-syntax", ()
    nodes, order = d["nodes"], d["order"]
    if len(set(order)) != len(order) or set(order) != set(nodes) or set(nodes) != set(EXPECTED):
        return "training-order-identity-conflict", ()
    available = set(d["fixtures"])
    unexpected = tuple(sorted(available - EXTERNAL_FIXTURES))
    if unexpected or len(available) != len(d["fixtures"]):
        return "training-fixture-identity-conflict", unexpected
    issues = []
    for name in order:
        recipe = nodes[name]
        ident, klass, requires, provides = EXPECTED[name]
        if (recipe["plugin_id"], recipe["class"]) != (ident, klass):
            issues.append((name, "wrong-training-plugin", ()))
        if set(recipe["requires"]) != requires or recipe["provides"] != provides:
            issues.append((name, "wrong-declared-interface", ()))
        missing = tuple(sorted(requires - available))
        if missing:
            issues.append((name, "dependency-not-available-yet", missing))
        if not any(r[0] == name for r in issues):
            available.add(provides)
    if issues:
        return "training-recipe-incomplete-or-conflicted", tuple(issues)
    return "training-recipe-coherent-not-launched", ()


class Test(unittest.TestCase):
    def test_valid_declaration_not_launch(self):
        self.assertEqual(audit(TEACHING_RECIPE), ("training-recipe-coherent-not-launched", ()))

    def test_alias_and_class_separate_but_wrong_class_is_real_conflict(self):
        bad = json.loads(TEACHING_RECIPE)
        bad["nodes"]["planner"]["class"] = "training::Counter"
        self.assertEqual(audit(bad)[1], (
            ("planner", "wrong-training-plugin", ()),
            ("controller", "dependency-not-available-yet", ("paper_path",)),
            ("behavior", "dependency-not-available-yet", ("paper_trace",)),
        ))

    def test_wrong_order_duplicate_and_missing_input_are_distinct(self):
        order = json.loads(TEACHING_RECIPE)
        order["order"] = ["controller", "planner", "behavior"]
        self.assertEqual(audit(order)[1][0], ("controller", "dependency-not-available-yet", ("paper_path",)))
        order["order"] = ["planner", "planner", "behavior"]
        self.assertEqual(audit(order), ("training-order-identity-conflict", ()))
        missing = json.loads(TEACHING_RECIPE)
        missing["fixtures"].remove("tf_snapshot")
        self.assertEqual(audit(missing)[1][0], ("planner", "dependency-not-available-yet", ("tf_snapshot",)))

    def test_cannot_declare_outputs_as_external_fixtures(self):
        bad = json.loads(TEACHING_RECIPE)
        bad["fixtures"].append("paper_path")
        self.assertEqual(audit(bad), ("training-fixture-identity-conflict", ("paper_path",)))

    def test_text_parser_rejects_duplicate_keys(self):
        self.assertEqual(audit('{"nodes":{}, "nodes":[]}'), ("training-recipe-invalid-syntax", ()))

    def test_declared_dependency_cannot_be_silently_removed(self):
        bad = json.loads(TEACHING_RECIPE)
        bad["nodes"]["controller"]["requires"].remove("local_observation")
        self.assertEqual(audit(bad)[1][0], ("controller", "wrong-declared-interface", ()))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        print(audit(TEACHING_RECIPE))
        altered = json.loads(TEACHING_RECIPE)
        altered["order"] = ["controller", "planner", "behavior"]
        print(audit(altered))
