import unittest
from units import represent,report,from_angle

class Units(unittest.TestCase):
    def test_exact_round_trip_all_valid_counts(self):
        for i in range(1024):
            r=represent(i)
            self.assertEqual(report(bytes.fromhex(r["encoded"])),r)
            self.assertEqual(from_angle(r["angle"]),r)
    def test_known_endianness_and_signed_mount(self):
        r=report(bytes.fromhex("f801"))
        self.assertEqual((r["count"],r["angle"]),(504,"2"))
        self.assertEqual(report(bytes.fromhex("0402"))["angle"],"-1")
    def test_protocol_valid_is_not_mechanically_valid(self):
        self.assertEqual(report(bytes.fromhex("1002"))["mechanical_class"],"outside_fixture")
        self.assertEqual(from_angle(-3)["mechanical_class"],"within_fixture")
    def test_not_quantized_and_bad_layout(self):
        with self.assertRaises(ValueError): from_angle("1/10")
        for data in (b"",b"\x02", b"\x02\x00\x00",bytes.fromhex("01f8")):
            with self.subTest(data=data),self.assertRaises(ValueError):report(data)
    def test_bool_not_a_count(self):
        with self.assertRaises(ValueError): represent(True)
