import hashlib
from fractions import Fraction as F
from pathlib import Path
import json


def reveal(contract, data):
    if hashlib.sha256(data).hexdigest()!=contract['truth_sha']:
        raise ValueError('reference digest does not match')
    return json.loads(data)


def average(v):
    return sum(v)/F(len(v)) if v else None


def assess(contract,truth,estimate):
    if not contract.get('era') or truth.get('era')!=contract['era'] or estimate.get('era')!=contract['era']:
        return {'state':'incomparable_era'}
    ticks=contract['times']
    dt=contract['span']
    if dt<=0 or len(set(ticks))!=len(ticks):
        return {'state':'invalid_contract'}
    gs=truth['positions']
    es=estimate['points']
    signed,widths={},{}
    missing_ref=missing_est=missing_width=inside=0
    for t in ticks:
        g=gs.get(str(t))
        x,w=es.get(str(t),(None,None))
        if g is None:
            missing_ref+=1
            continue
        if x is None:
            missing_est+=1
            continue
        signed[t]=F(x)-F(g)
        if w is None or F(w)<0:
            missing_width+=1
            continue
        widths[t]=F(w)
        inside+=abs(signed[t])<=widths[t]
    tickset=set(ticks)
    pairs=[(t,t+dt) for t in ticks if t+dt in tickset]
    rel=[abs(signed[j]-signed[i]) for i,j in pairs if i in signed and j in signed]
    return {'state':'scored','planned_points':len(ticks),'absolute_points':len(signed),
            'missing_reference':missing_ref,'missing_estimate':missing_est,'missing_width':missing_width,
            'planned_pairs':len(pairs),'relative_pairs':len(rel),'relative_mae':average(rel),
            'relative_max':max(rel) if rel else None,'absolute_mae':average(list(map(abs,signed.values()))),
            'coverage_points':len(widths),'cover':inside,'miss':len(widths)-inside,
            'unknown_coverage':len(ticks)-len(widths),'coverage_known':F(inside,len(widths)) if widths else None,
            'mean_halfwidth':average(list(widths.values()))}


def load():
    folder=Path(__file__).parent
    return json.loads((folder/'contract.json').read_text()),(folder/'truth.json').read_bytes(),json.loads((folder/'estimates.json').read_text())


if __name__=='__main__':
    c,b,es=load()
    g=reveal(c,b)
    print(json.dumps({'truth_sha':c['truth_sha'],'reports':{key:assess(c,g,value) for key,value in es.items()}},
                     default=str,sort_keys=True))
