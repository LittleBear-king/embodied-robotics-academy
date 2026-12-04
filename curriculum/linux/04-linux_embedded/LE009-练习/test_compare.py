import unittest

from compare import build_matrix, stamp_header


class RebuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = build_matrix()

    def test_changing_only_injected_epoch_changes_embedded_artifact(self):
        a, b, _, _, _ = self.rows
        self.assertNotEqual(a["bytes"], b["bytes"])
        self.assertNotEqual(a["digest"], b["digest"])
        self.assertEqual(a["receipt"], b"joint-service 0.1.0 epoch=1700000000\n")
        self.assertEqual(b["receipt"], b"joint-service 0.1.0 epoch=1700086400\n")

    def test_restoring_original_input_reproduces_bytes(self):
        a, _, repeat, _, _ = self.rows
        self.assertEqual(a["bytes"], repeat["bytes"])
        self.assertEqual(a["digest"], repeat["digest"])
        self.assertEqual(a["receipt"], repeat["receipt"])

    def test_eliding_unneeded_epoch_preserves_identity(self):
        _, _, _, a, b = self.rows
        self.assertEqual(a["bytes"], b["bytes"])
        self.assertEqual(a["receipt"], b"joint-service 0.1.0\n")
        self.assertEqual(b["receipt"], a["receipt"])

    def test_invalid_time_is_not_replaced_by_now(self):
        for value in (-1, True, "1700000000", 2 ** 31):
            with self.subTest(value=value), self.assertRaises(ValueError):
                stamp_header(value, True)
