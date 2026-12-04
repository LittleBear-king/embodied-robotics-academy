from argparse import ArgumentParser
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def worlds(ns):
    obs=[]
    for bits in product((0,1),repeat=sum(ns)):
        rates=[]
        offset=0
        for n in ns:
            rates.append(Q(sum(bits[offset:offset+n]),n))
            offset+=n
        obs.append(rates)
    return obs

def summarize(ns):
    obs=worlds(ns)
    size=len(obs)
    mins=[min(row) for row in obs]
    first=sum(row.index(min(row))==0 for row in obs)
    return {'worlds':size,'smallest_mean':str(Q(sum(mins),size)),
            'zero':str(Q(sum(x==0 for x in mins),size)),'first_selected':str(Q(first,size))}

def asymmetric():
    candidates=[(0,0,3),(0,1,9),(1,0,1),(1,1,3)]
    same=sum(min(x,y)*w for x,y,w in candidates)
    first=sum(w for x,y,w in candidates if x<=y)
    fixed=(Q(1,4),Q(3,4))
    fresh=sum(fixed[0 if x<=y else 1]*w for x,y,w in candidates)
    return {'same_sample_minimum':str(Q(same,16)),
            'true_worst_selection_probability':str(Q(first,16)),
            'fresh_selected_public_mean':str(fresh/16)}

def band(ranges):
    return list(map(str,(min(a for a,b in ranges),min(b for a,b in ranges))))

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    sizes=((1,1),(2,2),(4,4),(1,1,1),(1,2))
    r={'equal_truth':{','.join(map(str,s)):summarize(s) for s in sizes},
       'asymmetric':asymmetric(),
       'simultaneous_band_example':band([(Q(2,5),Q(3,5)),(Q(1,5),Q(4,5)),(Q(3,10),Q(7,10))])}
    (d/'report.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n',encoding='utf-8')
