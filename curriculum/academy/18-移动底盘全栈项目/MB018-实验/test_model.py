import itertools
import json
import unittest
from fractions import Fraction as Q
from pathlib import Path
from model import mass_model,cable_model

class Tests(unittest.TestCase):
    def test_fixed(self):
        j=json.loads(Path(__file__).with_name('cases.json').read_text())
        for tag,w,c in (('A',20,'all_outer_separated'),('B',40,'outer_overlap')):
            x=j[tag]
            self.assertEqual(('synthetic_mass_model',(10,0,0,Q(7,5),w,w)),mass_model(x['parts']))
            self.assertEqual(c,cable_model(x['envelopes'],x['keepout'])[0])
        self.assertEqual(('uncovered',None),mass_model(j['D_missing_mass']['parts']))
        self.assertEqual('outer_touch',cable_model(j['C_coordinate_changed']['envelopes'],j['C_coordinate_changed']['keepout'])[0])
    def test_mass_independent_particles(self):
        n=0
        for m,a,b,z,q in itertools.product(range(1,4),range(-2,3),range(-2,3),range(1,4),range(4)):
            org=(a,b,z)
            off=((0,1),(-1,0),(0,-1),(1,0))[q]
            p=(a+off[0],b+off[1],z)
            values={'base':(2,(0,0,0),(0,0,0),0,0),'camera':(1,(2,1,1),(0,0,0),0,0),'battery':(m,org,(0,1,0),q,0)}
            cloud=[(0,0,0)]*2+[(2,1,1)]+[p]*m
            center=tuple(Q(sum(y),len(cloud)) for y in zip(*cloud))
            about0=sum(x*x+y*y for x,y,_ in cloud)
            aboutc=sum((x-center[0])**2+(y-center[1])**2 for x,y,_ in cloud)
            self.assertEqual(('synthetic_mass_model',(len(cloud),*center,about0,aboutc)),mass_model(values))
            n+=1
        self.assertEqual(900,n)
    def test_box_independent_grid(self):
        n=0
        opts=[(0,1),(0,2),(1,2),(2,3),(3,4)]
        allboxes=list(itertools.product(opts,repeat=3))
        keep=((1,3),(1,3),(1,3))
        def pts(box,open_box):
            ranges=[range(a*2+open_box,b*2+1-open_box) for a,b in box]
            return set(itertools.product(*ranges))
        for b in allboxes:
            want=('outer_overlap' if pts(keep,1) & pts(b,1) else
                'outer_touch' if pts(keep,0) & pts(b,0) else 'all_outer_separated')
            self.assertEqual(want,cable_model([b],keep)[0])
            n+=1
        self.assertEqual(125,n)
    def test_unknown(self):
        self.assertEqual(('uncovered',None),mass_model({}))
        self.assertEqual(('uncovered_envelope',None),cable_model([],None))
        self.assertEqual(('uncovered_envelope',None),cable_model([((0,1),)*3],((0,1),)*3,False))
        self.assertEqual(('invalid_envelope',None),cable_model([((1,0),)*3],((0,1),)*3))
