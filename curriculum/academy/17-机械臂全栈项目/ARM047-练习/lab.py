from argparse import ArgumentParser
from itertools import product
from pathlib import Path
import json

plateaus=((0,100,'old'),(104,200,'new'))

def grade(*,row=4,order='down',offset=100,width=1,uncertainty=1,
          arrived=140,cam_era='C7',joint_era='J4',sync=True,support=plateaus):
    result={'arrival':arrived}
    if not sync or (cam_era,joint_era)!=('C7','J4'):
        return {**result,'state':'clock_unbound'}
    if order not in ('down','up') or not 0<=row<=8:
        return {**result,'state':'row_unbound'}
    index=row if order=='down' else 8-row
    center=offset+3*(index-4)
    low=center-width-uncertainty
    high=center+width+uncertainty
    result['exposure']=[low,high]
    if arrived<center+width-uncertainty:
        return {**result,'state':'arrival_contradiction'}
    hits=[tag for l,r,tag in support if l<=low and high<r]
    overlaps=[tag for l,r,tag in support if low<r and high>=l]
    return {**result,'state':hits[0] if len(hits)==1 and len(overlaps)==1 else 'unresolved'}

cards={'top':dict(row=0),'bottom':dict(row=8),'mid':dict(row=4),
       'top_reverse':dict(row=0,order='up'),'border':dict(row=3,offset=101),
       'new_start':dict(row=6),'future_arrival':dict(row=8,arrived=170),
       'early_arrival':dict(row=8,arrived=105),'clock_reset':dict(cam_era='C6'),
       'stale_joint_clock':dict(joint_era='J3'),'clock_missing':dict(sync=False),
       'row_missing':dict(order='unknown'),'out_of_frame':dict(row=9),
       'support_missing':dict(row=0,support=()),'support_conflict':dict(row=0,support=((0,100,'old'),(80,101,'new')))}
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    grid={f'{r},{o},{u}':grade(row=r,order=o,uncertainty=u)
          for r,o,u in product(range(9),('down','up'),(0,1,3))}
    report={'scope':'synthetic-time-intervals','cards':{k:grade(**v) for k,v in cards.items()},'grid':grid}
    (d/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
