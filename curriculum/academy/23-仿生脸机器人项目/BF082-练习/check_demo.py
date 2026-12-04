"""Independent hand expectations for frozen packet variants."""
from pathlib import Path
import json,sys
EX={
 'zero_state':('ok','paired',0),'receipt_not_state':('ok','not_state',None),
 'state_unknown':('unknown','unknown',None),'default_zero_unknown':('value','value',None),
 'null_command':('value','value',None),'wrong_source':('source','source',None),
 'old_schema':('schema','schema',None),'wrong_config':('config','config',None),
 'old_generation':('generation','generation',None),'wrong_axis':('identity_unit','identity_unit',None),
 'wrong_unit':('identity_unit','identity_unit',None),'other_clock':('clock','clock',None),
 'wrong_endpoint':('endpoint','endpoint',None),'no_stamp':('timestamp','timestamp',None),
 'backwards':('time_order','time_order',None),'different_slot':('ok','not_matched_slot',None),
 'late_sample':('ok','outside_window',None),'same_tick_late_arrival':('ok','paired',0),
 'kinematic_difference':('ok','paired',-2),'time_limit_equal':('ok','paired',1)}
OV={'default_zero_unknown':dict(valid=False),'state_unknown':dict(value=None,valid=False),
    'receipt_not_state':dict(kind='receipt',source='executor',endpoint='accepted'),
    'null_command':dict(kind='command',source='trajectory',endpoint='target',valid=False,value=None),
    'wrong_source':dict(source='trajectory'),'old_schema':dict(schema=1),'wrong_config':dict(config='paper-B'),
    'old_generation':dict(generation=3),'wrong_axis':dict(axis='b'),'wrong_unit':dict(unit='other-position'),
    'other_clock':dict(clock='another-clock'),'wrong_endpoint':dict(endpoint='received'),'no_stamp':dict(tick=None),
    'backwards':dict(arrival=9),'different_slot':dict(slot=1),'late_sample':dict(tick=13,arrival=13),
    'same_tick_late_arrival':dict(arrival=40),'kinematic_difference':dict(tick=11,value=-2),
    'time_limit_equal':dict(tick=12,value=1)}
def req(ok,why):
    if not ok: raise SystemExit(why)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    req((d['lesson'],d['synthetic'],d['ros_executed'],d['window'])==('BF082',True,False,2),'scope')
    state=dict(kind='state',source='observer',schema=2,config='paper-A',generation=4,
        clock='paper-time',axis='a',unit='paper-position',endpoint='sample',tick=10,arrival=14,
        slot=0,value=0,valid=True)
    req(d['reference']==dict(state,kind='command',source='trajectory',endpoint='target'),'reference')
    req(d['cases'].keys()==EX.keys(),'coverage')
    for name,(valid,end,res) in EX.items():
        req(d['cases'][name]==dict(record=dict(state,**OV.get(name,{})),validation=valid,result=end,residual=res),name)
    print('BF082: 20 independent contract cards; zero, null, clock, role and version split verified')
if __name__=='__main__':main()
