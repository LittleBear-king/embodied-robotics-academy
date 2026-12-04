from unittest import TestCase,main
from judge import *
A=json.loads((HERE/"response-demo.json").read_text())
class T(TestCase):
    def test_baseline(self): self.assertEqual(grades(load(),A)["fully_correct"],7)
    def test_only_status_wrong(self):
        m=dict(A,f=["in_band",700])
        self.assertEqual(grades(load(),m)["details"]["f"],{"status_correct":False,"height_correct":True})
    def test_only_height_wrong(self):
        m=dict(A,c=["in_band",60])
        self.assertEqual(grades(load(),m)["details"]["c"],{"status_correct":True,"height_correct":False})
    def test_fake_zero(self): self.assertEqual(grades(load(),dict(A,e=["missing_endpoint",0]))["fully_correct"],6)
    def test_missing_id(self):
        with self.assertRaises(ValueError): grades(load(),{})
    def test_bad_type(self):
        with self.assertRaises(ValueError): grades(load(),dict(A,g=["out_band",False]))
    def test_bad_unit(self): self.assertEqual(expected(dict(load()[0],unit="m")),("bad_unit",None))
    def test_duplicate(self):
        with self.assertRaises(ValueError): grades(load()+load()[:1],A)
if __name__=="__main__": main()
