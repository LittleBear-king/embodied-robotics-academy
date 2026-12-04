import unittest
from xref import Pin,index,check,DEMO

class CrossRef(unittest.TestCase):
    def setUp(self):
        self.x=index(DEMO)
    def test_package_scope(self):
        self.assertEqual(check('P64','12','PA2',self.x),'mismatch')
        self.assertEqual(check('P48','12','PA2',self.x),'matches')
    def test_ambiguity(self):
        self.assertEqual(self.x[1]['P48','UART_TX'],['12','13'])
        self.assertEqual(check('P48','12','UART_TX',self.x),'ambiguous-name')
        self.assertEqual(check('P64','22','UART_TX',self.x),'matches')
    def test_missing(self):
        self.assertEqual(check('P64','13','PA3',self.x),'no-pin')
    def test_special(self):
        self.assertEqual(check('P48','14','UART_TX',self.x),'not-signal')
    def test_collision(self):
        with self.assertRaises(ValueError): index([DEMO[0],DEMO[0]])
    def test_redundant_alias(self):
        i=index([Pin('P','01','PA2',('PA2','PA2'))])
        self.assertEqual(i[1]['P','PA2'],['01'])
if __name__=='__main__':
    unittest.main()
