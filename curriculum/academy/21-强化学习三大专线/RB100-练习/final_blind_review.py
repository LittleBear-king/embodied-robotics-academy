"""Sealed comparison toy. Paper review is not a release or device decision."""
import json
import sys
import unittest
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from itertools import permutations, product

@dataclass(frozen=True)
class Envelope:
    code: str
    identity: bool | None
    pattern: bool | None
    context: bool | None
    requested: str='paper-review'
    unit: str='paper-evidence-v1'
    protocol: str='blind-v2'

CARDS=(Envelope('R5',True,True,None), Envelope('H1',True,True,True),
       Envelope('Q3',True,False,True), Envelope('X8',False,True,True),
       Envelope('T7',True,True,True,'physical-operation'))
MASK={'R5':'missing-context','H1':'clean-paper','Q3':'known-counterexample',
      'X8':'identity-substitution','T7':'outside-purpose'}
TRUTH={'R5':'unresolved','H1':'paper-reviewable','Q3':'counterexample',
       'X8':'unbound','T7':'outside-paper-scope'}
SEALED='7c856a6ac531e1521294f19239c8b0777f2628de73e97d8864839315a47bb1d7'

def commitment(truth):
    return sha256(json.dumps(truth,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def judge(x):
    if (not x.code or (x.unit,x.protocol)!=('paper-evidence-v1','blind-v2') or
        any(v is not None and type(v) is not bool for v in (x.identity,x.pattern,x.context))):
        raise ValueError('envelope')
    if x.requested!='paper-review':
        return 'outside-paper-scope'
    if x.identity is False:
        return 'unbound'
    if x.identity is None:
        return 'unresolved'
    if x.pattern is False or x.context is False:
        return 'counterexample'
    if x.pattern is None or x.context is None:
        return 'unresolved'
    return 'paper-reviewable'

def decide(rows=CARDS):
    output={r.code:judge(r) for r in rows}
    if len(output)!=len(rows):
        raise ValueError('duplicate')
    return output

def reveal(decisions,answers=TRUTH):
    if commitment(answers)!=SEALED:
        raise ValueError('answer-lock')
    if decisions.keys()!=answers.keys():
        raise ValueError('coverage')
    return {'matches':{k:decisions[k]==answers[k] for k in sorted(answers)},
            'decisions':decisions,'decode_after_decision':MASK,
            'paper_only':True,'device_validated':False,'release_authorized':False}

class Tests(unittest.TestCase):
    def test_reference(self):
        r=reveal(decide())
        self.assertTrue(all(r['matches'].values()))
        self.assertFalse(r['release_authorized'])
        self.assertFalse(r['device_validated'])
    def test_mask_order_invariance(self):
        ref=decide()
        for p in permutations(CARDS):
            self.assertEqual(decide(p),ref)
        f=CARDS[1]
        self.assertEqual(judge(replace(f,code='different-name')),judge(f))
    def test_trivalent_grid(self):
        n=0
        for i,p,c in product((False,None,True),repeat=3):
            x=judge(Envelope('u',i,p,c))
            self.assertEqual(x=='paper-reviewable',(i,p,c)==(True,True,True))
            n+=1
        self.assertEqual(n,27)
    def test_lock(self):
        x=dict(TRUTH,H1='wrong')
        with self.assertRaisesRegex(ValueError,'answer-lock'):
            reveal(decide(),x)
    def test_invalid(self):
        with self.assertRaisesRegex(ValueError,'coverage'):
            reveal(decide(CARDS[:-1]))
        with self.assertRaisesRegex(ValueError,'duplicate'):
            decide((CARDS[0],CARDS[0]))
        with self.assertRaisesRegex(ValueError,'envelope'):
            judge(replace(CARDS[0],unit='other'))
    def test_negative_identity_and_scope(self):
        self.assertEqual(judge(CARDS[3]),'unbound')
        self.assertEqual(judge(CARDS[4]),'outside-paper-scope')

if __name__=='__main__':
    if sys.argv[1:]==['blind']:
        print(json.dumps({'paper_only':True,'answer_commitment':SEALED,
                          'envelopes':[asdict(c) for c in CARDS]},sort_keys=True))
    elif sys.argv[1:]==['report']:
        print(json.dumps(reveal(decide()),sort_keys=True))
    else:
        unittest.main()
