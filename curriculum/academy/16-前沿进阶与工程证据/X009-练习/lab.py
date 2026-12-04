from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path

def toy():
    counts = dict(worlds=0, selected=0, proper=0, mixed=0, recycled=0)
    for row in product((-1, 1), repeat=6):
        counts['worlds'] += 1
        choose, verify = row[:4], row[4:]
        idx = next((i for i,v in enumerate(choose) if v == 1), None)
        if idx is None:
            continue
        counts['selected'] += 1
        counts['proper'] += verify == (1, 1)
        counts['mixed'] += choose[idx] == verify[0] == 1
        counts['recycled'] += choose[idx] == 1
    return counts

def plans():
    return [[e,c,26-(2*e+4*c+6)] for c in range(2,7) for e in range(1,14)
            if 2*e+4*c+6<=26]

if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('--new-dir', type=Path, required=True)
    path = p.parse_args().new_dir
    path.mkdir()
    (path/'report.json').write_text(json.dumps({'toy':toy(),'plans':plans()}, sort_keys=True,indent=2)+'\n',encoding='utf-8')
