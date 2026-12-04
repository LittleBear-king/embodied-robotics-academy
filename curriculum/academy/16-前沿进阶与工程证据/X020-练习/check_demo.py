import json
from pathlib import Path
import sys

# 8 paper cards: diagonal 6, marginal product 2+4+6+1+1.
# Coarsening merges the E→T cell but not S→E.
expected={'cards':{'outside':'X','not_started':'N','success':'S','wrong':'E','late_success':'T',
                   'no_result_full':'T','gap':'U','uncertain_clock':'U','wrong_identity':'U'},
          'fine':{'labels':list('ENSTU'),'matrix':[[1,0,0,1,0],[0,1,0,0,0],[1,0,1,0,0],
                                               [0,0,0,2,0],[0,0,0,0,1]],
                  'agreement':'3/4','reference_chance':'7/32','kappa':'17/25'},
          'coarse':{'labels':list('FNSU'),'matrix':[[4,0,0,0],[0,1,0,0],[1,0,1,0],[0,0,0,1]],
                    'agreement':'7/8','reference_chance':'3/8','kappa':'4/5'},
          'degenerate':{'labels':['S'],'matrix':[[2]],'agreement':'1','reference_chance':'1','kappa':None},
          'two_item_matches':{'0':12**2,'1':2*4*12,'2':4**2}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=expected:
    raise SystemExit(f'paper codebook check {actual}')
print('9 status cards, both agreement matrices, undefined kappa and 256 coding-pair cases verified')
