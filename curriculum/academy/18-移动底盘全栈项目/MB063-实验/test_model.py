from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import summarize,inverse_ratio,apply_inverse,clamped,load


def conditional_update(p,word):
    params={'hit':(F(3,4),F(1,4)),'free':(F(1,4),F(3,4)),'neutral':(F(1,2),F(1,2))}
    occ,clear=params[word]
    real=p*occ
    empty=(1-p)*clear
    return real/(real+empty)


class Audit(TestCase):
    def test_repeated_vs_independent(self):
        feed=load()['receipt']
        a=summarize('1/2',feed)
        self.assertEqual((a['states'],a['accepted'],a['probability']),
                         (['accepted','duplicate','identity_conflict','accepted'],2,F(1,2)))
        one=dict(id='same',kind='hit',qualified=True)
        self.assertEqual(summarize('1/2',[one]*5)['probability'],F(3,4))
        independent=[dict(one,id=str(x)) for x in range(5)]
        self.assertEqual(summarize('1/2',independent)['probability'],F(243,244))
        self.assertEqual(summarize('1/2',[one,dict(one,id='other',qualified=False)])['accepted'],1)

    def test_direct_probability_oracle(self):
        for base,n in product(map(F,('1/3','1/2','2/3')),range(6)):
            for words in product(('hit','free','neutral'),repeat=n):
                p=base
                for word in words:
                    p=conditional_update(p,word)
                e=[dict(id=str(i),kind=w,qualified=True) for i,w in enumerate(words)]
                self.assertEqual(summarize(base,e)['probability'],p)

    def test_inverse_and_clamp(self):
        self.assertEqual(inverse_ratio('4/5','2/3'),2)
        self.assertEqual(apply_inverse('3/4','4/5','2/3'),F(6,7))
        self.assertEqual(apply_inverse('2/3','4/5','2/3'),F(4,5))
        self.assertEqual(inverse_ratio('1/2','2/3'),F(1,2))
        self.assertEqual((clamped([1,1,-1]),clamped([1,-1,1])),(0,1))
        self.assertTrue(summarize('2/3',[])['unobserved'])
        self.assertFalse(summarize('2/3',[dict(id='n',kind='neutral',qualified=True)])['unobserved'])
