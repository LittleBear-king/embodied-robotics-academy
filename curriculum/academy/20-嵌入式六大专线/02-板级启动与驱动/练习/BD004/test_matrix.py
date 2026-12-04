import unittest
from matrix import State,classify,matrix

class Matrix(unittest.TestCase):
    def test_unavailable_domains(self):
        for power,label in [(False,'pad-domain-off'),(None,'domain-unconfirmed')]:
            self.assertEqual(classify(State('gpio','high','none','up',power)),label)
    def test_pulls(self):
        inputs=[('none','none','floating'),('up','none','bias-up'),('up','up','bias-up'),
                ('none','down','bias-down'),('up','down','opposing-bias')]
        for a,b,want in inputs:
            self.assertEqual(classify(State('gpio','z',a,b,True)),want)
    def test_active_vs_unknown(self):
        self.assertEqual(classify(State('gpio','low','up','none',True)),'actively-low')
        self.assertEqual(classify(State('gpio','z','unknown','up',True)),'unknown')
    def test_mux_not_level(self):
        s=State('analog','z','none','none',True)
        self.assertEqual(classify(s),'floating')
    def test_rows(self):
        s=State('analog','z','none','none',True)
        row=('PB1','cold','asserted',s)
        with self.assertRaises(ValueError): matrix([row,row])
        self.assertEqual(len(matrix([row,('PB1','warm','asserted',s)])),2)
    def test_bad(self):
        with self.assertRaises(ValueError): classify(State('gpio','out','none','up',True))
if __name__ == '__main__': unittest.main()
