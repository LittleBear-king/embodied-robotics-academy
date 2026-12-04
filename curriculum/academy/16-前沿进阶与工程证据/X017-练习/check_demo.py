import json
from pathlib import Path
import sys

common={'seen':'1/2','shown_share':['1/2','1/2']}
target={'observable_counts':[[8,3,1,4],[8,1,3,4]],
        'points':{'all_missing_fail':dict(common,full='1/4',r_success='1',r_failure='1/3',within_missing_success=['0','0']),
                  'stratum_equal_visibility':dict(common,full='1/2',r_success='1/2',r_failure='1/2',within_missing_success=['3/4','1/4']),
                  'all_missing_succeed':dict(common,full='3/4',r_success='1/3',r_failure='1',within_missing_success=['1','1'])},
        'grid': {'size':25,'support':[4,5,6,7,8,9,10,11,12],'sum':200,
                'against_9':{'below':15,'equal':4,'above':6}},
        'unequal_observation_mar':{'pooled_observed':'7/10','equal_strata':'5/8'}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=target:
    raise SystemExit(f'paper missingness mismatch: {actual}')
print('three indistinguishable visible worlds, 25 completions, asymmetric visibility audit verified')
