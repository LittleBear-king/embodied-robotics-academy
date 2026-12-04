"""Two pure paper computations, with separate fixture identity and answer anchors."""
import json
import sys
import unittest
from hashlib import sha256
from itertools import accumulate, product

TEMPLATE=b'{"schema":"paper-v2","unit":"paper-mJ","increments":[1,4,1,2],"threshold":5}'
PIN='6ae70462295a1bd8682cf7b2a8fd89928c1d9490077975499a944ebf66a449ff'
ANCHOR={'total_mJ':8,'first_cross':2,'remaining_just_before_mJ':4}

def load(blob):
    x=json.loads(blob)
    if (set(x)!={'schema','unit','increments','threshold'} or
        x['schema']!='paper-v2' or x['unit']!='paper-mJ' or
        type(x['threshold']) is not int or x['threshold']<=0 or
        not isinstance(x['increments'],list) or not x['increments'] or
        any(type(v) is not int or v<0 for v in x['increments'])):
        raise ValueError('fixture-schema')
    return tuple(x['increments']), x['threshold']

def primary(parts,threshold):
    pref=tuple(accumulate(parts))
    first=next((i+1 for i,p in enumerate(pref) if p>=threshold),None)
    before=0 if first==1 else pref[first-2] if first is not None else None
    return {'total_mJ':pref[-1],'first_cross':first,
            'remaining_just_before_mJ':threshold-before if before is not None else None}

def oracle(parts,threshold):
    outstanding=threshold
    first=None
    prior=None
    for i,v in enumerate(parts,1):
        if first is None and v>=outstanding:
            first,prior=i,outstanding
        outstanding-=v
    return {'total_mJ':threshold-outstanding,'first_cross':first,'remaining_just_before_mJ':prior}

def rerun(blob,pin=PIN):
    parts,threshold=load(blob)
    a,b=primary(parts,threshold),oracle(parts,threshold)
    if sha256(blob).hexdigest()!=pin:
        label='fixture-unbound'
    elif a!=b:
        label='paths-disagree'
    elif a!=ANCHOR:
        label='answer-anchor-mismatch'
    else:
        label='paper-reproduced'
    return {'status':label,'paths_equal':a==b,'a':a,'b':b,
            'synthetic':True,'physical_repeated':False}

def report():
    wrong=TEMPLATE.replace(b'[1,4,1,2]',b'[1,1,4,2]')
    return {'base':rerun(TEMPLATE),'mutated':rerun(wrong),
            'mutated_new_digest':rerun(wrong,sha256(wrong).hexdigest())}

class Tests(unittest.TestCase):
    def test_baseline(self):
        x=report()['base']
        self.assertEqual(x['status'],'paper-reproduced')
        self.assertEqual(x['a'],ANCHOR)
    def test_common_wrong(self):
        r=report()
        self.assertTrue(r['mutated']['paths_equal'])
        self.assertEqual(r['mutated']['a']['first_cross'],3)
        self.assertEqual(r['mutated']['status'],'fixture-unbound')
        self.assertEqual(r['mutated_new_digest']['status'],'answer-anchor-mismatch')
    def test_grid(self):
        n=0
        for parts,D in product(product(range(4),repeat=4),range(1,13)):
            self.assertEqual(primary(parts,D),oracle(parts,D))
            n+=1
        self.assertEqual(n,3072)
    def test_threshold(self):
        self.assertEqual(primary((0,0,3,7),10)['first_cross'],4)
        self.assertIsNone(primary((0,0,3,7),11)['first_cross'])
    def test_schema(self):
        for new in (TEMPLATE.replace(b'paper-mJ',b'paper-J'),
                    TEMPLATE.replace(b'paper-v2',b'paper-v1'),
                    TEMPLATE.replace(b':5',b':0'),
                    TEMPLATE.replace(b'[1,4,1,2]',b'[1,-4,2]')):
            with self.assertRaises(ValueError):
                rerun(new)
    def test_no_real_data(self):
        self.assertFalse(report()['base']['physical_repeated'])
        self.assertTrue(report()['base']['synthetic'])

if __name__=='__main__':
    if sys.argv[1:]==['report']:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
