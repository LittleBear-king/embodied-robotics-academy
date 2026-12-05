import json
from fractions import Fraction as Q
from pathlib import Path

def sub(a,b):
    return a[0]-b[0],a[1]-b[1]

def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]

def solve(points, com, weight):
    if points is None or com is None or weight is None or any(p is None for p in points):
        return ('missing',None)
    if weight <= 0:
        return ('bad_weight',None)
    a,b,c = points
    d = cross(sub(b,a),sub(c,a))
    if not d:
        return ('degenerate',None)
    wb = Q(cross(sub(com,a),sub(c,a)),d)
    wc = Q(cross(sub(b,a),sub(com,a)),d)
    wa = 1-wb-wc
    w = wa,wb,wc
    k = min(w)
    if k < 0:
        return ('outside',None)
    return ('boundary' if k == 0 else 'interior',tuple(weight*x for x in w))

def main():
    cases=json.loads(Path(__file__).with_name('cases.json').read_text())
    result={}
    for name, args in cases.items():
        status, reaction=solve(*args)
        result[name]={'status':status,'normal':list(map(str,reaction)) if reaction is not None else None}
    print(json.dumps({'actual_base_measured':False,'real_equipment_release':False,'cases':result},sort_keys=True))
if __name__=='__main__':
    main()
