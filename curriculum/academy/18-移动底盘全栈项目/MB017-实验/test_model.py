import itertools
import unittest
from model import evaluate

class ModelTest(unittest.TestCase):
    def test_known(self):
        tag,(xx,yy,span)=evaluate([(100,100),(102,102),(105,105),(107,107),(103,103)],4)
        self.assertEqual(('sampled_excluded',((2,2),(2,2)),((5,5),(5,5)),(7,7)),(tag,xx,yy,span))
        self.assertEqual(('sampled_excluded',(((0,0),(0,0)),((0,0),(0,0)),(6,6))),evaluate([(100,100)]*4+[(106,106)],4))
        self.assertEqual(('sampled_covered',(((-10,10),(0,0)),((-10,10),(0,0)),(0,10))),evaluate([(0,20)]+[(10,10)]*4,10))
    def test_independent_enumeration(self):
        count=0
        inputs=((0,0),(0,1),(1,2),(2,3))
        for rows in itertools.product(inputs,repeat=5):
            spans=[]
            diffs=[[],[],[],[]]
            for a,b,c,d,m in itertools.product(*(range(x,y+1) for x,y in rows)):
                z=sorted((a,b,c,d,m))
                spans.append(z[-1]-z[0])
                for vals,n in zip(diffs,(b-a,d-c,c-a,d-b)):
                    vals.append(n)
            bounds=min(spans),max(spans)
            delta=[(min(q),max(q)) for q in diffs]
            for threshold in range(4):
                has_pass=any(t<=threshold for t in spans)
                has_fail=any(t>threshold for t in spans)
                state=('sampled_indeterminate' if has_pass and has_fail else 'sampled_covered' if has_pass else 'sampled_excluded')
                self.assertEqual((state,(tuple(delta[:2]),tuple(delta[2:]),bounds)),evaluate(rows,threshold))
                count+=1
        self.assertEqual(4096,count)
    def test_gates(self):
        self.assertEqual(('scope_mismatch',None),evaluate([(1,2)]*5,2,False))
        self.assertEqual(('uncovered',None),evaluate([(1,2)]*4+[None],2))
        self.assertEqual(('invalid_interval',None),evaluate([(2,1)]*5,2))
    def test_coordinate_offset(self):
        data=[(0,2),(3,4),(2,3),(7,9),(1,4)]
        for tol in range(12):
            self.assertEqual(evaluate(data,tol),evaluate([(x+50,y+50) for x,y in data],tol))
