"""Independent fixed differences and endpoint evidence."""
from pathlib import Path
import json,sys
EX={
'state_resume':('observed',{},'ready',2,['5','21/4','11/2','23/4','6']),
'state_zero':('observed',{'value':0},'ready',2,['0','3/2','3','9/2','6']),
'entry_resume':('reenter',{'value':0,'kind':'entry_complete'},'ready',0,['0','1','2','3','4','5','6']),
'no_pose':('observed',None,'missing_evidence',None,None),
'old_pose':('observed',{'stamp':13},'outside_evidence_window',None,None),
'future_pose':('observed',{'stamp':19},'outside_evidence_window',None,None),
'wrong_epoch':('observed',{'generation':3},'wrong_identity',None,None),
'wrong_segment':('observed',{'segment':'segment-B'},'wrong_identity',None,None),
'wrong_config':('observed',{'config':'paper-v2'},'wrong_identity',None,None),
'receipt_not_pose':('observed',{'kind':'command_receipt'},'wrong_evidence_kind',None,None),
'entry_without_receipt':('reenter',{'value':0},'wrong_evidence_kind',None,None),
'entry_wrong_anchor':('reenter',{'value':1,'kind':'entry_complete'},'wrong_entry_anchor',None,None),
}
def req(ok,why):
    if not ok:raise SystemExit(why)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    req((d['lesson'],d['synthetic'],d['ros_executed'],d['identity'],d['duration'],d['clock'])==
        ('BF085',True,False,[4,'segment-A','paper-v1'],6,[10,12,18]),'identity')
    req(d['pause_snapshots']==[[12,2],[14,2],[17,2],[18,2]] and d['naive_wall_phase']==6,'cursor hold')
    req(d['cases'].keys()==EX.keys(),'coverage')
    base=dict(value=5,stamp=17,kind='pose_sample',generation=4,segment='segment-A',config='paper-v1')
    for name,(m,l,v,p,t) in EX.items():
        x=d['cases'][name]
        trace=None if t is None else [dict(wall=18+i,phase=p+i,reference=q) for i,q in enumerate(t)]
        req(x==dict(mode=m,evidence=None if l is None else dict(base,**l),
            decision=dict(saved=2,resume_cursor=p,first=t[0] if t else None,trace=trace,verdict=v)),name)
    print('BF085: 12 resume cards, two strategies, frozen cursor and separate anchors verified')
if __name__=='__main__':main()
