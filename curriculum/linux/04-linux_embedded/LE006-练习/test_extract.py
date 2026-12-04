import unittest

from extract import extract
from fixture import fixture


class ExtractTest(unittest.TestCase):
    def test_direct_edges_and_order(self):
        self.assertEqual(extract(fixture()),
                         ('/lab/ld-fixture.so', ('libjoint.so.1', 'libclock.so.2')))

    def test_missing_interpreter_is_distinct(self):
        self.assertEqual(extract(fixture(interp=None)),
                         (None, ('libjoint.so.1', 'libclock.so.2')))

    def test_empty_needed(self):
        self.assertEqual(extract(fixture(names=())), ('/lab/ld-fixture.so', ()))

    def test_malformed(self):
        for data in (fixture()[:-1], fixture(bad_map=True),
                     fixture(interp=b'/lab/no-terminator'), fixture(bad_needed=True),
                     fixture(no_null=True), b''):
            with self.subTest(data=data[:8]), self.assertRaises(ValueError):
                extract(data)
