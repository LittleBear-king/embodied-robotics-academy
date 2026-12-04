import unittest
from placement import Workload, affected, boot_compat, budget
class Tests(unittest.TestCase):
    def setUp(self):
        self.a=Workload('replay','K1','N1','S1')
        self.b=Workload('render','K1','N1','S2')
        self.c=Workload('train','K2','N1','S1')
        self.d=Workload('archive','K3','N2','S1')
        self.all=[self.a,self.b,self.c,self.d]
    def test_shared_kernel(self):
        self.assertEqual(affected(self.all,'kernel','K1'),{'replay','render'})
    def test_distinct_kernel_same_node(self):
        self.assertEqual(affected(self.all,'node','N1'),{'replay','render','train'})
    def test_storage_crosses_nodes(self):
        self.assertEqual(affected(self.all,'store','S1'),{'replay','train','archive'})
    def test_same_requirement_different_observation(self):
        self.assertEqual(boot_compat(self.a,'A',{'K1':'B'}),'mismatch')
        self.assertEqual(boot_compat(self.c,'A',{'K2':'A'}),'match')
        self.assertEqual(boot_compat(self.d,'A',{}),'unverified')
    def test_cpu_pass_memory_fail(self):
        result=budget(self.all,{'replay':(1,2),'render':(1,3),'train':(2,5),'archive':(1,1)},
                      {'N1':(4,8),'N2':(2,3)})
        self.assertEqual(result,{'N1':((4,10),(True,False)),'N2':((1,1),(True,True))})
    def test_no_guessed_domains(self):
        for axis,value in [('pid','47'),('node','N9')]:
            with self.assertRaises(ValueError): affected(self.all,axis,value)
if __name__=='__main__':unittest.main()
