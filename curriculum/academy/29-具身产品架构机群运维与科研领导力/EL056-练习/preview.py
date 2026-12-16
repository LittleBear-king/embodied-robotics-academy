import csv
import json
from fractions import Fraction

from pathlib import Path

HEADER = ['case','device','snapshot_device','schema','mode','state',
          'tenths','matching_generation','paired_contract']
ZERO = 100
DIVISOR = 5
RANGE = 10


def load():
    with Path(__file__).with_name('matrix.csv').open(newline='', encoding='utf-8') as f:
        rows = list(csv.reader(f))
    if not rows or rows[0] != HEADER:
        raise ValueError('schema of classroom fixture')
    records = [(i,d,sd,int(v),m,s,int(q),int(g),int(p)) for i,d,sd,v,m,s,q,g,p in rows[1:]]
    if (len({r[0] for r in records}) != len(records) or
        any(not -10000<=r[6]<=10000 or r[7] not in (0,1) or r[8] not in (0,1)
            for r in records)):
        raise ValueError('fixture limits')
    return records


def paper(row):
    i,d,sd,v,m,s,q,g,p = row
    code = Fraction(ZERO-q,DIVISOR)
    if d != sd:
        state = 'wrong-device'
    elif not g:
        state = 'wrong-generation'
    elif not p:
        state = 'no-paired-contract'
    elif v != 2:
        state = 'unknown-schema'
    elif m != 'quiet':
        state = 'unsupported-mode'
    elif s != 'idle':
        state = 'unproven-state'
    elif code.denominator != 1:
        state = 'noninteger-code'
    elif abs(code) > RANGE:
        state = 'outside-legacy-range'
    else:
        return ('paper-review-only',int(code))
    return (state,None)


def lookup(rows):
    encoding = {ZERO - DIVISOR * k: k for k in range(-RANGE, RANGE + 1)}
    result = []
    for _, device, archived, schema, mode, state, value, generation, contract in rows:
        checks = (
            ("wrong-device", device == archived),
            ("wrong-generation", generation == 1),
            ("no-paired-contract", contract == 1),
            ("unknown-schema", schema == 2),
            ("unsupported-mode", mode == "quiet"),
            ("unproven-state", state == "idle"),
            ("noninteger-code", value % DIVISOR == ZERO % DIVISOR),
            ("outside-legacy-range", value in encoding),
        )
        first_failure = next((label for label, ok in checks if not ok), None)
        result.append((first_failure, None) if first_failure else
                      ("paper-review-only", encoding[value]))
    return result


def need(ok, label):
    if not ok:
        raise RuntimeError(label)


def main():
    rows = load()
    out = [paper(r) for r in rows]
    need(out == lookup(rows) == lookup(rows[::-1])[::-1], 'independent calculations')
    expected = [('paper-review-only',2),('noninteger-code',None),('outside-legacy-range',None),
                ('unsupported-mode',None),('unproven-state',None),('wrong-device',None),
                ('wrong-generation',None),('no-paired-contract',None),('unknown-schema',None),
                ('paper-review-only',10)]
    need(out == expected, 'hand witnesses')
    for row, (_,q) in zip(rows,out,strict=True):
        if q is not None:
            need(ZERO-DIVISOR*q == row[6], 'exact round trip of the synthetic scalar')
    confounded = ('confounded', 'A', 'B', 3, 'other', 'unknown', 93, 0, 0)
    negative_endpoint = ('negative-endpoint', 'A', 'A', 2, 'quiet', 'idle', 150, 1, 1)
    over_endpoint = ('over-endpoint', 'A', 'A', 2, 'quiet', 'idle', 155, 1, 1)
    gap = ('gap', 'A', 'A', 2, 'quiet', 'idle', 149, 1, 1)
    negatives = [confounded, negative_endpoint, over_endpoint, gap]
    need([paper(r) for r in negatives] == lookup(negatives) ==
         [('wrong-device', None), ('paper-review-only', -10),
          ('outside-legacy-range', None), ('noninteger-code', None)],
         'priority and opposite edge controls')
    print(json.dumps({'synthetic':True,'execution_connected':False,'release_or_restore_allowed':False,
                      'matrix':{row[0]:result for row,result in zip(rows,out,strict=True)}},sort_keys=True))


if __name__ == '__main__':
    main()
