"""Independent arithmetic and fixture role checks; no real transport."""
import unittest
from dataclasses import replace
from fractions import Fraction as Q

from course_contract import Record, classify, compare, paper_target, unpack


class Candidate(unittest.TestCase):
    def test_entire_byte_domain_against_native_conversion(self):
        for word in range(65536):
            data = word.to_bytes(2, "little")
            expected = ("decoded", word) if word < 1024 else ("reserved-count", None)
            self.assertEqual(unpack(data), expected)

    def test_independent_lattices_and_edges(self):
        for version, angle_eighths, good in (
            ("chalk-A", range(1024, -1023, -2), range(504,525)),
            ("chalk-B", range(-520,504), range(504,545)),
        ):
            seen = set()
            for n, units in enumerate(angle_eighths):
                state, decoded, angle, fixture = classify(n.to_bytes(2, "little"), version)
                self.assertEqual((state, decoded, angle), ("decoded", n, Q(units,8)))
                self.assertEqual(fixture, "inside" if n in good else "outside")
                expected = ("paper-eligible", n) if n in good else ("outside-fixture", None)
                self.assertEqual(paper_target(angle, version), expected)
                seen.add(decoded)
            self.assertEqual(len(seen), 1024)
        for hexed, state, count, angle, band in (
            ("f701", "decoded",503,Q(9,4),"outside"),
            ("f801", "decoded",504,Q(2),"inside"),
            ("f901", "decoded",505,Q(7,4),"inside"),
            ("0b02", "decoded",523,Q(-11,4),"inside"),
            ("0c02", "decoded",524,Q(-3),"inside"),
            ("0d02", "decoded",525,Q(-13,4),"outside"),
            ("0002", "decoded",512,Q(0),"inside"),
            ("0200", "decoded",2,Q(255,2),"outside"),
        ):
            self.assertEqual(classify(bytes.fromhex(hexed), "chalk-A"), (state,count,angle,band))

    def test_types_unknown_and_separate_precedence(self):
        for bad in (bytearray(2), 0, "0002", [0,2]):
            self.assertEqual(unpack(bad), ("bad-container",None))
        for bad in (b"",b"\0",bytes(3)):
            self.assertEqual(unpack(bad), ("bad-width",None))
        self.assertEqual(classify(bytes.fromhex("0002"), "no-package"), ("unknown-mount",512,None,"unknown"))
        self.assertEqual(classify(bytes.fromhex("0002"), "chalk-B"), ("decoded",512,Q(-1),"inside"))
        cases = [(Q(1,10),"off-grid"),(Q(129),"reserved-count"),
                 (Q(-4),"outside-fixture"),(True,"bad-unit-value"),(1.0,"bad-unit-value")]
        for angle, status in cases:
            self.assertEqual(paper_target(angle,"chalk-A"), (status,None))

    def test_observation_is_not_echo(self):
        target = Record("intent","chalk-A","paper-hinge","run1","q1","ticks",40,40,bytes.fromhex("f801"))
        obs = replace(target, role="synthetic-observation", event=45, received=50, data=bytes.fromhex("fc01"))
        self.assertEqual(compare(target,obs), ("paper-residual",Q(-1)))
        self.assertEqual(compare(target,replace(obs,data=bytes.fromhex("f801"))), ("paper-residual",Q(0)))
        # A calibrated observation outside the paper band is retained rather than clamped.
        self.assertEqual(compare(target,replace(obs,data=bytes.fromhex("1002"))), ("paper-residual",Q(-6)))
        for new, why in (
            ({"role":"echo", "data":target.data}, "role"), ({"role":"accepted"}, "role"),
            ({"run":"run0"}, "identity"), ({"request":"q0"}, "identity"),
            ({"clock":"another"}, "identity"), ({"version":"chalk-B"}, "identity"),
            ({"event":39}, "window"), ({"event":46}, "window"), ({"received":44}, "window"),
            ({"data":bytes.fromhex("ff04")}, "evidence"),
        ):
            self.assertEqual(compare(target,replace(obs,**new)), (why,None))
        self.assertEqual(compare(replace(target,joint="other"),replace(obs,joint="other")), ("mount-not-applicable",None))


if __name__ == "__main__":
    unittest.main()
