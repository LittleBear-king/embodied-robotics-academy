import argparse
from fractions import Fraction as F
import json
from pathlib import Path


def cut(x, y, n, mu):
    if min(n, mu) < 0:
        return None
    r = mu * n
    margins = (r - abs(x) - abs(y), r*r - x*x - y*y, r-max(abs(x), abs(y)))
    return {'pass': [v >= 0 for v in margins], 'margins': list(map(str, margins))}


def interval(x, y, lo, hi, mu):
    if min(lo, mu) < 0 or hi < lo:
        return None
    score = x*x + y*y
    if score <= (mu*lo)**2:
        return 'all'
    if score > (mu*hi)**2:
        return 'none'
    return 'mixed'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    out = parser.parse_args().out
    u = F(1, 2)
    x, y = F(9, 5), F(12, 5)
    fixed = [(1,1,6,u), (2,2,6,u), (3,3,6,u), (x,y,6,u), (3,0,6,u),
             (4,0,6,u), (0,0,-6,u), (0,0,0,u), (0,1,0,u), (0,1,6,0),
             (0,0,6,-u), (4,4,12,u), (6,1,1,u)]
    uncertain = [(2,1,4,6,u), (1,1,4,6,u), (3,2,4,6,u), (2,0,4,6,u),
                 (3,0,4,6,u), (0,0,-1,2,u), (1,0,6,4,u), (0,0,4,6,-u)]
    cube = range(-8, 9)
    out.mkdir()
    record = {'model':'paper-circular-coulomb-v1',
              'fixed':[cut(*args) for args in fixed],
              'intervals':[interval(*args) for args in uncertain],
              'grid':[cut(F(x,2),F(y,2),F(n,2),u)['pass']
                      for n in range(13) for x in cube for y in cube],
              'interval_grid':[interval(F(x,2),F(y,2),lo,hi,u)
                               for lo in range(7) for hi in range(lo,7)
                               for x in range(-5,6) for y in range(-5,6)]}
    (out/'report.json').write_text(json.dumps(record, separators=(',', ':'))+'\n',
                                   encoding='utf-8')


if __name__ == '__main__':
    main()
