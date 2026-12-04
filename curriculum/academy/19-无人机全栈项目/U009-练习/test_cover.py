from unittest import TestCase,main
from cover import *
P={k:(HERE/k).read_bytes() for k in NAMES}
class T(TestCase):
    def test_known_digest(self):
        self.assertEqual(fingerprint(b'abc'),{'bytes':3,'sha256':'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'})
    def test_numbers(self): self.assertEqual(build(P)['fixture_summary'],{'total':4,'missing':1,'zero':1})
    def test_byte_drift(self):
        b=build(dict(P,**{'input.json':P['input.json']+b' '}))
        self.assertEqual(b['fixture_summary'],build(P)['fixture_summary'])
        self.assertNotEqual(b['inputs']['input.json']['sha256'],build(P)['inputs']['input.json']['sha256'])
    def test_change_meaning(self):
        b=build(dict(P,**{'input.json':P['input.json'].replace(b'null',b'0')}))
        self.assertEqual(b['fixture_summary'],{'total':4,'missing':0,'zero':2})
    def test_stable(self):
        self.assertEqual(rendered(P),rendered(dict(reversed(list(P.items())))))
        self.assertEqual(rendered(P),(HERE/'expected.json').read_text())
    def test_missing(self):
        with self.assertRaises(ValueError): build({'input.json':P['input.json']})
    def test_scope(self):
        with self.assertRaises(ValueError): build(dict(P,**{'deps.json':P['deps.json'].replace(b'false',b'true',1)}))
    def test_bool(self):
        with self.assertRaises(ValueError): build(dict(P,**{'input.json':P['input.json'].replace(b'null',b'true')}))
if __name__=="__main__": main()
