from itertools import product
import unittest
from dataclasses import replace
from manifest import Manifest, Observation, verify

BASE=Manifest('甲板','二版','驱动指纹甲','配置指纹乙','契约三')
OBS=Observation('工位甲',True,BASE,'备注一')

class TestManifest(unittest.TestCase):
    def test_independent_grid(self):
        labels=('board','revision','driver','config','contract')
        good=('甲板','二版','驱动指纹甲','配置指纹乙','契约三')
        other=('乙板','一版','驱动指纹乙','配置指纹甲','契约二')
        n=0
        for vector in product(range(3),repeat=5):
            values=tuple((good[i],other[i],None)[v] for i,v in enumerate(vector))
            mismatch=tuple(labels[i] for i,v in enumerate(vector) if v==1)
            missing=tuple(labels[i] for i,v in enumerate(vector) if v==2)
            expected='mismatch' if mismatch else 'unknown' if missing else 'compatible'
            self.assertEqual(verify(BASE,replace(OBS,content=Manifest(*values)),'工位甲'),
                             (expected,mismatch,missing))
            n+=1
        self.assertEqual(n,243)

    def test_names_and_scope(self):
        for remark in ('同名品牌','看似旧版','空闲',None):
            self.assertEqual(verify(BASE,replace(OBS,remark=remark),'工位甲'),
                             ('compatible',(),()))
        for o in (replace(OBS,binding=None),replace(OBS,binding=False),replace(OBS,session='另一工位')):
            self.assertEqual(verify(BASE,o,'工位甲'),('unbound',(),()))

    def test_mix_and_missing(self):
        self.assertEqual(verify(BASE,replace(OBS,content=replace(BASE,revision='一版',config=None)),
                                '工位甲'),('mismatch',('revision',),('config',)))

    def test_invalid_expected(self):
        with self.assertRaises(ValueError):
            verify(replace(BASE,driver=None),OBS,'工位甲')
