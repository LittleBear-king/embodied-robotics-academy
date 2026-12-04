import json
from pathlib import Path
import sys

# 6 gain bars, 6 guard bars, one guard definitely bad, three gain definitely
# inadequate, and one gain that passes. Three guard bars pass inclusively.
bad=6*1
inadequate=3*(6-1)
passed=1*3
e={'reports':{'both':'both_supported','touch_gain':'unresolved','guard_bad':'guard_exceeded',
              'guard_unknown':'unresolved','tiny':'gain_not_above','touch_guard':'both_supported',
              'invalid':'invalid','gain_unknown':'unresolved'},
   'grid':{'guard_exceeded':bad,'gain_not_above':inadequate,
           'both_supported':passed,'unresolved':36-bad-inadequate-passed},
   'ratio_examples':[['1/20','1/4','1/16'],['1/20','1/16','1/4']]}
a=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if a!=e:
    raise SystemExit(f'paper engineering gates: {a}')
print('8 case decisions, 36 interval pairs and 2 effect-scale witnesses independently verified')
