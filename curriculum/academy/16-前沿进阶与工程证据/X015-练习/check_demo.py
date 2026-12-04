import json
from pathlib import Path
import sys
# 3 ends <=5: 3+2+1=6 wholly timely per outcome; 1 wholly late;
# 3 x 1 intervals straddle. Two outcome types give 2 late and 6 straddling.
base={'quick':'on_time_success','at_boundary':'on_time_success','explicit_fail':'on_time_failure',
      'late_success':'timeout','complete_no_result':'timeout','gap':'coverage_undecided',
      'crossing_uncertainty':'interval_undecided','not_started':'not_started'}
expected={'cards':base,'counts':{'on_time_success':2,'on_time_failure':1,'timeout':2,
          'coverage_undecided':1,'interval_undecided':1,'not_started':1},
          'later_success':['late_success'],'started':7,'known':5,
          'fixed_deadline_success_fraction_bounds':['2/7','4/7'],'known_only_success_fraction':'2/5',
          'matrix':{'on_time_success':6,'on_time_failure':6,'timeout':2,'interval_undecided':6}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=expected:
    raise SystemExit(f'paper timeout classification: {actual}')
print('8 task paths and 20 interval-outcome classifications verified independently')
