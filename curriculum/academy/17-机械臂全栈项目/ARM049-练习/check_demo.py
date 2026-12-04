from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent uncertainty evidence mismatch')

def item(x,p,e,r,z='inside_or_boundary'):
    return dict(x=x,prediction=p,residual=e,zone=z,param_box_radius=r)

def base(errors, shift=False, central=False):
    if central:
        pts=[item('-1','-1','0','3/10'),item('0','0','0','1/10'),item('1','1','0','3/10')]
    else:
        pp=('1/2','3/2','3') if shift else ('-1/2','1/2','2')
        pts=[item('-1/2',pp[0],errors[0],'1/5'),item('1/2',pp[1],errors[1],'1/5'),
             item('2',pp[2],errors[2],'1/2','outside')]
    return {'status':'synthetic_summary','line':['1' if shift else '0','1'],
            'fit_residuals':['0','0','0'],'validation':pts,'geometry_safe_range':'unclaimed'}

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','cards','grid'} and o['scope']=='synthetic-only')
need(o['cards']=={'exact_linear':base(('0','0','0')),'hidden_curvature':base(('-3/8','3/8','-6')),
                  'reverse_curvature':base(('3/8','-3/8','6')),
                  'only_training_grid_validate':base(None,central=True),
                  'leakage':{'status':'source_overlap'},'duplicate':{'status':'duplicate'},
                  'unidentifiable':{'status':'fit_unidentifiable'},
                  'shifted_training':base(('1','1','1'),shift=True)})
grid={}
basis=('6','15/8','0','-3/8','0','3/8','0','-15/8','-6')
radius=('1/2','2/5','3/10','1/5','1/10','1/5','3/10','2/5','1/2')
for c,i in product((-2,0,2),range(9)):
    x=str(F(i-4,2))
    grid[f'{c}|{x}']=item(x,x,str(c*F(basis[i])),radius[i],
                         'outside' if i in (0,1,7,8) else 'inside_or_boundary')
need(o['grid']==grid)
print('8 named uncertainty cards / 27 independent prediction-grid checks passed')
