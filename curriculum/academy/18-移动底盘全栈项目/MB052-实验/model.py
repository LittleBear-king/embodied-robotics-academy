import json
from pathlib import Path

BASIS = ((1,0,0),(0,1,0),(0,0,1))


def axis(key):
    if key not in ('+x','+y','+z','-x','-y','-z'):
        raise ValueError(key)
    sign = -1 if key[0] == '-' else 1
    return tuple(sign*x for x in BASIS['xyz'.index(key[1])])


def cross(a,b):
    x,y,z = a
    p,q,r = b
    return (y*r-z*q,z*p-x*r,x*q-y*p)


def valid(columns):
    return len(columns) == 3 and cross(*columns[:2]) == columns[2]


def apply(columns, v):
    return tuple(sum(a*b for a,b in zip(row,v)) for row in zip(*columns))


def assess(case):
    if case.get('meaning') != 'specific_force' or case.get('units') != 'classroom':
        return {'status':'semantic_mismatch'}
    try:
        columns = tuple(map(axis, case['columns']))
    except ValueError:
        return {'status':'not_rigid_rotation'}
    if not valid(columns):
        return {'status':'not_rigid_rotation'}
    force, rates = case.get('force'), case.get('rates')
    if force is None or rates is None or len(force) != 3 or len(rates) != 3 or any(x is None or len(x) != 3 for x in rates):
        return {'status':'incomplete'}
    gravity = apply(columns, force)
    rotations = tuple(apply(columns,v) for v in rates)
    force_ok = gravity == (0,0,10)
    axes_ok = [obs == ref for obs,ref in zip(rotations, BASIS)]
    return {'status':'consistent' if force_ok and all(axes_ok) else 'inconsistent',
            'force_ok':force_ok,'axes_ok':axes_ok,'force_B':gravity,'rates_B':rotations}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__ == '__main__':
    print(json.dumps({c['id']:assess(c) for c in load()},sort_keys=True))
