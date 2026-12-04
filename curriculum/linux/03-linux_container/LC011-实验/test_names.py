import unittest
from names import Lab,Workload
class Tests(unittest.TestCase):
    def setUp(self):
        self.lab=Lab()
        self.lab.seed('a','duck','lab-nis')
        self.lab.copy_scope('a','b')
        self.a=Workload('a','one','robot-A')
        self.peer=Workload('a','two','robot-B')
        self.b=Workload('b','one','robot-A')
    def test_initial_values_can_match(self):
        a,b=map(self.lab.observe,[self.a,self.b])
        self.assertEqual((a['hostname'],a['nis_domain']),(b['hostname'],b['nis_domain']))
        self.assertNotEqual(a['scope'],b['scope'])
    def test_same_scope_two_observers(self):
        self.lab.rename('a','duck-a')
        self.assertEqual([self.lab.observe(w)['hostname'] for w in [self.a,self.peer]],
                         ['duck-a','duck-a'])
    def test_copy_does_not_track_future_changes(self):
        self.lab.rename('a','duck-a')
        self.assertEqual(self.lab.observe(self.b)['hostname'],'duck')
    def test_nis_is_separate_field(self):
        self.lab.set_domain('b','nis-b')
        self.assertEqual(self.lab.observe(self.a)['nis_domain'],'lab-nis')
        self.assertEqual(self.lab.observe(self.b)['hostname'],'duck')
        self.assertEqual(self.lab.observe(self.b)['nis_domain'],'nis-b')
    def test_no_implicit_endpoint_or_app_change(self):
        self.lab.rename('b','duck-B')
        b=self.lab.observe(self.b)
        self.assertEqual((b['endpoint'],b['app_label']),('one','robot-A'))
    def test_duplicate_scope_should_fail(self):
        with self.assertRaises(ValueError): self.lab.copy_scope('a','b')
if __name__=='__main__':unittest.main()
