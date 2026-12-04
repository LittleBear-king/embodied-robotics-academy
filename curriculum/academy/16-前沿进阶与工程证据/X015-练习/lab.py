from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from itertools import combinations_with_replacement, product
import json
from pathlib import Path

D=5

def classify(started=True,terminal=None,when=None,cover=None):
    if not started:
        return 'not_started'
    if terminal is not None:
        lo,hi=when
        if lo>hi:
            return 'invalid_interval'
        if hi<=D:
            return 'on_time_'+terminal
        if lo>D:
            return 'timeout'
        return 'interval_undecided'
    return 'timeout' if cover is not None and cover>=D else 'coverage_undecided'

def run():
    cards = {'quick':classify(terminal='success',when=(2,2)),
             'at_boundary':classify(terminal='success',when=(5,5)),
             'explicit_fail':classify(terminal='failure',when=(3,3)),
             'late_success':classify(terminal='success',when=(6,6)),
             'complete_no_result':classify(cover=5),
             'gap':classify(cover=4),
             'crossing_uncertainty':classify(terminal='success',when=(4,6)),
             'not_started':classify(started=False)}
    counts = dict(Counter(cards.values()))
    good = counts['on_time_success']
    undecided=counts['interval_undecided']+counts['coverage_undecided']
    started=len(cards)-counts['not_started']
    observed=started-undecided
    matrix=Counter(classify(terminal=s,when=(l,u))
        for (l,u),s in product(combinations_with_replacement((3,4,5,6),2),('success','failure')))
    return {'cards':cards,'counts':counts,'later_success':['late_success'],
            'started':started,'known':observed,
            'fixed_deadline_success_fraction_bounds':[str(Q(x,started)) for x in (good,good+undecided)],
            'known_only_success_fraction':str(Q(good,observed)),
            'matrix':dict(matrix)}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
