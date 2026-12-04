from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def classify(eligible=True, started=True, usable=True, event=None, on_time=None, covered=False):
    if not eligible:
        return 'X'
    if not started:
        return 'N'
    if not usable:
        return 'U'
    if event is not None:
        if on_time is None:
            return 'U'
        if not on_time:
            return 'T'
        return {'met':'S','wrong':'E'}[event]
    return 'T' if covered else 'U'

def stats(a,b):
    n=len(a)
    k=sorted(set(a+b))
    matrix=[[sum(x==i and y==j for x,y in zip(a,b)) for j in k] for i in k]
    po=Q(sum(matrix[i][i] for i in range(len(k))),n)
    ra,rb=Counter(a),Counter(b)
    pe=sum(Q(ra[i]*rb[i],n*n) for i in k)
    return {'labels':k,'matrix':matrix,'agreement':str(po),'reference_chance':str(pe),
            'kappa':str((po-pe)/(1-pe)) if pe!=1 else None}

def run():
    cards={'outside':classify(eligible=False),'not_started':classify(started=False),
           'success':classify(event='met',on_time=True),'wrong':classify(event='wrong',on_time=True),
           'late_success':classify(event='met',on_time=False),'no_result_full':classify(covered=True),
           'gap':classify(),'uncertain_clock':classify(event='met'),
           'wrong_identity':classify(usable=False,event='met',on_time=True)}
    a='SSEETTUN'; b='SEETTTUN'
    compact=lambda label: label.replace('E','F').replace('T','F')
    grid=Counter(str(int(w==x)+int(y==z)) for w,x,y,z in product('SETU',repeat=4))
    return {'cards':cards,'fine':stats(a,b),'coarse':stats(compact(a),compact(b)),
            'degenerate':stats('SS','SS'),'two_item_matches':dict(grid)}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
