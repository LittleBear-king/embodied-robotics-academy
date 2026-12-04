import unittest
from fds import inherit, shared_offset, eof

class Tests(unittest.TestCase):
    def test_closed_unless_listed(self):
        self.assertIn(inherit(False), {'absent','different'})
    def test_pass_one(self):
        self.assertEqual(inherit(True),'match')
    def test_offset_belongs_to_open_description(self):
        self.assertEqual(shared_offset(),(b'AB',b'CD'))
    def test_eof_requires_last_writer(self):
        self.assertEqual(eof(),('pending',b'A',b''))
if __name__=='__main__': unittest.main()
