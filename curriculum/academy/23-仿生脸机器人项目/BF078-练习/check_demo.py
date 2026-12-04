"""Independent exact trajectory audit; no import of generator."""
from fractions import Fraction as F
import json,sys
from pathlib import Path

DRAW=[13,15,25,9,20,30,4,17,6,24,12,27,28,21,16,6,9,25,19,7,9,28,9,3,32,7,2,15,27,12,27,5]
def req(ok,msg):
    if not ok: raise SystemExit(msg)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    req(d['lesson']=='BF078' and d['synthetic'] is True,'identity')
    req(d['contract']==dict(seed=781,randomizable=['a','b','ticks'],
              fixed=['neutral_zero','axis_identity','common_clock','linear_shape'],
              unknown=['real_material','physical_collision','real_delay'],
              domain=[1,4],joint_budget=5,component_step_bound=2),'contract')
    req(d['counts']=={'valid':34,'workspace_joint':18,'component_rate':6,
                       'workspace_joint+component_rate':6},'factor counts')
    good=d['accepted'];bad=d['rejected']
    table={tuple(r['q']):r for r in good+bad}
    req(len(good)==34 and len(bad)==30 and len(table)==64,'cardinality')
    for a in (1,2,3,4):
        for n in (1,2,3,4):
            for b in (1,2,3,4):
                q=a,b,n
                c=table[q]
                position=b<=5-a
                rate=F(a,n)<=2 and F(b,n)<=2
                e=([] if position else ['workspace_joint'])+([] if rate else ['component_rate'])
                req(c['reason']==e and (c in good)==(not e),'eligibility')
                if e:
                    req(c['trace'] is None,'no inadmissible trace')
                    continue
                v=[tuple(map(F,z)) for z in c['trace']]
                req(len(v)==n+1 and v[0]==(0,0) and v[-1]==(a,b),'endpoints')
                for j in range(1,len(v)):
                    x,y=v[j]; x0,y0=v[j-1]
                    req((x-x0,y-y0)==(F(a,n),F(b,n)) and x+y<=5 and max(x-x0,y-y0)<=2,'path')
    req(d['draws']==[dict(index=i,pool_index=x,q=good[x]['q']) for i,x in enumerate(DRAW)],'draw index')
    req(d['coverage']==dict(draws=32,unique=21,feasible=34),'draw coverage')
    req(d['extremes']==[table[q] for q in ((4,4,1),(4,1,2),(1,4,2),(4,1,1),(3,2,1),(1,1,1))],'corners')
    print('BF078: 64 combinations, 34 feasible, 21 distinct seeded samples verified')
if __name__=='__main__':main()
