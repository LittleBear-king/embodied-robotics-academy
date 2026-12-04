from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

LOCK = {'population':'paper-v1','metric':'first-success','direction':'new-minus-old',
        'margin':'1/8','scope':'base-v1|candidate-v1','identity':'matched-token-v1'}
ORDER = ['A','B','C','D']
BASE = [(0,1),(1,1),(1,0),(0,None)]

def score(rows):
    pair_intervals = [(min(n-o for n in ([0,1] if n is None else [n])),
                       max(n-o for n in ([0,1] if n is None else [n]))) for o,n in rows]
    lo, hi = (F(sum(i),4) for i in zip(*pair_intervals))
    kind = 'above_in_every_completion' if lo > F(1,8) else (
        'none_strictly_above' if hi <= F(1,8) else 'unresolved')
    return {'status':kind,'bounds':[str(lo),str(hi)],'units':4}

def review(rows, card=None, tokens=ORDER, freeze=10, observed=11, overlap=False):
    if card is None:
        card = LOCK
    if card != LOCK:
        return {'status':'different_contract'}
    if freeze >= observed:
        return {'status':'late_freeze'}
    if list(tokens) != ORDER:
        return {'status':'wrong_pair_inventory'}
    if overlap:
        return {'status':'exploration_overlap'}
    return score(rows)

def run():
    scenarios = {
        'unresolved':review(BASE),
        'favorable':review([(0,1),(0,1),(1,1),(0,None)]),
        'not_above':review([(1,0),(1,1),(0,1),(0,0)]),
        'wrong_metric':review(BASE,dict(LOCK,metric='latency')),
        'wrong_scope':review(BASE,dict(LOCK,scope='base-v1|candidate-v2')),
        'too_late':review(BASE,observed=10),
        'duplicate':review(BASE,tokens=['A','B','C','C']),
        'seen':review(BASE,overlap=True),
    }
    grid = Counter(score(r)['status'] for r in product([(0,1),(1,0),(0,None)],repeat=4))
    return {'card':LOCK,'scenarios':scenarios,'grid':dict(grid)}

if __name__ == '__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    (out/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
