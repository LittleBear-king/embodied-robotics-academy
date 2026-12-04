import unittest
from ranges import audit, load_map, overlaps, span


class RangeTest(unittest.TestCase):
    def setUp(self):
        self.data = load_map()

    def test_baseline_and_touching(self):
        rows, issues = audit(self.data)
        self.assertEqual(issues, ())
        self.assertEqual(rows['payload'], (0x80000, 0x82000))
        self.assertEqual(rows['top'], (0xff000, 0x100000))
        self.assertFalse(overlaps(rows['payload'], (0x82000, 0x83000)))

    def test_empty_interval_has_no_overlap(self):
        self.assertFalse(overlaps((0x82100, 0x82100), (0x82000, 0x83000)))

    def test_file_is_smaller_than_occupied_space(self):
        self.data['loads'][1]['memory']['count'] = 9
        self.assertIn('payload: reserved overlap', audit(self.data)[1])

    def test_loads_overlap(self):
        self.data['loads'][2]['start'] = '0x80000'
        self.assertIn('payload and companion overlap', audit(self.data)[1])

    def test_alignment_phase_and_capacity(self):
        item = self.data['loads'][1]
        item['start'] = '0x80001'
        item['phase'] = 'early'
        item['file']['count'] = 9
        issues = audit(self.data)[1]
        for expected in ('payload: misaligned start', 'payload: region unavailable in phase',
                         'payload: file exceeds occupancy'):
            self.assertIn(expected, issues)

    def test_width_and_units_refused(self):
        for start, n, unit in [('0xfffff', 2, 'B'), ('0x100000', 0, 'B'),
                               ('0x10000', 1, 'KB'), ('0x10000', -1, 'B')]:
            with self.subTest(start=start, n=n, unit=unit), self.assertRaises(ValueError):
                span(start, {'count': n, 'unit': unit}, 20)
