import unittest
from itertools import groupby,product
from model import account,fixture

class TestArena(unittest.TestCase):
    def test_fixed(self):
        f=fixture(); modes=f.pop("modes")
        same=dict(payload=10,occupied=16,internal=6,free=48,retain=64)
        self.assertEqual(account(**f,live=modes["packed"]),dict(same,largest=48,fits=True,eligible=48,after_model_release=16))
        self.assertEqual(account(**f,live=modes["spread"]),dict(same,largest=24,fits=False,eligible=32,after_model_release=32))
        for bad in ([0,0],[8],[-1],[True]):
            with self.assertRaises(ValueError):
                account(**f,live=bad)

    def test_grid(self):
        for bits,width,probe in product(range(256),range(1,9),range(8,65,8)):
            chosen=[i for i in range(8) if bits>>i&1]
            fields=account(64,16,8,width,probe,chosen)
            used={b for i in chosen for b in range(i*8,i*8+8)}
            empty=[n for n in range(0,64,16) if set(range(n,n+16)).isdisjoint(used)]
            runs=[sum(1 for _ in g) for k,g in groupby(n not in used for n in range(64)) if k]
            self.assertEqual((fields["largest"],fields["fits"],fields["eligible"]),
                             (max(runs,default=0),max(runs,default=0)>=probe,16*len(empty)))
            self.assertEqual(fields["payload"]+fields["internal"]+fields["free"],64)
