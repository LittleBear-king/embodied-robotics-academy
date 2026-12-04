"""Frozen semantic replay, independent hand expectations."""
import json,sys
from pathlib import Path
EX={'absent_required_dest':'missing_required_destination','missing_required_source':'missing_required_source',
    'duplicate_alias':'duplicate_semantic_channel','unknown_channel':'unknown_channel',
    'wrong_version':'version','same_name_wrong_id':'identity','wrong_unit':'unit',
    'broken_sequence':'sequence','nonzero_optional_lost':'nonneutral_optional_loss',
    'duplicate_destination':'destination_layout'}
OV={
  'absent_optional_dest':({}, {'channels':['lift_v2','pucker_v2']}),
  'absent_required_dest':({}, {'channels':['lift_v2','accent_v2']}),
  'missing_required_source':({'channels':{'lift':[0,2,0]}},{}),
  'wrong_version':({}, {'asset':'paper-v3'}),
  'same_name_wrong_id':({}, {'identity':'expression-08'}),
  'wrong_unit':({}, {'unit':'other'}),
  'broken_sequence':({'channels':{'lift':[0,2,0],'round':[1,0]}},{}),
  'duplicate_destination':({}, {'channels':['lift_v2','pucker_v2','lift_v2']}),
}
def need(ok,k):
    if not ok:raise SystemExit(k)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    need((d['lesson'],d['synthetic'],d['hardware_used'])==('BF086',True,False),'scope')
    rules=dict(identity='expression-07',unit='paper_weight',slots=[0,1,2],
               aliases={'lift':'lift_v2','round':'pucker_v2','accent':'accent_v2'},
               required=['lift_v2','pucker_v2'],optional_defaults={'accent_v2':0})
    rules.update({'from':'paper-v1','to':'paper-v2'})
    need(d['rules']==rules,'rules')
    meta=dict(display='smile',identity='expression-07',unit='paper_weight')
    src=dict(meta,asset='paper-v1',channels={'lift':[0,2,0],'round':[1,0,1]})
    dst=dict(meta,asset='paper-v2',channels=['pucker_v2','accent_v2','lift_v2'])
    origin={'lift_v2':'source:lift','pucker_v2':'source:round'}
    e={**EX,'approved_default':'mapped','explicit_optional':'mapped','absent_optional_dest':'degraded_optional'}
    need(d['cases'].keys()==e.keys(),'cases')
    for k,s in e.items():
        row=d['cases'][k]
        a,b=OV.get(k,({},{ }))
        if k in ('explicit_optional','nonzero_optional_lost'):a=dict(channels={**src['channels'],'accent':[1,0,1]})
        if k=='nonzero_optional_lost':b=OV['absent_optional_dest'][1]
        if k=='unknown_channel':a=dict(channels={**src['channels'],'old_spare':[0,0,0]})
        if k=='duplicate_alias':a=dict(channels={**src['channels'],'lift_v2':[0,2,0]})
        need(row['source']==dict(src,**a) and row['target']==dict(dst,**b),k+' input')
        if k in EX: r=dict(status=s,trace=None,provenance={})
        else:
            values={'approved_default':[[1,0,0],[0,0,2],[1,0,0]],'explicit_optional':[[1,1,0],[0,0,2],[1,1,0]],
                    'absent_optional_dest':[[0,1],[2,0],[0,1]]}[k]
            v={'approved_default':'approved_default','explicit_optional':'source:accent','absent_optional_dest':'absent_optional'}[k]
            r=dict(status=s,trace=[dict(slot=i,values=z) for i,z in enumerate(values)],provenance=dict(origin,accent_v2=v))
            for i,z in enumerate(values):
                semantic=dict(zip(row['target']['channels'],z))
                need((semantic['lift_v2'],semantic['pucker_v2'])==([0,2,0][i],[1,0,1][i]),k+' semantic witness')
        need(row['result']==r,k+' result')
    print('BF086: 13 cards, 3 migration paths and 10 independent refusals')
if __name__=='__main__':main()
