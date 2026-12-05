from json import loads
from pathlib import Path
from sys import argv
from xml.etree.ElementTree import fromstring

def record(name,points,p,c,conditional,undefined,tail):
    return dict(id=name,status='descriptive',pairs=points,failure=p,cost=c,
                conditional_failure_cost={'defined_worlds_can_have':conditional,'undefined_possible':undefined},
                exceeds_four=tail)
def blocked(name,status):
    return {**dict.fromkeys(('pairs','failure','cost','conditional_failure_cost','exceeds_four')), 'id':name,'status':status}
paper=[
 record('A',[['1/4','1/4']],['1/4','1/4'],['1/4','1/4'],['1'],False,['0','0']),
 record('B',[['1/8','1']],['1/8','1/8'],['1','1'],['8'],False,['1/8','1/8']),
 record('C',[['1/8','1/4'],['1/4','3/8'],['1/4','11/8'],['3/8','3/2']],['1/8','3/8'],['1/4','3/2'],
        sorted(['2','3/2','11/2','4']),False,['0','1/8']),
 record('D',[['0','0']],['0','0'],['0','0'],[],True,['0','0']),
 blocked('E','invalid'),blocked('F','incomparable'),
]
p=Path(argv[1])
if loads(p.read_text(encoding='utf-8'))!={'cases':paper}:
    raise SystemExit('X097 independent paper oracle mismatch')
chart=fromstring(p.with_name('risk.svg').read_text(encoding='utf-8'))
want={('300','230'),('188','146'),('188','230'),('300','216'),('300','104'),('412','90'),('76','258')}
actual={(item.get('cx'),item.get('cy')) for item in chart.iter('{http://www.w3.org/2000/svg}circle')}
if actual!=want or len(list(chart.iter('{http://www.w3.org/2000/svg}circle')))!=7:
    raise SystemExit('X097 independent chart oracle mismatch')
print('X097 paper and chart oracles passed')
