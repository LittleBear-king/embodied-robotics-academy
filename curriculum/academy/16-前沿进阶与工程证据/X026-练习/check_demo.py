from math import comb
from fractions import Fraction as Q
from pathlib import Path
import json
import sys

def equal(n,g):
    # Tail-sum: E[min] = sum_{j>=1} (P[Binomial >=j])**g / n.
    cum=[Q(sum(comb(n,k) for k in range(j,n+1)),2**n) for j in range(1,n+1)]
    first=sum(Q(comb(n,k),2**n)*Q(sum(comb(n,l) for l in range(k,n+1)),2**n)**(g-1)
              for k in range(n+1))
    return {'worlds':2**(n*g),'smallest_mean':str(sum(q**g for q in cum)/n),
            'zero':str(1-cum[0]**g),'first_selected':str(first)}

expected={'equal_truth':{'1,1':equal(1,2),'2,2':equal(2,2),'4,4':equal(4,2),
            '1,1,1':equal(1,3),'1,2':{'worlds':8,'smallest_mean':'1/4',
                                      'zero':'5/8','first_selected':'5/8'}},
          'asymmetric':{'same_sample_minimum':'3/16','true_worst_selection_probability':'15/16',
                         'fresh_selected_public_mean':'9/32'},
          'simultaneous_band_example':['1/5','3/5']}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=expected:
    raise SystemExit(f'paper group minimum check: {actual}')
print('5 equal-truth designs, asymmetric target witness and simultaneous-box bounds independently verified')
