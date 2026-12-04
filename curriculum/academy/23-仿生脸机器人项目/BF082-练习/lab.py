"""Paper command/state contracts, not ROS messages and no hardware."""
from argparse import ArgumentParser
import json
from pathlib import Path
SRC={'command':'trajectory','state':'observer','receipt':'executor'}

def record(role,key,**overrides):
    r=dict(kind=role,source=SRC[role],schema=2,config='paper-A',generation=4,
           clock='paper-time',axis='a',unit='paper-position',endpoint={'command':'target',
           'state':'sample','receipt':'accepted'}[role],tick=10,arrival=14,
           slot=key,value=0,valid=True)
    r.update(overrides)
    return r

def check(m):
    k=m['kind']
    if k not in SRC or SRC[k]!=m['source']:return 'source'
    if m['schema']!=2:return 'schema'
    if m['config']!='paper-A':return 'config'
    if m['generation']!=4:return 'generation'
    if m['axis']!='a' or m['unit']!='paper-position':return 'identity_unit'
    if m['clock']!='paper-time':return 'clock'
    if m['endpoint']!={'command':'target','state':'sample','receipt':'accepted'}[k]:return 'endpoint'
    if type(m['tick']) is not int or type(m['arrival']) is not int:return 'timestamp'
    if k=='state' and m['arrival']<m['tick']:return 'time_order'
    if type(m['slot']) is not int or m['slot']<0:return 'slot'
    if m['valid'] is False and m['value'] is None and k=='state':return 'unknown'
    if m['valid'] is not True or type(m['value']) is not int:return 'value'
    return 'ok'

def go():
    c=record('command',0)
    z=record('state',0)
    cases={
     'zero_state':z,'receipt_not_state':record('receipt',0),
     'state_unknown':record('state',0,valid=False,value=None),
     'default_zero_unknown':record('state',0,valid=False,value=0),
     'null_command':record('command',0,valid=False,value=None),
     'wrong_source':record('state',0,source='trajectory'),
     'old_schema':record('state',0,schema=1),
     'wrong_config':record('state',0,config='paper-B'),
     'old_generation':record('state',0,generation=3),
     'wrong_axis':record('state',0,axis='b'),
     'wrong_unit':record('state',0,unit='other-position'),
     'other_clock':record('state',0,clock='another-clock'),
     'wrong_endpoint':record('state',0,endpoint='received'),
     'no_stamp':record('state',0,tick=None),
     'backwards':record('state',0,arrival=9),
     'different_slot':record('state',1),
     'late_sample':record('state',0,tick=13,arrival=13),
     'same_tick_late_arrival':record('state',0,arrival=40),
     'kinematic_difference':record('state',0,tick=11,value=-2),
     'time_limit_equal':record('state',0,tick=12,value=1),
    }
    outcomes={}
    for name,m in cases.items():
        cert=check(m)
        if cert!='ok': reason=cert
        elif m['kind']!='state': reason='not_state'
        elif m['slot']!=c['slot']:reason='not_matched_slot'
        elif abs(m['tick']-c['tick'])>2:reason='outside_window'
        else:reason='paired'
        outcomes[name]=dict(record=m,validation=cert,result=reason,
            residual=m['value']-c['value'] if reason=='paired' else None)
    return dict(lesson='BF082',synthetic=True,ros_executed=False,reference=c,window=2,cases=outcomes)
def main():
    p=ArgumentParser();p.add_argument('--new-dir',type=Path);d=p.parse_args().new_dir
    s=json.dumps(go(),indent=2,sort_keys=True)+'\n'
    if d:
        d.mkdir();(d/'report.json').write_text(s,encoding='utf-8')
    else:print(s,end='')
if __name__=='__main__':main()
