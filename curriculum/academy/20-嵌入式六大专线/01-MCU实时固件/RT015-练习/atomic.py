from itertools import product
import unittest


def words(length=4):
    return (''.join(s) for s in product('AB',repeat=length) if s.count('A')==length//2)


def replay(order, *, contract, whole=False):
    if (contract not in ('increment','reserve','publish')
            or any(c not in 'AB' for c in order)
            or order.count('A')!= (1 if whole else 2)
            or order.count('B')!= (1 if whole else 2)):
        raise ValueError("invalid synthetic trace")
    state=(0,0) if contract=="publish" else 0
    local={}
    committed=[]
    trace=[]
    for actor in order:
        def allowed(value):
            return contract!="reserve" or value<1
        if contract=="publish":
            v=1 if actor=="A" else 2
            if whole:
                state=(v,v)
                committed.append(actor)
            elif actor not in local:
                state=(v,state[1])
                local[actor]=v
            else:
                state=(state[0],v)
                committed.append(actor)
        elif whole:
            if allowed(state):
                state+=1
                committed.append(actor)
        elif actor not in local:
            local[actor]=state
        elif allowed(local[actor]):
            state=local[actor]+1
            committed.append(actor)
        trace.append((actor,state,tuple(committed)))
    valid=(state==len(committed)==2 if contract=='increment' else
           state==len(committed)==1 if contract=='reserve' else
           all(x[1][0]==x[1][1] for x in trace))
    return valid,state,tuple(committed),tuple(trace)


class Tests(unittest.TestCase):
    def test_lost_update(self):
        self.assertEqual(replay("ABAB",contract="increment")[:3],(False,1,("A","B")))
        self.assertEqual(replay("AABB",contract="increment")[:3],(True,2,("A","B")))

    def test_check_is_not_commit(self):
        self.assertEqual(replay("ABBA",contract="reserve")[:3],(False,1,("B","A")))
        self.assertEqual(replay("AB",contract="reserve",whole=True)[:3],(True,1,("A",)))

    def test_publication_requires_more_than_end_value(self):
        ok,value,_,trace=replay("AABB",contract="publish")
        self.assertEqual((ok,value,trace[0][1]),(False,(2,2),(1,0)))
        self.assertTrue(replay("BA",contract="publish",whole=True)[0])

    def test_all(self):
        for contract,valid_count in (("increment",2),("reserve",2),("publish",0)):
            self.assertEqual(sum(replay(w,contract=contract)[0] for w in words()),valid_count)
            self.assertTrue(all(replay(w,contract=contract,whole=True)[0] for w in words(2)))
        with self.assertRaises(ValueError):
            replay("ABAC",contract="increment")


if __name__=="__main__":
    unittest.main(verbosity=2)
