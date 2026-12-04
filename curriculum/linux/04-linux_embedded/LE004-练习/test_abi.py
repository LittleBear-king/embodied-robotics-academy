import struct
import unittest
from abi import inspect, compare


def fixture(machine=40, cls=1, endian=1, kind=1, flags=0x05000000):
    ident = b'\x7fELF' + bytes([cls, endian, 1]) + bytes(9)
    fmt = ('<' if endian == 1 else '>') + ('HHIIIIIHHHHHH' if cls == 1 else 'HHIQQQIHHHHHH')
    return ident + struct.pack(fmt, kind, machine, 1, 0, 0, 0, flags,
                               52 if cls == 1 else 64, 0, 0, 0, 0, 0)


class AbiTest(unittest.TestCase):
    def test_two_relocatables(self):
        a, b = inspect(fixture()), inspect(fixture(183, 2, flags=0))
        self.assertEqual((a['machine'], a['class'], a['endian']), ('ARM', 32, 'LE'))
        self.assertEqual((b['machine'], b['class'], b['endian']), ('AArch64', 64, 'LE'))
        self.assertEqual(compare(a, b), 'format-mismatch')

    def test_equal_headers_are_not_proof(self):
        a = inspect(fixture())
        self.assertEqual(a['pcs'], 'unknown')
        self.assertEqual(compare(a, a), 'header-match-only')

    def test_float_pcs_flags_on_executables(self):
        a = inspect(fixture(kind=2, flags=0x05000400))
        b = inspect(fixture(kind=3, flags=0x05000200))
        self.assertEqual((a['pcs'], b['pcs']), ('hard', 'base'))
        self.assertEqual(compare(a, b), 'pcs-mismatch')

    def test_big_endian_variant(self):
        a = inspect(fixture(endian=2))
        self.assertEqual(compare(inspect(fixture()), a), 'format-mismatch')

    def test_invalid_inputs(self):
        cases = [b'', b'bad!' + fixture()[4:], fixture()[:-1], fixture(183),
                 fixture(flags=0x05000600, kind=2), fixture(62, 2)]
        for data in cases:
            with self.subTest(data=data), self.assertRaises(ValueError):
                inspect(data)
