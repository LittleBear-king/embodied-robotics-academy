import unittest
import json
from fixtures import FILES, MANIFEST
from freeze import manifest, replay, json_bytes, sha


class FreezeTest(unittest.TestCase):
    def test_deterministic_and_independent_paper_reference(self):
        p = replay(FILES,MANIFEST)
        self.assertEqual(p["slope_urad_per_tick"],"-250")
        self.assertEqual(p["offset_urad"],"250000")
        self.assertEqual(p["holdout_urad"],[50000,-25000])
        self.assertEqual(p["source_hash"],sha(json_bytes(MANIFEST)))
        self.assertEqual(json_bytes(p),json_bytes(replay(dict(reversed(list(FILES.items()))),MANIFEST)))

    def test_changed_byte_and_extra_file(self):
        with self.assertRaisesRegex(ValueError,"manifest mismatch"):
            replay(dict(FILES, **{"calibration.csv":FILES["calibration.csv"]+b"\n"}),MANIFEST)
        with self.assertRaisesRegex(ValueError,"file set"):
            replay(dict(FILES,**{"new.csv":b"y"}),MANIFEST)

    def test_rehashed_wrong_unit_is_still_not_semantic_pass(self):
        p = dict(FILES,**{"mapping.json":FILES["mapping.json"].replace(b'urad',b'rad')})
        with self.assertRaisesRegex(ValueError,"semantic"):
            replay(p,manifest(p))

    def test_rehashed_mismatching_datum(self):
        p = dict(FILES,**{"paper_model.xml":FILES["paper_model.xml"].replace(b"_A",b"_B")})
        with self.assertRaisesRegex(ValueError,"datum"):
            replay(p,manifest(p))

    def test_stale_holdout_same_hash_policy_not_enough(self):
        p = dict(FILES,**{"holdout.csv":b"tick,urad\n800,50001\n1100,-25000\n"})
        with self.assertRaisesRegex(ValueError,"replay mismatch"):
            replay(p,manifest(p))
        for rejected in (b"tick,urad\n1000,0\n1100,-25000\n", b"tick,urad\n800,50000\n800,50000\n"):
            p["holdout.csv"]=rejected
            with self.assertRaisesRegex(ValueError,"leaked"):
                replay(p,manifest(p))

    def test_sign_and_degenerate_calibration(self):
        for row in (b"1000,-50000",b"1200,50000"):
            p = dict(FILES,**{"calibration.csv":b"tick,urad\n1000,0\n"+row+b"\n"})
            with self.assertRaises(ValueError):
                replay(p,manifest(p))
