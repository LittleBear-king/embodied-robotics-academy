import unittest
from entry import cases, classify

class TestEntry(unittest.TestCase):
    def test_fixtures(self):
        expected = {
            "complete": "CHAIN_WITNESSED",
            "archive_failed": "UNPACK_FAILED",
            "absent": "ENTRY_MISSING",
            "exec_error": "EXEC_FAILED",
            "no_exec_witness": "INCOMPLETE_CHAIN",
            "handoff_error": "HANDOFF_FAILED",
            "skipped": "INCOMPLETE_CHAIN",
            "mixed_run": "INCOMPLETE_CHAIN",
            "mixed_image": "INCOMPLETE_CHAIN",
            "reversed": "INVALID_ORDER",
        }
        self.assertEqual(set(expected), set(cases()))
        for name, case in cases().items():
            with self.subTest(name=name):
                self.assertEqual(classify(case), expected[name])
