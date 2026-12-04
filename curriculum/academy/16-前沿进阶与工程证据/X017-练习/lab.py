from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def world(a,b):
    success=4+a+b
    return {'full':str(Q(success,16)), 'seen':str(Q(4,8)),
            'shown_share':['1/2','1/2'],
            'r_success':str(Q(4,success)), 'r_failure':str(Q(4,16-success)),
            'within_missing_success':[str(Q(a,4)),str(Q(b,4))]}

def run():
    points = {'all_missing_fail':world(0,0),'stratum_equal_visibility':world(3,1),
              'all_missing_succeed':world(4,4)}
    scores=[4+a+b for a,b in product(range(5),repeat=2)]
    tally=Counter('below' if x<9 else 'equal' if x==9 else 'above' for x in scores)
    weighted=Q(1,2)*(Q(6,8)+Q(1,2))
    return {'observable_counts':[[8,3,1,4],[8,1,3,4]], 'points':points,
            'grid':{'size':len(scores),'support':sorted(set(scores)),'sum':sum(scores),
                    'against_9':dict(tally)},
            'unequal_observation_mar':{'pooled_observed':str(Q(7,10)),
                                      'equal_strata':str(weighted)}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
