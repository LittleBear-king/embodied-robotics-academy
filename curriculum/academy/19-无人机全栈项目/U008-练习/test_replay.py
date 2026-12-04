from unittest import TestCase,main
from replay import audit,CASES
class T(TestCase):
    def test_baseline(self):
        a=audit(CASES)
        self.assertEqual([x['status'] for x in a],['progress','confirmed_pause','progress','unknown_mode','progress'])
        self.assertEqual([x['sim_ms'] for x in a],[100,0,50,0,60])
        self.assertEqual(sum(x['receive_ms'] for x in a),360)
    def test_no_samples_not_pause(self): self.assertEqual(audit(CASES)[2]['status'],'progress')
    def test_conflict(self):
        self.assertEqual(audit([dict(CASES[0],mode='paused')])[0]['status'],'conflict')
        self.assertEqual(audit([dict(CASES[0],sim_end=0)])[0]['status'],'conflict')
    def test_unknown_may_progress(self):
        self.assertEqual(audit([dict(CASES[0],mode='unknown')])[0]['status'],'unknown_mode')
    def test_discontinuous(self):
        for patch in ({'start':101},{'sim_start':99},{'seq':5}):
            with self.assertRaises(ValueError): audit([CASES[0],dict(CASES[1],**patch)])
    def test_bias(self):
        rows=[dict(r,start=r['start']+1000,end=r['end']+1000,sim_start=r['sim_start']+70,sim_end=r['sim_end']+70) for r in CASES]
        self.assertEqual(audit(rows),audit(CASES))
    def test_bad_type(self):
        with self.assertRaises(ValueError): audit([dict(CASES[0],samples=False)])
    def test_reproducible(self): self.assertEqual(audit(CASES),audit(CASES))
if __name__=="__main__": main()
