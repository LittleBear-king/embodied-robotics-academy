from itertools import product
from unittest import TestCase
from model import grade,distance,load,reveal


def reverse_oracle(c):
    valid={(i,j) for j,row in enumerate(c['rows']) for i,z in enumerate(row) if z=='.'}
    t,s=tuple(c['goal']),tuple(c['start'])
    if t not in valid or s not in valid:
        return None
    d={t:0}
    for _ in valid:
        updated=d.copy()
        for u in valid:
            peers=[v for v in d if abs(v[0]-u[0])+abs(v[1]-u[1])==1]
            if peers:
                trial=1+min(d[v] for v in peers)
                updated[u]=min(updated.get(u,trial),trial)
        d=updated
    return d.get(s)


class Audit(TestCase):
    def test_frozen(self):
        seal,cases,answers=load()
        results={k:grade(cases[a['case']],a) for k,a in answers.items()}
        self.assertEqual(results,dict(new_door='qualified_optimal',old_disguised='unqualified_cell',stale='incomparable_metadata',
                                      unknown_honest='correct_no_path',unknown_guessed='unqualified_cell',bypass='qualified_optimal'))
        self.assertEqual(distance(cases['door']),8)
        self.assertEqual(distance(cases['bypass']),4)
        with self.assertRaises(ValueError):
            reveal(seal,'truth.json',b'{}')

    def test_many_small_grids(self):
        for p,q,r,s in product('.#?',repeat=4):
            c=dict(rows=['.'+p+'.',q+r+s],start=[0,0],goal=[2,0])
            self.assertEqual(distance(c),reverse_oracle(c))

    def test_equal_paths_and_separate_failure_layers(self):
        _,g,e=load()
        c=g['door']
        a=e['new_door']
        path=[[0,0],[1,0],[1,1],[1,2],[2,2],[3,2],[3,1],[4,1],[4,0]]
        self.assertEqual(grade(c,dict(a,path=path)),'qualified_optimal')
        self.assertEqual(grade(c,dict(a,path=[path[0],path[1],path[0]]+path[1:])),'qualified_nonoptimal')
        self.assertEqual(grade(c,dict(a,path=[path[0],path[-1]])),'nonadjacent_step')
        self.assertEqual(grade(c,dict(a,frame='old_frame')),'incomparable_metadata')
        self.assertEqual(grade(c,dict(a,path=None)),'missed_existing_path')
