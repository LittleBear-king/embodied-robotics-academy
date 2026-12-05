import itertools
import json
import unittest
from pathlib import Path
from model import inspect

class Tests(unittest.TestCase):
    def test_fixed(self):
        j=json.loads(Path(__file__).with_name('cases.json').read_text())
        a,b=inspect(*j['A_upper_tip']),inspect(*j['B_lower_tip'])
        self.assertEqual(('separated','interior_overlap'),(a[0],b[0]))
        self.assertEqual(((-2,3),(-1,1)),a[1][0])
        self.assertEqual(a[1][:3],b[1][:3])
        self.assertEqual(10,a[1][1])
        self.assertEqual('interior_overlap',a[1][3])
        self.assertEqual('boundary',inspect(*j['A_touch'])[0])
        self.assertEqual('separated',inspect(*j['A_quarter_turn'])[0])
    def test_reverse_lattice(self):
        # Transform all half-grid samples bijectively, distinguish open
        # membership from closed sets, then compare the geometry classifier.
        rots=(lambda x,y:(x,y),lambda x,y:(-y,x),lambda x,y:(-x,-y),lambda x,y:(y,-x))
        def points(rect,opened):
            return set(itertools.product(*(range(2*a+opened,2*b+1-opened) for a,b in rect)))
        opts=[(0,1),(0,2),(1,2),(2,3),(-1,1)]
        shape=(((-1,2),(0,1)),((1,2),(1,3)))
        n=0
        for (q,rot),shift,obs in itertools.product(enumerate(rots),((0,0),(1,-1),(-2,1)),itertools.product(opts,repeat=2)):
            wx,wy=(2*k for k in shift)
            def moved(rect,opened):
                return {(rx+wx,ry+wy) for rx,ry in (rot(*p) for p in points(rect,opened))}
            o,h=points(obs,1),points(obs,0)
            flags=[]
            for rect in shape:
                flags.append('interior_overlap' if moved(rect,1)&o else 'boundary' if moved(rect,0)&h else 'separated')
            overall=('interior_overlap' if 'interior_overlap' in flags else 'boundary' if 'boundary' in flags else 'separated')
            result=inspect(shape,obs,shift,q)
            self.assertEqual(overall,result[0])
            self.assertEqual(tuple(flags),result[1][-1])
            n+=1
        self.assertEqual(300,n)
    def test_bad_and_missing(self):
        s=(((0,1),(0,1)),)
        o=((0,1),(0,1))
        self.assertEqual(('uncovered',None),inspect(s,o,(0,0),1,False))
        self.assertEqual(('uncovered',None),inspect(None,o,(0,0),1))
        self.assertEqual(('invalid',None),inspect(s,o,(0,0),4))
        self.assertEqual(('invalid',None),inspect((((0,0),(0,1)),),o,(0,0),0))
    def test_translation(self):
        s=(((0,1),(0,1)),)
        a=inspect(s,((0,1),(1,2)),(0,0),0)
        b=inspect(s,((5,6),(-1,0)),(5,-2),0)
        self.assertEqual(a[0],b[0])
        self.assertEqual(a[1][3:],b[1][3:])
