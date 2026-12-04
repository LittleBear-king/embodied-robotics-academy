from scene import *
from unittest import TestCase,main
from xml.etree.ElementTree import fromstring
class TestScene(TestCase):
    def test_origin(self):
        self.assertEqual(point(0,0,0),(0,0,0))
    def test_last(self):
        self.assertEqual(point(3399,2199,1799),(16,10,8))
    def test_wall(self):
        for p in [(3400,100,100),(10,2200,0),(0,0,1800),(-1,0,0),(True,0,0)]:
            with self.subTest(p=p), self.assertRaises(ValueError): point(*p)
    def test_seam(self):
        self.assertEqual([point(i,10,10)[0] for i in (199,200,201)],[0,1,1])
    def test_frame(self):
        self.assertEqual(pixel(0,0),(40,260))
        self.assertEqual(pixel(3400,2200),(380,40))
        for p in [(0,0),(3200,1600),(3400,2200),(100,100)]: self.assertEqual(inverse(*pixel(*p)),p)
    def test_coverage(self):
        self.assertEqual([len(covered(r)) for r in ITEMS],[8,6])
        self.assertEqual(covered(('seam',199,10,2,1)),{(0,0),(1,0)})
        self.assertFalse(covered(ITEMS[0]) & covered(ITEMS[1]))
    def test_reject_rect(self):
        for r in [('z',0,0,0,10),('out',3300,10,101,10)]:
            with self.assertRaises(ValueError): covered(r)
    def test_picture(self):
        t=fromstring(render())
        self.assertEqual(len(t.findall('{*}circle')),3)
        self.assertIn('1000 mm', ''.join(t.itertext()))
if __name__=='__main__': main()
