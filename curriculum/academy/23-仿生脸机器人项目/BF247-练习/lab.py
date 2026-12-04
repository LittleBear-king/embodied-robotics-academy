"""BF247: finite synthetic inverse optimization, no hardware or external input."""
import argparse
import csv
from itertools import product
from pathlib import Path

DOMAIN = range(-3, 4)
TARGET = (1, 4, 4, 1)
WEIGHTS = (0, 1, 4)
SEEDS = {
    'positive': (1, 2, 2, 1), 'negative': (-1, -2, -2, -1),
    'alternating': (1, -2, 2, -1), 'zero': (0, 0, 0, 0),
    'high': (3, 3, 3, 3), 'switch': (-3, -3, 3, 3),
}


def terms(seq):
    residual = sum((u*u-y)**2 for u, y in zip(seq, TARGET))
    jitter = sum((a-2*b+c)**2 for a, b, c in zip(seq, seq[1:], seq[2:]))
    return residual, jitter


def value(seq, weight):
    r, j = terms(seq)
    return r + weight*j


def neighbors(seq):
    return [seq[:i] + (v+d,) + seq[i+1:] for i, v in enumerate(seq)
            for d in (-1, 1) if v+d in DOMAIN]


def log(weight, ident, seq, step):
    return (weight, ident, step, *seq, *terms(seq), value(seq, weight))


def run():
    oracle_rows, runs, traces = [], [], []
    for w in WEIGHTS:
        # Complete enumeration, not early-stop at the first winner.
        tuples = list(product(DOMAIN, repeat=len(TARGET)))
        best = min(value(x, w) for x in tuples)
        winners = [x for x in tuples if value(x, w) == best]
        if (best, len(winners)) != {0:(0,16), 1:(2,2), 4:(8,2)}[w]:
            raise RuntimeError('global fixture mismatch')
        oracle_rows.extend(log(w, 'enumerated', x, 0) for x in winners)
        for ident, initial in SEEDS.items():
            state, step = initial, 0
            traces.append(log(w, ident, state, step))
            while True:
                new = min(neighbors(state), key=lambda x: (value(x, w), x))
                if value(new, w) >= value(state, w):
                    break
                state, step = new, step+1
                traces.append(log(w, ident, state, step))
            runs.append((*log(w, ident, state, step), len(tuples), len(winners),
                         value(state, w)-best, 'global_tie' if state in winners else 'local_only'))
    results = {(r[0],r[1]): r for r in runs}
    for key, expected in {
        (0,'alternating'):(0,98,0,0,'global_tie'),
        (0,'negative'):(0,2,0,0,'global_tie'),
        (1,'alternating'):(0,2,2,0,'global_tie'),
        (4,'zero'):(34,0,34,26,'local_only'),
        (4,'switch'):(36,2,44,36,'local_only'),
    }.items():
        row = results[key]
        if (*row[7:10],*row[-2:]) != expected:
            raise RuntimeError('seed fixture mismatch')
    base = 'weight,seed,step,u0,u1,u2,u3,residual,jitter,objective'
    return {
        'targets.csv': ('frame,synthetic_target', list(enumerate(TARGET))),
        'visited.csv': (base, traces),
        'winners.csv': (base, oracle_rows),
        'runs.csv': (base + ',domain_count,global_tie_count,objective_gap,result', runs),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--new-dir', type=Path)
    args = parser.parse_args()
    tables = run()
    if args.new_dir:
        args.new_dir.mkdir()
        for name, (header, rows) in tables.items():
            with (args.new_dir / name).open('x', encoding='utf8', newline='') as file:
                writer = csv.writer(file, lineterminator='\n')
                writer.writerow(header.split(','))
                writer.writerows(rows)
    print('BF247: 18 starts, 2401 sequences per weight, 16/2/2 global ties')
