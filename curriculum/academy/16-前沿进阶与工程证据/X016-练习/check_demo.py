import json
from pathlib import Path
import sys

# Independent weighted portraits: weights 1, 1/2, 1/4, 1/8.
# Signed worlds: symmetric off-diagonal cells count twice; sum 9*3+2*3*(-1+0+2).
expected={'plain':{'prefix':['3','9'],'complete':['5','5'],'internal_gap':['3','6'],
                   'verified_absorbing':['3','3']},
          'discounted':{'prefix':['5/2','29/8'],'complete':['17/8','17/8'],
                        'internal_gap':['3/2','3'],'verified_absorbing':['5/2','5/2']},
          'prefix_vs_complete':['-2','4'],'discounted_contrast':['3/8','3/2'],
          'signed_worlds':{'count':9,'sum':33,'support':[1,2,3,4,5,7],
                           'vs5':{'below':6,'equal':2,'above':1}},
          'paired_shared_unknown':{'naive':['-2','4'],'coupled':[1,1]}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=expected:
    raise SystemExit(f'paper trajectory check: {actual}')
print('4 traces, 2 contrasts, 9 signed completions and one joint-unknown witness verified')
