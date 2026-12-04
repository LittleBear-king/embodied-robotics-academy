import unittest
from roots import Process, resolve, resolve_asset

class Tests(unittest.TestCase):
    def setUp(self):
        self.tree={
            ('runtime','cfg','id'):'release',
            ('runtime','trial','cfg','id'):'preview',
            ('alternate','cfg','id'):'candidate',
            ('asset','v2','cfg','id'):'asset-v2'}
        self.main=Process(('runtime',),('runtime','trial'))
    def test_absolute(self):
        self.assertEqual(resolve(self.main,'/cfg/id',self.tree)[2],'release')
        self.assertEqual(resolve(self.main,'/cfg/id',self.tree,('alternate',))[0],
                         'process-root')
    def test_relative(self):
        self.assertEqual(resolve(self.main,'cfg/id',self.tree)[2],'preview')
    def test_explicit_base(self):
        self.assertEqual(resolve(self.main,'cfg/id',self.tree,('alternate',))[2],
                         'candidate')
    def test_independent_process_root(self):
        other=Process(('alternate',),('alternate',))
        self.assertEqual(resolve(other,'/cfg/id',self.tree)[2],'candidate')
    def test_package_root(self):
        self.assertEqual(resolve_asset(('asset','v2'),'cfg/id',self.tree)[1],'asset-v2')
        with self.assertRaises(ValueError):
            resolve_asset(('asset','v2'),'/cfg/id',self.tree)
    def test_model_rejects_unsupported(self):
        for name in ('', '..', '/cfg//id', '/./cfg/id'):
            with self.assertRaises(ValueError): resolve(self.main,name,self.tree)
        with self.assertRaises(NotADirectoryError):
            resolve(self.main,'/cfg/id/',self.tree)
    def test_no_fallback(self):
        with self.assertRaises(KeyError):
            resolve(self.main,'id',self.tree)

if __name__=='__main__': unittest.main()
