from itertools import permutations,product
import unittest
from order import qualify

NODES=("map","tx","rx","facade")
EDGES=(("map","tx"),("map","rx"),("tx","facade"),("rx","facade"))

class Start(unittest.TestCase):
    def test_all_orders(self):
        good={("map","tx","rx","facade"),("map","rx","tx","facade")}
        for sample in permutations(NODES):
            status,_=qualify(NODES,EDGES,sample)
            self.assertEqual(status,"fits" if sample in good else "order-conflict")

    def test_partial(self):
        for bits in product((False,True),repeat=4):
            prefix=tuple(x for x,b in zip(NODES,bits) if b)
            got=qualify(NODES,EDGES,prefix)
            self.assertEqual(got,("fits" if all(bits) else "missing",
                                  tuple(x for x,b in zip(NODES,bits) if not b)))
        self.assertEqual(qualify(NODES,EDGES,("rx","map")),
                         ("order-conflict",(("map","rx"),)))

    def test_graph_changes(self):
        self.assertEqual(qualify(NODES,EDGES+(("facade","map"),),NODES),
                         ("cycle",()))
        self.assertEqual(qualify(NODES,(),tuple(reversed(NODES))),("fits",()))

    def test_schema(self):
        for nodes,edges,events in (
            (NODES+("map",),EDGES,NODES),
            (NODES,EDGES+(("unknown","map"),),NODES),
            (NODES,EDGES+EDGES[:1],NODES),
            (NODES,EDGES,("map","map")),
            (NODES,EDGES,("absent",)),
        ):
            with self.assertRaises(ValueError):
                qualify(nodes,edges,events)
