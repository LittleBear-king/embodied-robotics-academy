"""Synthetic 2D cell indexing; no datasets, ROS, persistence or devices."""
from dataclasses import dataclass, replace
from itertools import product
from collections import Counter
import sys
import unittest

SIDE=3
ORIGIN=("virtual-world", 0, 0)


@dataclass(frozen=True)
class Tile:
    key: tuple
    version: str
    origin: tuple
    cells: tuple


def split(x,y):
    tx,lx=divmod(x,SIDE)
    ty,ly=divmod(y,SIDE)
    return (tx,ty),(lx,ly)


def fixture(keys,version="r1",origin=ORIGIN):
    wall={(-1,0),(0,0),(2,0),(3,0)}
    return [Tile((tx,ty),version,origin,
                 tuple("wall" if (tx*SIDE+lx,ty*SIDE+ly) in wall else "clear"
                       for ly,lx in product(range(SIDE),repeat=2)))
            for tx,ty in keys]


def window(tiles,start,size,version,origin=ORIGIN):
    bag={}
    for t in tiles:
        bag.setdefault(t.key,[]).append(t)
    rows=[]
    for j in range(size[1]):
        for i in range(size[0]):
            x,y=(start[0]+i,start[1]+j)
            key,(lx,ly)=split(x,y)
            candidates=bag.get(key,[])
            if not candidates:
                value,status=None,"missing_tile"
            elif any(t.origin!=origin for t in candidates):
                value,status=None,"foreign_frame"
            elif len(candidates)!=1:
                value,status=None,"duplicate_tile"
            elif candidates[0].version!=version:
                value,status=None,"version_mismatch"
            elif len(candidates[0].cells)!=SIDE**2:
                value,status=None,"invalid_shape"
            else:
                value,status=candidates[0].cells[ly*SIDE+lx],"valid"
            rows.append(((i,j),(x,y),key,value,status))
    return rows


class Tests(unittest.TestCase):
    def test_signed_addresses_and_seams(self):
        self.assertEqual(split(-1,0),((-1,0),(2,0)))
        self.assertEqual(split(3,-1),((1,-1),(0,2)))
        r=window(fixture([(-1,0),(0,0),(1,0)]),(-2,0),(7,1),"r1")
        self.assertEqual([x[3] for x in r],
                         ["clear","wall","wall","clear","wall","wall","clear"])

    def test_rolling_not_global_reorigin(self):
        p=fixture([(-1,0),(0,0),(1,0)])
        a=window(p,(-2,0),(5,1),"r1")
        b=window(p,(0,0),(5,1),"r1")
        ma={world:(val,loc,key) for loc,world,key,val,_ in a}
        mb={world:(val,loc,key) for loc,world,key,val,_ in b}
        for k in ma.keys()&mb.keys():
            self.assertEqual((ma[k][0],ma[k][2]),(mb[k][0],mb[k][2]))
            self.assertNotEqual(ma[k][1],mb[k][1])

    def test_mixed_version_not_blended(self):
        p=fixture([(-1,0),(0,0)])+fixture([(1,0)],"r2")
        r=window(p,(1,0),(5,1),"r1")
        self.assertEqual([x[-1] for x in r],["valid","valid"]+["version_mismatch"]*3)
        self.assertIsNone(r[2][3])

    def test_missing_frame_and_duplicate(self):
        p=fixture([(0,0)])
        self.assertEqual(window(p,(3,0),(1,1),"r1")[0][-1],"missing_tile")
        self.assertEqual(window(p+p,(0,0),(1,1),"r1")[0][-1],"duplicate_tile")
        wrong=replace(p[0],origin=("other",0,0))
        self.assertEqual(window([wrong],(0,0),(1,1),"r1")[0][-1],"foreign_frame")
        self.assertEqual(window([replace(p[0],cells=())],(0,0),(1,1),"r1")[0][-1],
                         "invalid_shape")


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        p=fixture([(-1,0),(0,0),(1,0)])
        for a in (-2,0):
            r=window(p,(a,0),(5,1),"r1")
            print("window",a,r)
        p[-1]=replace(p[-1],version="r2")
        r=window(p,(1,0),(5,1),"r1")
        print("mixed-version",dict(Counter(x[-1] for x in r)))
    else:
        raise SystemExit("usage: window_tiles.py [--test]")
