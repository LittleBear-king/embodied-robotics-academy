"""Hand objectives plus independent elimination of y."""
import json,sys
from pathlib import Path
EX={'shared_projection':(4,[0,4,0,4],None,[48,28,16,12,16],[[3,1]]),
    'secondary_view':(4,[0,4,0,4],0,[16],[[2,2]]),
    'cost_tie':(2,[0,4,0,4],None,[12,4,4],[[1,1],[2,0]]),
    'bounded':(4,[0,2,0,4],None,[48,28,16],[[2,2]]),
    'unreachable':(9,[0,4,0,4],None,[],[]),
    'incompatible_view':(4,[0,4,0,4],1,[],[])}
def req(ok,msg):
    if not ok: raise SystemExit(msg)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    req((d['lesson'],d['synthetic'],d['projection'],d['hidden'],d['cost'],d['tie_break'])==
        ('BF073',True,'x+y','x-y','x^2+3y^2','lexicographic_only'),'contract')
    req(d['cases'].keys()==EX.keys(),'case set')
    for name,(t,b,z,cost,choices) in EX.items():
        xs=list(range(max(b[0],t-b[3]),min(b[1],t-b[2])+1))
        if z is not None: xs=[x for x in xs if 2*x==t+z]
        exp=[dict(axes=[x,t-x],projection=t,depth=2*x-t,effort=c) for x,c in zip(xs,cost)]
        req(len(xs)==len(cost),name+' hand table')
        stat='no_exact_candidate' if not choices else 'tied' if len(choices)>1 else 'unique_cost_choice'
        req(d['cases'][name]==dict(target=t,bounds=b,depth=z,candidates=exp,
            min_effort=min(cost,default=None),minimizers=choices,chosen=choices[0] if choices else None,status=stat),name)
    print('BF073: 6 inverse cases, 12 exact candidates and refusal/tie verified')
if __name__=='__main__': main()
