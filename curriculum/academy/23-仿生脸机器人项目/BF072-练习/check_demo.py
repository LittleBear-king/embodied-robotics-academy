"""Hand traces and independent verdicts; no import of lab."""
import json,sys
from pathlib import Path

EX={
'pulse':[(0,0,0,0,0),(2,0,4,6,4),(0,2,2,0,2),(-2,0,-4,-6,-4),(0,-2,-2,0,-2)],
'reverse':[(2,0,4,6,4),(-2,2,-2,-6,-2),(2,-2,2,6,2),(0,2,2,0,2)],
'gap':[(1,None,3,3,None),(None,1,2,None,None),(-1,None,-1,-3,None),(0,-1,-1,0,-1)],
'missing_reference':[(0,0,0,0,0),(1,0,None,3,2),(0,1,1,0,1)],
}
def need(ok,msg):
    if not ok: raise SystemExit(msg)
def main():
    f=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(f.read_text())
    need(d['lesson']=='BF072' and d['synthetic'] is True,'identity')
    need(d['coefficients']=={'static':3,'history':[2,1]},'parameters')
    need(d['train']==[[0,0,0],[1,1,3],[1,0,2],[0,1,1],[-1,-1,-3]],'training')
    need(set(d['sessions'])==set(EX),'sessions')
    for name,rows in EX.items():
        fixture=[]
        for i,(u,p,ref,static,history) in enumerate(rows):
            fixture.append(dict(t=i,u=u,previous=p,ref=ref,static=static,history=history,
                                history_state='missing_current' if u is None else 'missing_previous' if p is None else 'ready',
                                paired=ref is not None and history is not None))
        need(d['sessions'][name]==fixture,name)
    need((d['opportunities'],d['paired'],d['static_own_scored'])==(16,12,14),'denominators')
    need(d['paired_mae']=={'static':'11/6','history':'0'},'paired comparison')
    need(d['pair_witness']=={'current':0,'previous':[2,-2],'reference':[2,-2],'static':[0,0]},'pair witness')
    print('BF072: 4 sessions, 16 opportunities, 12 paired hand traces verified')
if __name__=='__main__': main()
