"""Fixed reference traces and independent legal step verification."""
from fractions import Fraction
from pathlib import Path
import json,sys
EX={'paper-B':([(1,1,1,1),(1,1,1,2),(1,1,1,3),(-1,0,-1,2),(-1,0,None,None),(-1,0,-1,1)],
                [[0]*6,[1,2,2,1,1,0],[1,2,3,2,2,1]],[9,3,0]),
    'paper-C':([(0,1,1,1),(0,0,1,0),(-1,1,-1,0),(-1,0,-1,-1),(1,0,1,0)],
                [[0]*5,[0,0,-1,-2,-1],[1,1,0,-1,0]],[2,4,1])}
MODES=('zero','turn_only','learned')
def need(ok,msg):
    if not ok: raise SystemExit(msg)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    need((d['lesson'],d['synthetic'],d['weights'],d['observed_servo'])==('BF077',True,[2,1,1],False),'meta')
    need(d['contract']=={'reset':0,'position':[-3,3],'max_step':1,'unknown':'hold_ref_no_score'},'contract')
    need(d['train']=={'paper-A':[[1,0,0,2],[0,1,0,1],[0,0,1,1],[-1,1,-1,-2],[0,0,0,0]]},'train')
    need(d['holdout'].keys()==EX.keys() and d['scores'].keys()==EX.keys(),'speaker split')
    for s,(sr,output,err) in EX.items():
        rows=d['holdout'][s]
        need(len(rows)==len(sr),s+' coverage')
        scorecount=0
        sums=dict.fromkeys(MODES,0)
        for t,(a,b,c,y) in enumerate(sr):
            data=rows[t]; ok=c is not None
            need((data['t'],data['cues'],data['target'],data['eligible'],data['actual_position'],data['state'])==
                 (t,[a,b,c],y,ok,None,'reference_only'),s+' endpoint')
            for k,r,want in zip(MODES,(0,2*a,2*a+b+(c or 0)),output):
                step=data[k]; z=want[t]; prev=want[t-1] if t else 0
                expected_pos=sorted([-3,r,3])[1] if ok else None
                need(step==dict(raw=r if ok else None,after_position=expected_pos,reference=z,
                                position_limited=ok and r!=expected_pos,
                                rate_limited=ok and z!=expected_pos),s+':'+k)
                need(-3<=z<=3 and abs(z-prev)<=1,s+' bounds')
                if ok: sums[k]+=abs(y-z)
            if ok: scorecount+=1
        need(list(sums.values())==err and d['scores'][s]==
             dict(planned=len(sr),scored=scorecount,abs_sum=sums,
                  mae={k:str(Fraction(v,scorecount)) for k,v in sums.items()}),s+' score')
    print('BF077: 3 reference methods, 2 fictional held-out speakers, 11 opportunities checked')
if __name__=='__main__':main()
