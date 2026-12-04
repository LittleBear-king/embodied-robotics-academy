from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def scores(bits):
    pairs=[]
    for i,sgn in enumerate(bits):
        b=i//2
        pairs.append((b,b+1) if sgn==1 else (b+1,b))
    return tuple(sum(int(y>t)-int(x>t) for x,y in pairs) for t in range(3))

def choose(s):
    return next((i for i,v in enumerate(s) if v==2),None)

def run():
    worlds=[scores(b) for b in product((-1,1),repeat=6)]
    d=dict(Counter(str(max(s)) for s in worlds))
    first=sum(s[0]==2 for s in worlds)
    scan=sum(choose(s) is not None for s in worlds)
    split=sum(s2[i]==2 for s1 in worlds for s2 in worlds
              if (i:=choose(s1)) is not None)
    shared=[scores(b*3) for b in product((-1,1),repeat=2)]
    return {'sample_scores':list(scores((1,1,-1,1,-1,-1))),
            'worlds':len(worlds),'fixed_pass':first,'scan_pass':scan,'maximum_counts':d,
            'selection_max_mean_contrast':str(Q(sum(max(s) for s in worlds),6*len(worlds))),
            'split':{'total':len(worlds)**2,'selected':scan*len(worlds),'pass':split},
            'shared':{'total':len(shared),'scan_pass':sum(choose(s) is not None for s in shared)}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
