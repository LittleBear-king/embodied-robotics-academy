"""A paper artifact graph; literal bytes are not an actual model."""
import json
import sys
import unittest
from copy import deepcopy
from hashlib import sha256
from itertools import product

BLOBS = {'runner':b'paper-runner-v2', 'graph':b'paper-graph-v2',
         'weights':b'xx0203zz', 'scaler':b'0307'}
ROLES = frozenset(BLOBS)

def digest(b):
    return sha256(b).hexdigest()

def canon(obj):
    return json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(',',':'),
                      allow_nan=False).encode('ascii')

def make(blobs=BLOBS):
    return {
        'schema':'paper-package-v2','candidate':'paper-1',
        'semantics':{'inputs':['pitch','roll'],'input_unit':'paper-point-v1',
                     'output':'paper-score-v1','normalization_owner':'runner'},
        'members':{k:{'bytes':len(v),'sha256':digest(v)} for k,v in blobs.items()},
        'slice':{'role':'weights','offset':2,'length':4,'sha256':digest(blobs['weights'][2:6])},
    }

MANIFEST = make()
PIN = digest(canon(MANIFEST))

def check(manifest, blobs, expected_pin):
    if digest(canon(manifest)) != expected_pin:
        return 'unbound-manifest',None
    if (set(manifest)!=set(MANIFEST) or manifest['schema']!='paper-package-v2'
        or manifest['candidate']!='paper-1' or manifest['semantics']!=MANIFEST['semantics']):
        return 'contract-mismatch',None
    if set(blobs)!=ROLES or set(manifest['members'])!=ROLES:
        return 'member-inventory',None
    for k in sorted(ROLES):
        entry=manifest['members'][k]
        if entry!={'sha256':digest(blobs[k]),'bytes':len(blobs[k])}:
            return 'member-bytes',None
    s=manifest['slice']
    if (set(s)!=set(MANIFEST['slice']) or s['role']!='weights'
        or type(s['offset']) is not int or type(s['length']) is not int
        or s['offset']!=2 or s['length']!=4):
        return 'slice-contract',None
    off, size = s['offset'],s['length']
    b=blobs['weights'][off:off+size]
    if len(b)!=size or digest(b)!=s['sha256']:
        return 'slice-bytes',None
    return 'paper-bound',b.decode('ascii')

def score(q,means,weights):
    return sum((x-m)*w for x,m,w in zip(q,means,weights,strict=True))

def report():
    swapped=deepcopy(MANIFEST)
    swapped['semantics']['inputs'].reverse()
    relink=deepcopy(MANIFEST)
    relink['slice']['offset']=1
    wrong=dict(BLOBS,scaler=b'0703')
    return {'good':check(MANIFEST,BLOBS,PIN),
            'missing':check(MANIFEST,{k:v for k,v in BLOBS.items() if k!='weights'},PIN),
            'equal-length-scaler':check(MANIFEST,wrong,PIN),
            'same-shape-new-manifest':check(swapped,BLOBS,PIN),
            'rehashed-wrong-order':check(swapped,BLOBS,digest(canon(swapped))),
            'rehashed-wrong-slice':check(relink,BLOBS,digest(canon(relink))),
            'paper_scores':[score((10,5),(3,7),(2,3)),score((10,5),(7,3),(2,3))],
            'model_inferred':False,'hardware_ran':False}

class Tests(unittest.TestCase):
    def test_report(self):
        x=report()
        self.assertEqual(x['good'],('paper-bound','0203'))
        self.assertEqual(x['missing'][0],'member-inventory')
        self.assertEqual(x['equal-length-scaler'][0],'member-bytes')
        self.assertEqual(x['paper_scores'],[8,12])
    def test_version_and_order(self):
        x=report()
        self.assertEqual(x['same-shape-new-manifest'][0],'unbound-manifest')
        self.assertEqual(x['rehashed-wrong-order'][0],'contract-mismatch')
        self.assertEqual(x['rehashed-wrong-slice'][0],'slice-contract')
    def test_slice_mutation(self):
        m=deepcopy(MANIFEST)
        m['slice']['sha256']='0'*64
        self.assertEqual(check(m,BLOBS,digest(canon(m)))[0],'slice-bytes')
    def test_all_members(self):
        for k,v in BLOBS.items():
            x=dict(BLOBS)
            x[k]=bytes([v[0]^1])+v[1:]
            self.assertEqual(check(MANIFEST,x,PIN)[0],'member-bytes')
        self.assertEqual(check(MANIFEST,dict(BLOBS,extra=b'?'),PIN)[0],'member-inventory')
    def test_scores_independent(self):
        n=0
        for x,y,a,b in product(range(5),range(5),range(4),range(4)):
            z1=score((x,y),(a,b),(2,3))
            z2=score((x,y),(b,a),(2,3))
            self.assertEqual(z2-z1,b-a)
            n+=1
        self.assertEqual(n,400)
    def test_scope_and_canon(self):
        self.assertEqual(canon(dict(reversed(list(MANIFEST.items())))),canon(MANIFEST))
        self.assertFalse(report()['model_inferred'])
        self.assertFalse(report()['hardware_ran'])

if __name__=='__main__':
    if sys.argv[1:]==['report']:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
