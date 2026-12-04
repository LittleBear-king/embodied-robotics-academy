import copy
import json
import unittest
from pathlib import Path

from audit import audit

SAMPLE = json.loads(Path(__file__).with_name('snapshot.json').read_text(encoding='utf-8'))


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.data = copy.deepcopy(SAMPLE)

    def test_expected_paths(self):
        self.assertEqual(audit(self.data), [])

    def test_wrong_target(self):
        self.data['machine'] = 'arm-linux-gnueabihf'
        self.assertEqual(audit(self.data), ['target mismatch'])

    def test_prefix_is_not_containment(self):
        self.data['headers'].append('/kit/target-old/usr/include')
        self.assertEqual(audit(self.data), ['header outside approved roots: /kit/target-old/usr/include'])

    def test_host_library_and_unresolved_crt(self):
        self.data['library_dirs'].append('/usr/lib')
        self.data['crt1'] = 'crt1.o'
        self.assertEqual(audit(self.data), ['library outside approved roots: /usr/lib', 'crt1 unresolved'])

    def test_empty_sysroot_and_parent_segments(self):
        self.data['sysroot'] = ''
        self.data['headers'].append('/kit/target/../../usr/include')
        self.assertEqual(audit(self.data), ['sysroot mismatch', 'header outside approved roots: /kit/target/../../usr/include'])

    def test_empty_observation(self):
        self.data['headers'] = []
        self.assertEqual(audit(self.data), ['no header evidence'])
