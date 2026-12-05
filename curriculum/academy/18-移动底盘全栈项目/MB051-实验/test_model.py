from copy import deepcopy
from itertools import product
import unittest

from model import assess, compose, inverse, load

EX = ((1,0),(0,1),(-1,0),(0,-1))
EY = ((0,1),(-1,0),(0,-1),(1,0))
PROBES = ((0,0),(1,0),(0,1),(-2,7))


def oracle(t, p):
    r, x, y = t
    u, v = p
    return x + EX[r][0]*u + EY[r][0]*v, y + EX[r][1]*u + EY[r][1]*v


class Tests(unittest.TestCase):
    def test_good(self):
        a, b = load()
        self.assertEqual(assess(a), dict(status='complete_snapshot',correction=[1,9,-3],origin=[8,2],marker=[7,4]))
        self.assertEqual(assess(b), dict(status='complete_snapshot',correction=[1,12,-3],origin=[11,3],marker=[10,5]))

    def test_rejections(self):
        a=load()[0]
        mutations = [
            ('duplicate_child', lambda t:t['edges'].append(['odom','base_link','backup','dynamic',0,5,1])),
            ('contract', lambda t:t['edges'][1].__setitem__(0,'map')),
            ('contract', lambda t:t['edges'][1].__setitem__(2,'global')),
            ('contract', lambda t:t['edges'][2].__setitem__(3,'dynamic')),
            ('scope', lambda t:t['edges'].pop()),
            ('unknown_alignment', lambda t:t['local_tag'].__setitem__(2,19)),
            ('unknown_alignment', lambda t:t['local_tag'].__setitem__(1,'o2')),
            ('unknown_alignment', lambda t:[t[key].__setitem__(2,None) for key in ('local_tag','global_tag')]),
            ('inconsistent', lambda t:t['edges'][0].__setitem__(5,3)),
        ]
        for expected, mutate in mutations:
            t=deepcopy(a)
            mutate(t)
            self.assertEqual(assess(t), {'status':expected})

    def test_inverse_by_basis(self):
        for m, o, mx, my, ox, oy in product(range(4),range(4),range(-1,2),range(-1,2),range(-1,2),range(-1,2)):
            mb, ob = (m,mx,my), (o,ox,oy)
            mo = compose(mb, inverse(ob))
            for p in PROBES:
                self.assertEqual(oracle(mo,oracle(ob,p)), oracle(mb,p))
            # Independent uniqueness certificate from the two basis images.
            g0, gx, gy = [oracle(mb,p) for p in PROBES[:3]]
            via = [oracle(mo,oracle(ob,p)) for p in PROBES[:3]]
            self.assertEqual(via, [g0,gx,gy])


if __name__ == '__main__':
    unittest.main()
