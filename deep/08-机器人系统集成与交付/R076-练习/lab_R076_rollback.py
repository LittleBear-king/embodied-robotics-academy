"""Immutable synthetic artifact compatibility and non-rollbackable observation."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Snapshot:
    app: str
    config: str
    model: str
    data: str
    physical_observation: int


# Synthetic readers accept explicit, independent sets of artifact formats.
SUPPORT = {
    "app1": ({"cfg1"}, {"model1"}, {"data1"}),
    "app2": ({"cfg1", "cfg2"}, {"model1", "model2"}, {"data1", "data2"}),
}
ARTIFACTS = {"app", "config", "model", "data"}


def compatible(s):
    allowed = SUPPORT.get(s.app)
    return allowed is not None and all(value in a for value, a in
                                       zip((s.config, s.model, s.data), allowed))


def preview(current, choices):
    if not choices or set(choices) - ARTIFACTS:
        return current, "out-of-scope"
    candidate = replace(current, **choices)
    if not compatible(candidate):
        return current, "incompatible"
    return candidate, "paper-preview"


class Tests(unittest.TestCase):
    def setUp(self):
        self.current = Snapshot("app2", "cfg2", "model2", "data2", 8)

    def test_independent_replacement(self):
        for key, value in (("config", "cfg1"), ("model", "model1"), ("data", "data1")):
            result, status = preview(self.current, {key: value})
            self.assertEqual((result, status), (replace(self.current, **{key: value}), "paper-preview"))

    def test_application_alone_incompatible(self):
        self.assertEqual(preview(self.current, {"app": "app1"}), (self.current, "incompatible"))

    def test_data_mismatch_even_after_other_replacements(self):
        choices = {"app": "app1", "config": "cfg1", "model": "model1"}
        self.assertEqual(preview(self.current, choices), (self.current, "incompatible"))

    def test_full_artifact_match_does_not_restore_physics(self):
        document, status = preview(self.current, {"app": "app1", "config": "cfg1",
                                                  "model": "model1", "data": "data1"})
        self.assertEqual((document, status), (Snapshot("app1", "cfg1", "model1", "data1", 8),
                                              "paper-preview"))
        self.assertNotEqual(document, Snapshot("app1", "cfg1", "model1", "data1", 2))

    def test_physical_rollback_request_out_of_scope(self):
        self.assertEqual(preview(self.current, {"config": "cfg1", "physical_observation": 2}),
                         (self.current, "out-of-scope"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
