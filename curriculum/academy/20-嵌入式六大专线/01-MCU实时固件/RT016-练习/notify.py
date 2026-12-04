import unittest


def counter(capacity, actions):
    if type(capacity) is not int or capacity<1:
        raise ValueError("invalid capacity")
    n=0
    trace=[]
    for action in actions:
        if action=="give":
            label="full" if n==capacity else "stored"
            n+=label=="stored"
        elif action=="take":
            label="taken" if n else "empty"
            n-=label=="taken"
        else:
            raise ValueError("unknown token action")
        trace.append((label,n))
    return trace


def flags(actions):
    bits=0
    trace=[]
    for op,want in actions:
        if type(want) is not int or want not in (1,2,3):
            raise ValueError("invalid condition mask")
        present=bits&want
        if op=="set":
            label=("coalesced",0) if present==want else ("set",want&~bits)
            bits|=want
        elif op in ("any","all"):
            met=bool(present) if op=="any" else present==want
            label=("taken",present) if met else ("empty",0)
            if met:
                bits &= ~present
        else:
            raise ValueError("unknown flag action")
        trace.append((*label,bits))
    return trace


class Tests(unittest.TestCase):
    def test_duplicate_production(self):
        self.assertEqual(counter(2,["give","give","take","take"]),
                         [("stored",1),("stored",2),("taken",1),("taken",0)])
        self.assertEqual(flags([("set",1),("set",1),("any",1),("any",1)]),
                         [("set",1,1),("coalesced",0,1),("taken",1,0),("empty",0,0)])

    def test_partial_and_unrelated(self):
        self.assertEqual(flags([("set",1),("all",3),("set",2),("any",1),("all",2)]),
                         [("set",1,1),("empty",0,1),("set",2,3),("taken",1,2),("taken",2,0)])
        self.assertEqual(flags([("set",1),("set",2),("any",3)])[-1],("taken",3,0))

    def test_saturation_and_validation(self):
        self.assertEqual(counter(1,["give","give","take","take"]),
                         [("stored",1),("full",1),("taken",0),("empty",0)])
        with self.assertRaises(ValueError):
            flags([("set",0)])
        with self.assertRaises(ValueError):
            counter(0,["give"])


if __name__=="__main__":
    unittest.main(verbosity=2)
