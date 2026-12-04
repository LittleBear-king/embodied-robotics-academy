import unittest,math
from gate import decision,samples
class GateTests(unittest.TestCase):
    def test_table(self):
        for key,q,v,t,ref in samples():
            with self.subTest(key=key): self.assertEqual(decision(q,v,t),ref)
    def test_target_endpoints_only_detectably_wrong(self):
        errors={key for key,q,v,t,ref in samples() if decision(q,v,t,'endpoints')!=ref}
        self.assertEqual(errors,{'brake_lower','brake_upper','brake_pair'})
    def test_signed_speed_matters(self):
        self.assertEqual(decision([.95,0],[.4,0],[.6,0]),'REJECT_STOP')
        self.assertEqual(decision([.95,0],[-.4,0],[.6,0]),'ACCEPT')
    def test_nan_does_not_pass(self):
        self.assertEqual(decision([0,0],[0,0],[math.nan,0]),'REJECT_BAD')
    def test_threshold(self):
        # With first coordinate 0.9 and other static, a speed of 0.4
        # gives 0.08 rad stopping distance; 0.5 gives 0.1125 rad.
        self.assertEqual(decision([.9,0],[.4,0],[0,0]),'ACCEPT')
        self.assertEqual(decision([.9,0],[.5,0],[0,0]),'REJECT_STOP')
if __name__=='__main__': unittest.main()
