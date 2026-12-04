import json
from pathlib import Path
import sys

r = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
selectable = 2**4 - 1
tail = 2**2
expect = {'worlds':2**4*tail, 'selected':selectable*tail,
          'proper':selectable, 'mixed':selectable*(tail//2), 'recycled':selectable*tail}
if r['toy'] != expect:
    raise SystemExit('product counts')
plans = [(e,c,s) for c, pairs in [(2, [(1,10),(2,8),(3,6),(4,4),(5,2),(6,0)]),
                                (3, [(1,6),(2,4),(3,2),(4,0)]),
                                (4, [(1,2),(2,0)])] for e,s in pairs]
if [tuple(p) for p in r['plans']] != plans:
    raise SystemExit('paper plans')
print('64 worlds by product dimensions; 12 allocations by paper residuals')
