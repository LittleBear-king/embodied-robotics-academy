import json
from pathlib import Path
import sys

expected = {
 'tiny_clear': '10110', 'wide': '00000', 'meaningful': '11000',
 'lower_touches': '10000', 'upper_touches': '10100', 'equivalent': '00110',
 'harm_touches': '00100', 'harm': '00101', 'inverted': None}
keys = ('positive','benefit','exclude_strict_benefit','equivalence','harm')
r = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if (r['unit'], r['margin_benefit'], r['margin_harm_abs']) != ('difference_in_success_fraction','1/20','1/40'):
    raise SystemExit('contract')
if set(r['cases']) != set(expected):
    raise SystemExit('case inventory')
for name, bits in expected.items():
    rec = r['cases'][name]
    if bits is None:
        ok = rec == {'status':'invalid_interval'}
    else:
        ok = rec == {'status':'ok', **dict(zip(keys, (b=='1' for b in bits)))}
    if not ok:
        raise SystemExit(f'case {name}: {rec}')
# Triangular counts: intervals in positive ticks [1,6], benefit [5,6],
# exclude benefit [-4,4], strict band [-1,3], harm [-4,-3].
target = dict(zip(keys, (21,3,45,15,3)))
if (r['grid_size'],r['grid_totals'],r['cost_sensitivity']) != (66,target,['1/20','1/10','1/40','3/40']):
    raise SystemExit('grid or costs')
print('9 manual cases and 66 grid intervals verified by triangular counts')
