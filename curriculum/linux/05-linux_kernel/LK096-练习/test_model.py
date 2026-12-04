from itertools import permutations
import unittest

from model import replay


class Ledger(unittest.TestCase):
    def test_owner_first(self):
        status, _, s = replay("IAPGDU")
        self.assertEqual(status, "prefix")
        self.assertEqual((s.owner, s.reader, s.visible, s.enabled, s.released),
                         (False, True, False, False, False))
        self.assertEqual(replay("IAPGDUQR")[0], "complete")

    def test_reader_first(self):
        s = replay("IAGPDQ")[2]
        self.assertEqual((s.owner, s.reader, s.visible, s.enabled, s.released),
                         (True, False, False, False, False))
        self.assertEqual(replay("IAGPDQUR")[0], "complete")

    def test_premature_release(self):
        status, at, s = replay("IAPGDURQ")
        self.assertEqual((status, at, s.reader, s.released), ("invalid", 7, True, False))

    def test_failure_vs_no_readiness(self):
        f = replay("F")
        a = replay("IXUR")
        u = replay("IADUR")
        self.assertEqual([r[0] for r in (f, a, u)], ["complete"] * 3)
        self.assertEqual([r[2].initialized for r in (f, a, u)], [False, True, True])
        self.assertEqual([r[2].ever_added for r in (f, a, u)], [False, False, True])
        self.assertEqual(replay("IXDUR")[:2], ("invalid", 3))

    def test_missing_record_and_wrong_scope(self):
        status, at, s = replay("IAPGDUQ")
        self.assertEqual((status, at, s.owner, s.reader, s.released),
                         ("prefix", None, False, False, False))
        for sample in ("IGAPDUQR", "IAGPDUPR", "IAPGGDUQR", "IAPGDUQRR"):
            with self.subTest(sample=sample):
                self.assertEqual(replay(sample)[0], "invalid")

    def test_exhaustive_positions(self):
        count = 0
        edges = ("IA", "AP", "AG", "PD", "GD", "DU", "DQ", "UR", "QR")
        for p in permutations("IAPGDUQR"):
            pos = dict(zip(p, range(8)))
            reference = all(pos[a] < pos[b] for a, b in edges)
            got = replay(p)[0] == "complete"
            if got != reference:
                self.fail(("".join(p), got, reference))
            count += got
        self.assertEqual(count, 4)


if __name__ == "__main__":
    unittest.main()
