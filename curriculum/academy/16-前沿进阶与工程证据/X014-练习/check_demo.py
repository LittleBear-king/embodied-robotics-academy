from math import comb
import json
from pathlib import Path
import sys

expected={'fixture':{'inventory':[12,10,8,6,4,2,2,2],'observed':'2/3',
          'launched_bounds':['1/2','3/4'],'fixed_eligible_task_bounds':['2/5','3/5'],
          'potential_if_started_bounds':['2/5','4/5']},
          'retry':['1/2','3/4','1/2'],
          'composition':{'pooled':['19/22','5/6'],'balanced':['7/10','31/40']},'grid_size':4**3,
          'grid':{'no_attempt':1,'no_observed':2**3,'any_success':4**3-3**3,
                  'potential_width_le_one_third':sum(comb(3,j)*2**3 for j in (0,1))}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=expected:
    raise SystemExit(f'paper denominator reconciliation: {actual}')
print('eligibility flow, retry, composition reversal and 64-cell combinatorics verified')
