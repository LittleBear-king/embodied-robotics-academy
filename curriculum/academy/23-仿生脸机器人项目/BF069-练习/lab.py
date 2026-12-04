"""BF069 synthetic replay with frozen independent correction columns."""
from argparse import ArgumentParser
import json
from pathlib import Path

NAMES=('zero','gap','friction','delay','skin')
BASE=(0,0,4,8,8,4,0,0)
TARGET=(2,2,2,6,12,8,2,0)
COLS=((2,)*8,(0,0,-1,-1,0,2,2,0),
      (0,0,-1,-1,0,1,1,0),(0,0,-4,-4,0,4,4,0),
      (0,0,2,2,2,-5,-7,-2))
WINDOWS={'whole':list(range(8)),'hold':[0,1,4,7],'move':[2,3,5,6]}

def score(off, ids):
    detail=[TARGET[i]-BASE[i]-sum(COLS[k][i] for k in range(5) if k not in off) for i in ids]
    return {'signed':detail,'sum_abs':sum(map(abs,detail)),'peak_abs':max(map(abs,detail))}

def run():
    ablations={'full':(),**{n:(i,) for i,n in enumerate(NAMES)},'bare':tuple(range(5)),
               'delay_skin':(3,4)}
    return dict(lesson='BF069',synthetic=True,unit='paper_mark',slots=list(range(8)),base=BASE,
                target=TARGET,corrections=dict(zip(NAMES,COLS)),windows=WINDOWS,
                scores={n:{w:score(a,ids) for w,ids in WINDOWS.items()} for n,a in ablations.items()},
                excluded=[{'slot':8,'reason':'missing_target','residual':None},
                          {'slot':9,'reason':'not_surface_endpoint','residual':None}])

def main():
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path)
    q=p.parse_args().new_dir
    s=json.dumps(run(),sort_keys=True,indent=2)+'\n'
    if q is None: print(s,end='')
    else:
        q.mkdir()
        (q/'report.json').write_text(s,encoding='utf-8')

if __name__=='__main__': main()
