import json, unittest
from pathlib import Path
from ledger import build, canonical
P=Path(__file__).parent
class Ledger(unittest.TestCase):
    def setUp(self): self.raw=(P/'fixture.json').read_bytes();self.d=json.loads(self.raw)
    def row(self, f):
        return next(r for r in build(canonical(self.d))['rows'] if r['frame']==f)
    def test_frozen(self):
        self.assertEqual(build(self.raw),json.loads((P/'expected.json').read_text()))
    def test_known(self):
        self.assertEqual((self.row('a02')['pose'],self.row('a02')['action']),('right','release'))
    def test_late(self):self.assertEqual(self.row('b01')['reason'],'no_available_state')
    def test_permission(self):
        out=build(self.raw);self.assertEqual(out['excluded_count'],1)
        self.assertNotIn('g00',{r['frame'] for r in out['rows']})
    def test_group_leak(self):
        self.d['episodes'][1]['split']='test'
        with self.assertRaises(ValueError):build(canonical(self.d))
    def test_conflict(self):
        self.d['states'].append(['alpha','overlap',11,11,12,'right'])
        self.assertEqual(self.row('a00')['reason'],'unresolved_state')
    def test_ambiguous_commands(self):
        self.d['actions'].append(['beta','dup-tick',16,'hold'])
        self.assertEqual(self.row('b00')['reason'],'no_unique_target')
    def test_clock(self):self.assertEqual(self.row('b02')['reason'],'incomparable_clock')
    def test_no_future_certification(self):
        self.d['states'][0][4]=11
        with self.assertRaises(ValueError):build(canonical(self.d))
    def test_order(self):
        for key in ('episodes','states','actions','frames'):self.d[key].reverse()
        a,b=build(self.raw),build(canonical(self.d))
        self.assertEqual(a['rows_sha256'],b['rows_sha256']);self.assertNotEqual(a['source_sha256'],b['source_sha256'])
    def test_duplicate(self):
        self.d['frames'].append(self.d['frames'][0])
        with self.assertRaises(ValueError):build(canonical(self.d))
    def test_endpoint(self):
        self.d['actions'][0][2]=17
        self.assertEqual(self.row('a00')['status'],'valid')
        self.d['actions'][0][2]=18
        self.assertEqual(self.row('a00')['reason'],'no_unique_target')
