from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import combinations_with_replacement
import json
from pathlib import Path

D = F(1, 20)
H = F(1, 40)
cases = {
    'tiny_clear': (1, 3), 'wide': (-1, 7), 'meaningful': (5, 8),
    'lower_touches': (4, 8), 'upper_touches': (1, 4),
    'equivalent': (-1, 3), 'harm_touches': (-3, -2),
    'harm': (-5, -3), 'inverted': (8, 5),
}

def classify(l, u):
    if l > u:
        return {'status': 'invalid_interval'}
    return {'status': 'ok', 'positive': l > 0, 'benefit': l > D,
            'exclude_strict_benefit': u <= D, 'equivalence': l > -H and u < D,
            'harm': u < -H}

def scaled(pair):
    return classify(*(F(x, 80) for x in pair))

def run():
    grid = [scaled(p) for p in combinations_with_replacement(range(-4, 7), 2)]
    totals = {k: sum(row[k] for row in grid) for k in grid[0] if k != 'status'}
    sensitivity = [str(F(c, 200 * v)) for c, v in [(20,2), (20,1), (20,4), (30,2)]]
    return {'unit':'difference_in_success_fraction','margin_benefit':str(D),
            'margin_harm_abs':str(H), 'cases': {k: scaled(p) for k,p in cases.items()},
            'grid_size':len(grid),'grid_totals':totals,'cost_sensitivity':sensitivity}

if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('--new-dir', type=Path, required=True)
    d = p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
