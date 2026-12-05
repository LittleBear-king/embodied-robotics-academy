import json
from pathlib import Path

SPEC = {
    'odom': ('map', 'global', 'dynamic'),
    'base_link': ('odom', 'local', 'dynamic'),
    'marker': ('base_link', 'geometry', 'static'),
}


def rot(k, x, y):
    for _ in range(k % 4):
        x, y = -y, x
    return x, y


def point(t, p):
    k, x, y = t
    a, b = rot(k, *p)
    return (x + a, y + b)


def compose(a, b):
    return ((a[0] + b[0]) % 4, *point(a, b[1:]))


def inverse(t):
    k, x, y = t
    return ((-k) % 4, *rot(-k, -x, -y))


def assess(case):
    edges = {}
    for p, c, owner, kind, k, x, y in case['edges']:
        if c in edges:
            return {'status': 'duplicate_child'}
        edges[c] = ((p, owner, kind), (k, x, y))
    if edges.keys() != SPEC.keys():
        return {'status': 'scope'}
    for c, spec in SPEC.items():
        if edges[c][0] != spec:
            return {'status': 'contract'}
    if case['global_tag'] != case['local_tag'] or None in case['global_tag']:
        return {'status': 'unknown_alignment'}
    mo, ob, bm = [edges[name][1] for name in SPEC]
    mb = tuple(case['global'])
    if mo != compose(mb, inverse(ob)):
        return {'status': 'inconsistent'}
    return {
        'status':'complete_snapshot',
        'correction':list(mo),
        'origin':list(mb[1:]),
        'marker':list(point(compose(mo, ob), bm[1:])),
    }


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__ == '__main__':
    print(json.dumps({c['id']:assess(c) for c in load()}, sort_keys=True))
