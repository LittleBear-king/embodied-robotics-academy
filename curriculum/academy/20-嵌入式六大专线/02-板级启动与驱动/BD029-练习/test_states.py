import itertools
import unittest

from states import check


def make(stage, values, mode="standalone", run="r", ready=True):
    return (run, mode, stage, "pm" if stage == "sleep" else "app", ready, *values)


class StateReview(unittest.TestCase):
    def test_table(self):
        for mode, stage, route, owner in itertools.product(
                ("standalone", "debug"), ("pre", "sleep", "post"),
                ("function", "idle", None), ("application", "none", "diagnostic", None)):
            wanted = (("idle", "diagnostic" if mode == "debug" else "none")
                      if stage == "sleep" else ("function", "application"))
            actual = (route, owner)
            expected = ("mismatch" if any(v is not None and v != w for v, w in zip(actual, wanted))
                        else "partial" if None in actual else "matches")
            self.assertEqual(dict(check("r", mode, [make(stage, actual, mode)]))[stage], expected)

    def test_permutations(self):
        rows = (make("pre", ("function", "application")), make("sleep", ("idle", "none")),
                make("post", ("function", "application")), make("post", ("idle", "none"), run="old"))
        for version in itertools.permutations(rows):
            self.assertEqual(tuple(s for _, s in check("r", "standalone", (*version, version[0]))),
                             ("matches",)*3)

    def test_competing_and_scope(self):
        primary = make("post", ("function", "application"))
        alternate = make("post", ("idle", None))
        self.assertEqual(dict(check("r", "standalone", (primary, alternate)))["post"], "conflict")
        self.assertEqual(dict(check("r", "standalone", (primary,)))["sleep"], "missing")
        self.assertEqual(dict(check("r", "standalone", (make("post", ("function", "application"), ready=False),)))["post"], "missing")
        self.assertEqual(dict(check("r", "standalone", (make("sleep", ("idle", "diagnostic"), "debug"),)))["sleep"], "missing")

    def test_roles(self):
        self.assertEqual(dict(check("r", "standalone", (("r", "standalone", "post", "pm", True,
                                                       "function", "application"),)))["post"], "missing")
        with self.assertRaises(ValueError):
            check("r", "other", [])


if __name__ == "__main__":
    unittest.main()
