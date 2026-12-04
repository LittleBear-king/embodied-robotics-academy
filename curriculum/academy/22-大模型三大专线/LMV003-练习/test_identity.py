from unittest import TestCase,main
from identity import *
class T(TestCase):
    def test_base(self):
        r=audit(load())
        self.assertEqual((r['unique'],r['exact_retries']),(4,1))
        self.assertEqual([x['decoded_px'] for x in r['records']],['20','2','20','3'])
    def test_sequences_repeat(self):
        keys=[x['identity'] for x in audit(load())['records']]
        self.assertEqual([k[2] for k in keys],[8,8,8,9])
        self.assertEqual(len({tuple(k) for k in keys}),4)
    def test_version_conflict(self):
        a=load()[0]
        with self.assertRaisesRegex(ValueError,"collision"): audit([a,dict(a,version="tenths-v2")])
    def test_content_conflict(self):
        a=load()[0]
        with self.assertRaisesRegex(ValueError,"collision"): audit([a,dict(a,u=21)])
    def test_unsupported(self):
        with self.assertRaisesRegex(ValueError,"unknown"): audit([dict(load()[0],version="tenths-v3")])
    def test_bool_seq(self):
        with self.assertRaises(ValueError): audit([dict(load()[0],seq=True)])
    def test_fraction(self):
        r=audit([dict(load()[2],u=21)])
        self.assertEqual(r['records'][0]['decoded_px'],'21/10')
    def test_bad_metadata(self):
        a=load()[0]
        with self.assertRaises(ValueError): audit([dict(a,stream=" ")])
if __name__=="__main__": main()
