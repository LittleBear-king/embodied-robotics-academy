import unittest
from itertools import product
from model import fixture,locate,parse

class TestMaps(unittest.TestCase):
    def test_fixed(self):
        r=fixture()
        self.assertEqual(sum(b-a for a,b,*_ in r),9*4096)
        for a,n,v in ((0x1fff,1,("file",4095)),(0x1fff,2,("crosses",None)),
                     (0x2000,1,("file",4096)),(0x3000,1,("gap",None)),
                     (0x4000,4,("[heap]",None)),(0x7000,4,("anonymous",None)),
                     (0xa000,1,("mapped-no-read",None)),(0xb000,4,("[stack]",None)),
                     (0xd000,1,("gap",None))):
            self.assertEqual(locate(r,a,n),v)
        for seq in (["1000-1000 rw-p 0000 00:00 0"],["1001-2000 rw-p 0000 00:00 0"],
                    ["1000-3000 rw-p 0000 00:00 0","2000-4000 rw-p 0000 00:00 0"]):
            with self.assertRaises(ValueError):
                parse(seq)
        for a,n in ((2**32-1,2),(0,0),(True,1)):
            with self.assertRaises(ValueError):
                locate(r,a,n)

    def test_byte_reference(self):
        r=fixture()
        label={n:(i,access,offset+n-a,inode,tag) for i,(a,b,access,offset,inode,tag) in enumerate(r) for n in range(a,b)}
        for at,size in product(range(0x1000-2,0xd000+2), (1,2,3)):
            start=label.get(at)
            if start is None:
                want=("gap",None)
            else:
                i,access,offset,inode,tag=start
                if not all(n in label and label[n][0]==i for n in range(at,at+size)):
                    want=("crosses",None)
                elif access[0]=="-":
                    want=("mapped-no-read",None)
                elif inode:
                    want=("file",offset)
                else:
                    want=(tag or "anonymous",None)
            self.assertEqual(locate(r,at,size),want)
