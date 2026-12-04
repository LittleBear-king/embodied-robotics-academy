from fractions import Fraction as F
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent mass/contact scope verification failed')

def expected(total, center, small, major, n):
    return {'mass':float(total),'body_ipos':[round(float(center),10),0,0],
            'inertia_principal_sorted':[round(float(small),10),round(float(major),10),round(float(major),10)],
            'ngeom':n}

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','engine','cards','grid','probe','shape'})
need(o['scope']=='synthetic-compilation-only' and o['engine']=='3.11.0')
need(o['probe']=='analytic x-axis containment; not collision engine')
base=expected(3,1,F(1,2),F(13,2),2)
proxy=expected(3,F(3,2),F(1,2),F(5,2),1)
explicit=expected(3,1,F(1,2),F(13,2),1)
need(o['cards']=={'two_material_boxes':base,'proxy_infers_mass':proxy,'visual_excluded':{**base,'ngeom':3},
                  'visual_contaminates':expected(4,F(9,4),F(2,3),F(305,12),3),
                  'explicit_auto':explicit,'forced_inference':proxy,'explicit_false':explicit})
g={}
for x in (2,3,5):
    for m in (1,2,4):
        total=2+m
        # Two point centers: reduced mass times separation squared plus intrinsic terms.
        g[f'{x},{m}']=expected(total,F(m*x,total),F(total,6),F(total,6)+F(2*m*x*x,total),2)
need(o['grid']==g)
need(o['shape']=={str(t/2):[t in (-1,0,1,5,6,7),0<=t<=6] for t in range(-3,9)})
print('7 compilation cards / 9 mass-center cases / 12 analytic probes verified')
