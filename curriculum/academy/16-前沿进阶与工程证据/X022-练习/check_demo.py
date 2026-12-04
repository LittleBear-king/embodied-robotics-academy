import json
from pathlib import Path
import sys

# Under all pairings each score has shared or independent regime ±2 plus noise ±1.
# A-B variance = two independent noise variances plus respectively 0, 8, 16.
common={'marginal_variance':['5','5'],'diff_mean':'1'}
target={'worlds':{'shared':dict(common,size=8,covariance='4',diff_variance='2'),
                  'independent':dict(common,size=16,covariance='0',diff_variance='10'),
                  'opposed':dict(common,size=8,covariance='-4',diff_variance='18')},
        'identity':{'typed':[1,1,1],'reversed':[-3,1,5],
                    'means':['1','1'],'variances':['0','32/3']},
        'order':{'first':-1,'second':3,'balance':'1'}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=target:
    raise SystemExit(f'paper pairing check failed: {actual}')
print('32 worlds across three designs, re-pairing witness and order balance independently verified')
